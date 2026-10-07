"""Shared import handling. Sources are removed only after a successful catalog commit."""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import shutil
from uuid import uuid4

MODES = ('copy', 'move', 'link')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def finish_move(source, destination, expected):
    source, destination = Path(source), Path(destination)
    if not source.exists() or source.resolve() == destination.resolve():
        return
    if digest(destination) != expected or digest(source) != expected:
        raise ValueError('Imported file saved, but the source changed; source retained.')
    with destination.open('rb') as stream:
        os.fsync(stream.fileno())
    source.unlink()


@contextmanager
def placed_editions(editions, root, mode):
    if mode not in MODES:
        raise ValueError('Choose Copy, Move or Link.')
    result = deepcopy(editions)
    placed = []
    try:
        for edition in result:
            for copy in edition.get('copies', ()):
                files = copy.get('files', ()) if 'files' in copy else [copy]
                for file in files:
                    if not file.get('path') or mode == 'link':
                        continue  # The catalog entry is the link to the original file.
                    source = Path(file['path']).resolve(strict=True)
                    expected = digest(source)
                    folder = Path(root) / str(uuid4())
                    folder.mkdir(parents=True)
                    target = folder / source.name
                    placed.append((source, target, expected))
                    shutil.copy2(source, target)
                    if digest(target) != expected or digest(source) != expected:
                        raise ValueError('Source changed during import; build a new preview.')
                    file['path'] = str(target)
        yield result
    except BaseException:
        for _, target, _ in placed:
            target.unlink(missing_ok=True)
            target.parent.rmdir()
        raise
    if mode == 'move':
        for source, target, expected in placed:
            try:
                finish_move(source, target, expected)
            except OSError as exc:
                raise ValueError(f'Import saved, but source could not be removed: {source}: {exc}') from exc
