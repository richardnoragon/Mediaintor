"""Recognize only ebook links explicitly created by the import workflow."""
import json
from pathlib import Path
from uuid import uuid4
from .import_store import atomic_json

MANIFEST = '.mediainator-links.json'


def allowed_link(root, path):
    root, path = Path(root), Path(path)
    if not path.is_symlink() or path.suffix.lower() not in ('.epub', '.mobi', '.pdf'):
        return False
    if not path.is_file() or any((root / parent).is_symlink() for parent in path.relative_to(root).parents):
        return False
    try:
        manifest = root / MANIFEST
        if manifest.is_symlink():
            return False
        return str(path.resolve()) in json.loads(manifest.read_text())
    except (OSError, ValueError, TypeError):
        return False


def create_link(root, destination, source, expected):
    from .file_import import digest
    source, destination = Path(source).resolve(strict=True), Path(destination)
    if source == destination.resolve():
        return
    if digest(source) != expected or digest(destination) != expected:
        raise ValueError('Source changed; imported copy retained instead of linking.')
    manifest = Path(root) / MANIFEST
    if manifest.is_symlink():
        raise ValueError('Invalid ebook link manifest.')
    targets = json.loads(manifest.read_text()) if manifest.exists() else []
    atomic_json(manifest, sorted(set(targets) | {str(source)}))
    temporary = destination.with_name(destination.name + '.' + str(uuid4()) + '.import-link')
    try:
        temporary.symlink_to(source)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
