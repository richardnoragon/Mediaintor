"""Metadata-first thumbnails; bounded background decoding and first-page PDF rendering."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256, file_digest
from pathlib import Path
import json
import subprocess
import tempfile
import weakref
import sqlite3
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from PyQt6.QtCore import QObject, QTimer, QSize, Qt, QStandardPaths, pyqtSignal
from PyQt6.QtGui import QIcon, QImage, QImageReader, QPixmap, QColor, QPainter
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton, QFileDialog, QMessageBox

DISABLED = {'organizeinator', 'documentinator'}
IMAGE_KEYS = {
    'coininator': ('obverse_url', 'reverse_url'),
    'currencyinator': ('obverse_url', 'front_image', 'image_path'),
    'gameinator': ('cover_url',),
    'recipeinator': ('hero_image',),
    'stampinator': ('image_path', 'image_url'),
    'pictureinator': ('image_path',),
    'videoinator': ('thumbnail_url', 'poster_url', 'image_path'),
    'movieinator': ('cover', 'poster_url'),
    'musicinator': ('cover', 'cover_url'),
}
SIZE = QSize(160, 200)


def sources(module, fields, files=()):
    if module in DISABLED:
        return ()
    result = []
    extra = fields.get('catalog_metadata', {})
    for value in (fields.get('thumbnail_path'), extra.get('thumbnail_path'),
                  *(fields.get(k) or extra.get(k) for k in IMAGE_KEYS.get(module, ()))):
        if isinstance(value, str) and value.strip():
            result.append(('image', value))
    for file in files:
        path = file.get('path', '') if isinstance(file, dict) else str(file)
        if Path(path).suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tif', '.tiff'}:
            result.append(('image', path))
    return tuple(dict.fromkeys(result))


def paper_sources(item):
    override = item.catalog_metadata.get('thumbnail_path')
    result = [('image', override)] if override else []
    preferred = item.preferred_version
    documents = list(preferred.documents) if preferred else []
    documents += [f for f in item.documents if f not in documents]
    result += [('pdf', f.path) for f in documents if Path(f.path).suffix.lower() == '.pdf']
    return tuple(result)


def fingerprint(candidates):
    values = []
    for kind, path in candidates:
        try:
            stat = Path(path).stat() if not urlsplit(path).scheme else None
        except OSError:
            stat = None
        values.append((kind, path, (stat.st_size, stat.st_mtime_ns) if stat else None))
    return sha256(json.dumps(values).encode()).hexdigest()


def read_image(path):
    reader = QImageReader(str(path)); reader.setAutoTransform(True)
    size = reader.size()
    if not size.isValid() or size.width()*size.height() > 40_000_000:
        return QImage()
    reader.setScaledSize(size.scaled(SIZE, Qt.AspectRatioMode.KeepAspectRatio))
    return reader.read()


def render(candidates, cache, allow_remote=True):
    cache = Path(cache)
    if cache.is_file():
        image = read_image(cache)
        if not image.isNull():
            return image
    for position, (kind, path) in enumerate(candidates):
        try:
            with tempfile.TemporaryDirectory(prefix='mediainator-thumbnail-') as temp:
                temp = Path(temp)
                if kind == 'pdf':
                    output = temp/'page'
                    subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-singlefile', '-scale-to', '240',
                                    '-png', str(Path(path).resolve()), str(output)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=True)
                    image = read_image(output.with_suffix('.png'))
                elif urlsplit(path).scheme:
                    if not allow_remote:continue
                    parsed = urlsplit(path)
                    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
                        continue
                    with urlopen(Request(path, headers={'User-Agent': 'Media-inator thumbnails/1.0'}), timeout=8) as response:
                        if urlsplit(response.url).scheme not in ('http', 'https'):
                            continue
                        data = response.read(8_000_001)
                    if len(data) > 8_000_000:
                        continue
                    download = temp/'image'; download.write_bytes(data)
                    image = read_image(download)
                else:
                    image = read_image(path)
                if image.isNull():
                    continue
                cache.parent.mkdir(parents=True, exist_ok=True)
                if position==0:image.save(str(cache), 'PNG')
                return image
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    return QImage()


class ThumbnailLoader(QObject):
    ready = pyqtSignal()
    instances = weakref.WeakSet()
    def __init__(self, parent, module=None):
        super().__init__(parent)
        self.module=module;self.permission=None
        from .online_metadata import context
        self.preferences=context(getattr(parent,'owner',parent))
        self.instances.add(self)
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.pending = {}; self.images = {}; self.stopped = False
        self.cache = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation))/'thumbnails-v1'
        self.timer = QTimer(self); self.timer.setInterval(100); self.timer.timeout.connect(self.poll)
        self.destroyed.connect(lambda: self.pool.shutdown(wait=False, cancel_futures=True))

    def icon(self, candidates, title='?'):
        cache_key = fingerprint(candidates)
        if self.permission is None:
            try:self.permission=(not self.module or self.preferences is None or self.preferences.load(self.module)['consent']=='allow')
            except (OSError,ValueError,sqlite3.Error):self.permission=False
        key=cache_key+('' if self.permission else '-offline')
        if not self.stopped and candidates and key not in self.images and key not in self.pending:
            self.pending[key] = self.pool.submit(render, candidates, self.cache/(cache_key+'.png'),self.permission); self.timer.start()
        if key in self.images and not self.images[key].isNull():
            return QIcon(QPixmap.fromImage(self.images[key]))
        pixmap = QPixmap(SIZE); pixmap.fill(QColor('#3b4350'))
        painter = QPainter(pixmap); painter.setPen(QColor('white'))
        font = painter.font(); font.setPointSize(28); painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, (title or '?')[:1].upper()); painter.end()
        return QIcon(pixmap)

    def poll(self):
        changed = False
        for key, future in list(self.pending.items()):
            if future.done():
                try: self.images[key] = future.result()
                except Exception: self.images[key] = QImage()
                del self.pending[key]; changed = True
        if not self.pending: self.timer.stop()
        if changed: self.ready.emit()

    def shutdown(self):
        self.stopped = True; self.timer.stop(); self.pool.shutdown(wait=False, cancel_futures=True)


class ThumbnailChoice(QWidget):
    changed = pyqtSignal()
    def __init__(self, directory, parent=None):
        super().__init__(parent); self.directory = Path(directory)/'thumbnail-overrides'
        row = QHBoxLayout(self); row.setContentsMargins(0,0,0,0)
        self.path = QLineEdit(); self.path.setReadOnly(True); self.path.setPlaceholderText('Automatic metadata artwork')
        row.addWidget(self.path)
        choose = QPushButton('Choose thumbnail…'); choose.clicked.connect(self.choose); row.addWidget(choose)
        automatic = QPushButton('Use automatic'); automatic.clicked.connect(self.path.clear); row.addWidget(automatic)
        self.path.textChanged.connect(self.changed)

    def value(self): return self.path.text()
    def set_value(self, value): self.path.setText(value or '')

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Choose thumbnail image', '', 'Images (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)')
        if not path: return
        try:
            image = read_image(path)
            if image.isNull(): raise ValueError('Choose a readable image of at most 40 megapixels.')
            self.directory.mkdir(parents=True, exist_ok=True)
            # Store a thumbnail copy; deleting or moving the chosen original cannot break it.
            with Path(path).open('rb') as stream: identity = file_digest(stream, 'sha256').hexdigest()
            target = self.directory/(identity+'.png')
            if not image.save(str(target), 'PNG'): raise OSError('Cannot save thumbnail image.')
            self.path.setText(str(target.resolve()))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, 'Cannot use thumbnail', str(exc))
