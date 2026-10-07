"""Book-inator-owned data, kept outside the authoritative Calibre catalog."""
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4
from PyQt6.QtCore import QLockFile


class BookStoreError(ValueError):
    pass


class BookStore:
    def __init__(self, path):
        self.path = Path(path)

    def initialize(self):
        if self.path.exists(): return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(self.path) + '.init-lock')
        if not lock.tryLock(100): raise BookStoreError('Book database initialization is in progress; retry shortly.')
        stage = self.path.with_name(self.path.name + '.' + str(uuid4()) + '.tmp')
        try:
            if self.path.exists(): return
            with closing(sqlite3.connect(stage)) as db:
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    db.execute('CREATE TABLE migrations (source TEXT PRIMARY KEY)')
                    db.execute('''CREATE TABLE ratings (profile_id TEXT NOT NULL, library_path TEXT NOT NULL, library_uuid TEXT NOT NULL,
                        book_uuid TEXT NOT NULL, rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                        PRIMARY KEY(profile_id,library_path,library_uuid,book_uuid))''')
                    db.execute('''CREATE TABLE reading_progress (profile_id TEXT NOT NULL, library_id TEXT NOT NULL, book_uuid TEXT NOT NULL,
                        format TEXT NOT NULL, record_json TEXT NOT NULL, PRIMARY KEY(profile_id,library_id,book_uuid,format))''')
                    db.execute('PRAGMA user_version=1')
            os.replace(stage, self.path)
        finally:
            stage.unlink(missing_ok=True); lock.unlock()

    @contextmanager
    def connection(self):
        try:
            self.initialize()
            with closing(sqlite3.connect(self.path, timeout=.1)) as db:
                if db.execute('PRAGMA user_version').fetchone()[0] != 1:
                    raise BookStoreError('Unsupported Book-inator database; original preserved.')
                with db: yield db
        except sqlite3.Error as exc:
            raise BookStoreError('Book-inator database unavailable: ' + str(exc)) from exc

    def migrated(self, source):
        with self.connection() as db:
            return db.execute('SELECT 1 FROM migrations WHERE source=?', (str(source),)).fetchone() is not None

    def rating_identity(self, identity):
        return identity['profile_id'], identity['library'], identity['library_uuid']

    def migrate_ratings(self, source, identity, ratings):
        from .ratings import validate_rating
        for value in ratings.values(): validate_rating(value)
        with self.connection() as db:
            if db.execute('SELECT 1 FROM migrations WHERE source=?', (str(source),)).fetchone(): return
            for book, rating in ratings.items():
                if rating is not None:
                    db.execute('INSERT OR IGNORE INTO ratings VALUES (?,?,?,?,?)', (*self.rating_identity(identity), book, rating))
            db.execute('INSERT INTO migrations VALUES (?)', (str(source),))

    def ratings(self, identity):
        with self.connection() as db:
            return dict(db.execute('SELECT book_uuid,rating FROM ratings WHERE profile_id=? AND library_path=? AND library_uuid=?', self.rating_identity(identity)))

    def set_rating(self, identity, book, rating):
        from .ratings import validate_rating
        validate_rating(rating)
        with self.connection() as db:
            key = (*self.rating_identity(identity), book)
            if rating is None:
                db.execute('DELETE FROM ratings WHERE profile_id=? AND library_path=? AND library_uuid=? AND book_uuid=?', key)
            else:
                db.execute('INSERT INTO ratings VALUES (?,?,?,?,?) ON CONFLICT(profile_id,library_path,library_uuid,book_uuid) DO UPDATE SET rating=excluded.rating', (*key, rating))
        return self.ratings(identity)

    def migrate_progress(self, source, profile_id, records):
        rows = []
        for key, record in records.items():
            identity = json.loads(key)
            if not isinstance(identity, list) or len(identity) != 3 or not all(isinstance(v, str) and v for v in identity) or not isinstance(record, dict):
                raise BookStoreError('Invalid legacy progress identity; source preserved.')
            rows.append((profile_id, *identity, json.dumps(record)))
        with self.connection() as db:
            if db.execute('SELECT 1 FROM migrations WHERE source=?', (str(source),)).fetchone(): return
            db.executemany('INSERT OR IGNORE INTO reading_progress VALUES (?,?,?,?,?)', rows)
            db.execute('INSERT INTO migrations VALUES (?)', (str(source),))

    def progress(self, profile_id):
        with self.connection() as db:
            return {json.dumps([lib, book, fmt]): json.loads(record) for lib, book, fmt, record in db.execute(
                'SELECT library_id,book_uuid,format,record_json FROM reading_progress WHERE profile_id=?', (profile_id,))}

    def set_progress(self, profile_id, key, record):
        lib, book, fmt = json.loads(key)
        with self.connection() as db:
            db.execute('INSERT INTO reading_progress VALUES (?,?,?,?,?) ON CONFLICT(profile_id,library_id,book_uuid,format) DO UPDATE SET record_json=excluded.record_json',
                       (profile_id, lib, book, fmt, json.dumps(record)))
