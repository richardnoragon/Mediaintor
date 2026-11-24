"""Create and open a fresh synthetic practice profile, never a real catalog."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from .assistance_core import NAMES


def prepare(parent, module):
    if module not in NAMES: raise ValueError('Unknown practice module.')
    parent = Path(parent); parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='synthetic-', dir=parent))
    from .settings import defaults
    from .hub_store import HubStore
    state = defaults(); state['profile_name'] = 'PRACTICE — synthetic data'; state['bookinator_open'] = False
    state['import_mode'] = 'copy'
    if module != 'hub': state[module + '_open'] = True
    config = root / 'config' / 'Media-inator' / 'Media-inator'; config.mkdir(parents=True)
    data = root / 'data' / 'Media-inator' / 'Media-inator'; data.mkdir(parents=True)
    store = HubStore(config / 'Hub.db'); store.initialize(state); store.save(state)
    profile = state['profile_id']
    incoming = root / 'sample-files'; incoming.mkdir()
    from PyQt6.QtGui import QImage, QColor, QPdfWriter, QPainter
    image = QImage(320, 180, QImage.Format.Format_RGB32); image.fill(QColor('#356c9a'))
    image.save(str(incoming / 'Synthetic image.png'))
    pdf = QPdfWriter(str(incoming / 'Synthetic document.pdf')); painter = QPainter(pdf)
    painter.drawText(100, 300, 'SYNTHETIC PRACTICE DOCUMENT — no personal content.'); painter.end()
    import wave
    import math
    import struct
    audio = incoming / 'Synthetic practice tone.wav'
    with wave.open(str(audio), 'wb') as tone:
        tone.setnchannels(1); tone.setsampwidth(2); tone.setframerate(8000)
        tone.writeframes(b''.join(struct.pack('<h', int(3000 * math.sin(2 * math.pi * 440 * i / 8000))) for i in range(8000)))
    (incoming / 'Synthetic references.ris').write_text('TY  - JOUR\nTI  - Synthetic practice research\nAU  - Example, Author\nPY  - 2026\nER  - \n')
    from .collection_specs import SPECS
    from .collection_store import CollectionStore
    for mid, spec in SPECS.items():
        folder = root / 'collections' / mid / 'profiles' / profile
        if mid == 'documentinator':
            from .document_core import DocumentJobs
            folder.mkdir(parents=True); DocumentJobs(folder / 'DocumentJobs.sqlite').rows()
            continue
        catalog = CollectionStore(folder, mid, profile); catalog.initialize()
        for index in (1, 2):
            fields = dict(spec.sample, title=f'Synthetic practice {spec.singular} {index}')
            if mid in ('coininator', 'currencyinator', 'stampinator'):
                fields.update(country='USA' if index == 1 else 'Germany', year='1945' if index == 1 else '1946', status='Owned')
            catalog.save(fields)
    from .movie_store import MovieStore
    from .music_store import MusicStore
    from .paper_store import PaperStore
    movie = root / 'movies.sqlite'; music = root / 'music.sqlite'; paper = root / 'papers'
    MovieStore(movie, profile).add_movie(dict(title='Synthetic practice film', year=2026))
    MusicStore(music, profile).add_album(dict(title='Synthetic practice album', artists=['Example artist']),
        [dict(label='Synthetic digital edition', format='Digital', copies=[dict(kind='digital', files=[dict(path=str(audio), title='Synthetic practice tone')])])])
    papers = PaperStore(paper / 'profiles' / profile, profile); papers.initialize()
    papers.import_document(incoming / 'Synthetic document.pdf', 'managed',
                           item_fields=dict(type='Research paper', title='Synthetic practice paper', authors=['Example author'], year=2026))
    args = ['--sample', '--collection-library', str(root / 'collections'), '--movie-catalog', str(movie), '--music-catalog', str(music), '--paper-library', str(paper)]
    if module == 'bookinator':
        if not shutil.which('calibredb'): raise ValueError('Book practice requires the verified Calibre installation. Install it, then start practice again.')
        from .compatibility import require_compatible
        require_compatible()
        library = root / 'Calibre'; library.mkdir()
        (library / '.mediainator-disposable.json').write_text(json.dumps(dict(purpose='mediainator-disposable-test', root=str(library))))
        epub = incoming / 'Synthetic practice book.epub'
        with zipfile.ZipFile(epub, 'w') as z:
            z.writestr('mimetype', 'application/epub+zip')
            z.writestr('META-INF/container.xml', '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
            z.writestr('content.opf', '<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">synthetic-practice</dc:identifier><dc:title>Synthetic practice book</dc:title><dc:language>en</dc:language></metadata><manifest><item id="c" href="chapter.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="c"/></spine></package>')
            z.writestr('chapter.xhtml', '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Synthetic practice book</h1><p>Disposable learning content.</p></body></html>')
        subprocess.run(['calibredb', 'add', '--with-library', str(library), str(epub)], check=True, capture_output=True,
                       env=dict(os.environ, CALIBRE_CONFIG_DIRECTORY=str(root / 'calibre-config'), XDG_CACHE_HOME=str(root / 'cache')))
        args = ['--test-library', str(library)] + args[1:]
    state['practice_files'] = str(incoming); store.save(state)
    env = dict(os.environ)
    env.pop('MEDIAINATOR_SAMPLE_LAB', None)
    env.update(XDG_CONFIG_HOME=str(root / 'config'), XDG_DATA_HOME=str(root / 'data'), XDG_CACHE_HOME=str(root / 'cache'),
               MEDIAINATOR_INSTALLATION_LABEL='PRACTICE — synthetic data', CALIBRE_CONFIG_DIRECTORY=str(root / 'calibre-config'))
    (root / 'PRACTICE.txt').write_text('Synthetic practice only. This folder has independent settings and catalogs.\nSample import files: ' + str(incoming) + '\nClose its Hub and module windows before moving or deleting this folder.\n')
    return root, args, env


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--module', choices=NAMES, required=True); parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    from PyQt6.QtWidgets import QApplication, QMessageBox
    app = QApplication([])
    try: root, command, env = prepare(args.root, args.module)
    except Exception as exc:
        QMessageBox.warning(None, 'Practice could not start', str(exc) + '\nYour real catalogs were not opened or changed.'); return 1
    print('Synthetic practice profile prepared: ' + str(root), flush=True)
    # Replace this detached preparer with its own Hub; host shutdown cannot kill it.
    os.execve(sys.executable, [sys.executable, '-m', 'mediainator', *command], env)


if __name__ == '__main__': raise SystemExit(main())
