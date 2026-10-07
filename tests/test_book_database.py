import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from mediainator.book_store import BookStore, BookStoreError
from mediainator.ratings import BookRatingStore
from mediainator.progress import ProgressStore


class BookDatabaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.path = self.root/'Books/Bookinator.db'

    def test_ratings_migrate_once_preserving_json_and_profile_identity(self):
        old = BookRatingStore(self.root/'ratings', self.root/'calibre', 'library-id', 'profile')
        old.set('book', 4); original = old.path.read_bytes()
        new = BookRatingStore(self.root/'ratings', self.root/'calibre', 'library-id', 'profile', database=self.path)
        self.assertEqual(new.load(), {'book': 4})
        new.set('book', None); self.assertEqual(new.load(), {})
        self.assertEqual(old.path.read_bytes(), original)
        other = BookRatingStore(self.root/'ratings', self.root/'calibre', 'library-id', 'other', database=self.path)
        other.set('book', 2); self.assertEqual(new.load(), {})
        self.assertEqual(other.load(), {'book': 2})

    def test_progress_migration_and_updates_preserve_source(self):
        source = self.root/'reading-progress.json'
        key = json.dumps(['library', 'book', 'EPUB'])
        row = dict(path='/old.epub', position='epubcfi(/6/2)', content_hash='hash', last_read=None)
        source.write_text(json.dumps(dict(schema=1, records={key: row}))); original = source.read_bytes()
        new = ProgressStore(source, 'library', self.root/'annotations', database=self.path, profile_id='profile')
        self.assertEqual(new.records[key], row)
        changed = dict(row, path='/new.epub')
        new.database.set_progress('profile', key, changed)
        again = ProgressStore(source, 'library', self.root/'annotations', database=self.path, profile_id='profile')
        self.assertEqual(again.records[key], changed); self.assertEqual(source.read_bytes(), original)
        self.assertEqual(BookStore(self.path).progress('other'), {})

    def test_bad_progress_is_not_marked_migrated(self):
        store = BookStore(self.path)
        with self.assertRaises(ValueError): store.migrate_progress('source','profile', {'invalid-key':{}})
        self.assertFalse(store.migrated('source'))

    def test_unknown_schema_preserved(self):
        store = BookStore(self.path); store.initialize()
        with sqlite3.connect(self.path) as db: db.execute('PRAGMA user_version=99')
        original = self.path.read_bytes()
        with self.assertRaises(BookStoreError): store.progress('profile')
        self.assertEqual(self.path.read_bytes(), original)
