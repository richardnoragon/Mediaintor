"""Profile-scoped collection catalogs and verified file imports."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
from uuid import UUID, uuid4

from .collection_specs import SPECS, validate_fields, catalog_filename
from .file_import import digest, finish_move


class CollectionError(ValueError):
    pass


@dataclass(frozen=True)
class Item:
    id: str
    fields: dict
    revision: int
    trashed: bool = False
    files: tuple = ()

    @property
    def title(self):
        return self.fields['title']


def now():
    return datetime.now(timezone.utc).isoformat()


class CollectionStore:
    def __init__(self, root, module, profile):
        self.root = Path(root)
        self.path = self.root / catalog_filename(module)
        self.spec = SPECS[module]
        self.profile = str(UUID(profile))

    @contextmanager
    def connection(self, write=False):
        db = None
        try:
            db = sqlite3.connect(self.path if write else self.path.resolve().as_uri() + '?mode=ro', uri=not write, timeout=10)
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
            identity = dict(db.execute('SELECT key,value FROM identity'))
            if identity.get('schema') != '1' or identity.get('module') != self.spec.id or identity.get('profile') != self.profile:
                raise CollectionError('This catalog belongs to another module or profile, or uses an unsupported schema.')
            if write:
                db.execute('BEGIN IMMEDIATE')
            yield db
            if write:
                db.commit()
        except (sqlite3.Error, OSError) as exc:
            if db:
                db.rollback()
            raise CollectionError(str(exc)) from exc
        except BaseException:
            if db:
                db.rollback()
            raise
        finally:
            if db:
                db.close()

    def initialize(self):
        if self.path.exists():
            with self.connection():
                return
        self.root.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        try:
            db.executescript('''
                BEGIN IMMEDIATE;
                CREATE TABLE identity(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE items(id TEXT PRIMARY KEY,fields TEXT NOT NULL,revision INTEGER NOT NULL,
                    trashed INTEGER NOT NULL DEFAULT 0,modified TEXT NOT NULL);
                CREATE TABLE files(id TEXT PRIMARY KEY,item_id TEXT NOT NULL REFERENCES items(id),
                    path TEXT NOT NULL,source TEXT NOT NULL,mode TEXT NOT NULL,sha256 TEXT NOT NULL UNIQUE,size INTEGER NOT NULL);
            ''')
            db.executemany('INSERT INTO identity VALUES(?,?)', [('schema', '1'), ('module', self.spec.id),
                            ('profile', self.profile), ('uuid', str(uuid4()))])
            db.commit()
        except sqlite3.Error as exc:
            db.rollback()
            raise CollectionError(str(exc)) from exc
        finally:
            db.close()

    def catalog_uuid(self):
        with self.connection() as db:
            return db.execute("SELECT value FROM identity WHERE key='uuid'").fetchone()[0]

    def load(self, trashed=False):
        with self.connection() as db:
            rows = db.execute('SELECT * FROM items WHERE trashed=? ORDER BY modified DESC,id', (int(trashed),)).fetchall()
            files = {}
            for f in db.execute('SELECT * FROM files ORDER BY rowid'):
                files.setdefault(f['item_id'], []).append(dict(f))
            return tuple(Item(r['id'], json.loads(r['fields']), r['revision'], bool(r['trashed']), tuple(files.get(r['id'], ()))) for r in rows)

    def get(self, item_id):
        return next((i for i in self.load() + self.load(True) if i.id == item_id), None)

    def clean_fields(self, fields):
        try:
            fields = validate_fields(self.spec, fields)
        except ValueError as exc:
            raise CollectionError(str(exc)) from exc
        return fields

    def save(self, fields, item_id=None, revision=None):
        fields = self.clean_fields(fields)
        with self.connection(True) as db:
            return self._save(db, fields, item_id, revision)

    def _save(self, db, fields, item_id=None, revision=None):
        payload = json.dumps(fields, ensure_ascii=False)
        if item_id is None:
            item_id = str(uuid4())
            db.execute('INSERT INTO items VALUES(?,?,1,0,?)', (item_id, payload, now()))
        else:
            previous = db.execute('SELECT * FROM items WHERE id=?', (item_id,)).fetchone()
            if previous is None or previous['revision'] != revision or previous['trashed']:
                raise CollectionError('This item changed or was removed. Reload it before saving.')
            db.execute('UPDATE items SET fields=?,revision=revision+1,modified=? WHERE id=?', (payload, now(), item_id))
        return item_id

    def trash(self, item_id, revision, restore=False):
        with self.connection(True) as db:
            if db.execute('UPDATE items SET trashed=?,revision=revision+1,modified=? WHERE id=? AND revision=?',
                          (int(not restore), now(), item_id, revision)).rowcount != 1:
                raise CollectionError('The item changed. Refresh before retrying.')

    def known_files(self):
        with self.connection() as db:
            return {r['sha256']: dict(r) for r in db.execute('SELECT f.*,i.trashed FROM files f JOIN items i ON i.id=f.item_id')}

    def import_file(self, source, mode, fields=None, item_id=None, expected=None):
        if mode not in ('copy', 'move', 'link'):
            raise CollectionError('Choose Copy, Move or Link.')
        source = Path(source).expanduser().resolve(strict=True)
        if not source.is_file() or source.is_relative_to(self.root.resolve()):
            raise CollectionError('Choose a file outside this catalog library.')
        sha = digest(source)
        if expected and sha != expected:
            raise CollectionError('File changed after preview. Build the preview again.')
        if item_id is None:
            fields = self.clean_fields(fields or {'title': source.stem})
        target = source
        owned = None
        committed = False
        try:
            if mode != 'link':
                owned = self.root / 'files' / str(uuid4())
                owned.mkdir(parents=True)
                target = owned / source.name
                shutil.copy2(source, target)
                with target.open('rb') as stream:
                    os.fsync(stream.fileno())
            if digest(target) != sha or digest(source) != sha:
                raise CollectionError('File changed during import; the original was retained.')
            with self.connection(True) as db:
                if db.execute('SELECT 1 FROM files WHERE sha256=?', (sha,)).fetchone():
                    raise CollectionError('Identical contents are already catalogued, possibly in Trash.')
                if item_id is None:
                    item_id = self._save(db, fields)
                else:
                    row = db.execute('SELECT trashed FROM items WHERE id=?', (item_id,)).fetchone()
                    if row is None or row[0]:
                        raise CollectionError('The attachment destination is unavailable.')
                    db.execute('UPDATE items SET revision=revision+1,modified=? WHERE id=?', (now(), item_id))
                db.execute('INSERT INTO files VALUES(?,?,?,?,?,?,?)', (str(uuid4()), item_id, str(target), str(source), mode, sha, target.stat().st_size))
            committed = True
            warning = ''
            if mode == 'move':
                try:
                    finish_move(source, target, sha)
                except (OSError, ValueError) as exc:
                    warning = 'Imported successfully; source retained: ' + str(exc)
            return item_id, warning
        except (OSError, ValueError) as exc:
            raise CollectionError(str(exc)) from exc
        finally:
            if owned and not committed:
                shutil.rmtree(owned)

    def relocate(self, file_id, path):
        path = Path(path).expanduser().resolve(strict=True)
        with self.connection(True) as db:
            row = db.execute('SELECT * FROM files WHERE id=?', (file_id,)).fetchone()
            if row is None or row['mode'] != 'link':
                raise CollectionError('Only linked attachments can be relocated.')
            if digest(path) != row['sha256']:
                raise CollectionError('The replacement file has different contents.')
            db.execute('UPDATE files SET path=?,source=? WHERE id=?', (str(path), str(path), file_id))
