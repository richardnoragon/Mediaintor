"""Read-only, cancellable file discovery and import proposals for collection modules."""
import os
from pathlib import Path
from .file_import import digest
from .collection_specs import IMAGES


def plan(paths, spec, known, library_root, cancelled=lambda: False):
    found, skipped, seen = [], [], set()
    library_root = Path(library_root).resolve()
    for raw in paths:
        path = Path(raw).expanduser()
        if path.is_dir():
            candidates = []
            for folder, dirs, names in os.walk(path, followlinks=False):
                if cancelled():
                    break
                dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (Path(folder) / d).is_symlink()
                                 and not (Path(folder) / d).resolve().is_relative_to(library_root))
                candidates.extend(Path(folder) / n for n in sorted(names) if not n.startswith('.') and Path(n).suffix.lower() in spec.extensions)
        else:
            candidates = [path]
        for candidate in candidates:
            if cancelled():
                return found, skipped
            try:
                source = candidate.resolve(strict=True)
                if str(source) in seen:
                    continue
                seen.add(str(source))
                if source.is_relative_to(library_root):
                    continue
                if not source.is_file() or source.suffix.lower() not in spec.extensions:
                    skipped.append((str(candidate), 'Unsupported file type.')); continue
                sha = digest(source)
                if sha in known:
                    skipped.append((str(source), 'Identical contents already catalogued or selected (including Trash).')); continue
                fields = dict(title=source.stem.replace('_', ' '))
                if spec.id == 'videoinator' and source.suffix.lower() not in IMAGES:
                    fields['kind'] = 'Home video'
                    from .movie_scan import probe
                    info = probe(str(source))
                    if info.duration is not None:
                        fields['duration'] = round(info.duration)
                    if info.width and info.height:
                        fields['resolution'] = f'{info.width} × {info.height}'
                if spec.id == 'pictureinator':
                    from PyQt6.QtGui import QImageReader
                    reader = QImageReader(str(source))
                    size = reader.size()
                    if size.isValid():
                        fields['dimensions'] = f'{size.width()} × {size.height()}'
                    fields['kind'] = 'Photograph'
                found.append(dict(source=str(source), sha256=sha, size=source.stat().st_size, fields=fields))
                known[sha] = True
            except (OSError, ValueError) as exc:
                skipped.append((str(candidate), str(exc)))
    return found, skipped
