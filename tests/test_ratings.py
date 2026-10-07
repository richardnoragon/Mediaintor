"""Personal rating persistence, legacy migration, and shared Qt interactions."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget

from mediainator.catalog import Book
from mediainator.movie_store import MovieStore, MovieStoreError
from mediainator.movie_ui import Movieinator
from mediainator.music_store import MusicStore, MusicStoreError
from mediainator.music_ui import Musicinator
from mediainator.paper_store import PaperStore, PaperStoreError
from mediainator.paper_ui import Paperinator
from mediainator.rating_ui import RatingSelector
from mediainator.ratings import BookRatingStore, stars
from mediainator.settings import defaults
from mediainator.window import Bookinator

APP = QApplication.instance() or QApplication([])


class RatingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.profile = str(uuid4())

    def test_selector_mouse_keyboard_clear_and_grey_unrated(self):
        widget = RatingSelector()
        self.addCleanup(widget.close)
        changes = []
        widget.currentIndexChanged.connect(changes.append)
        self.assertEqual(''.join(b.text() for b in widget.buttons), '-----')
        self.assertTrue(all(b.isEnabled() and 'palette(mid)' in b.styleSheet() for b in widget.buttons))
        QTest.mouseClick(widget.buttons[3], Qt.MouseButton.LeftButton)
        self.assertEqual(''.join(b.text() for b in widget.buttons), '★★★★☆')
        self.assertTrue(all(not b.styleSheet() for b in widget.buttons))
        QTest.keyClick(widget.buttons[1], Qt.Key.Key_Space)
        self.assertEqual(widget.currentIndex(), 2)
        widget.clear_button.click()
        self.assertEqual(changes, [4, 2, 0])
        self.assertEqual(''.join(b.text() for b in widget.buttons), '-----')
        for n, button in enumerate(widget.buttons, 1):
            button.click()
            self.assertEqual(widget.currentIndex(), n)
            self.assertEqual(''.join(b.text() for b in widget.buttons), stars(n))
        for bad in (True, 0, 6, -1, 1.5):
            with self.assertRaises(ValueError):
                stars(bad)

    def test_legacy_conversion_all_values_profiles_and_once_only(self):
        for name, cls in (('movie', MovieStore), ('music', MusicStore)):
            with self.subTest(module=name):
                store = cls(self.root / f'{name}.sqlite', self.profile)
                add = store.add_movie if name == 'movie' else store.add_album
                ids = [add(dict(title=str(n))) for n in range(11)]
                other_profile = str(uuid4())
                key = 'movie_id' if name == 'movie' else 'album_id'
                flag = 'watched' if name == 'movie' else 'favourite'
                with sqlite3.connect(store.path) as db:
                    db.execute(f"ALTER TABLE {'movies' if name == 'movie' else 'albums'} DROP COLUMN catalog_metadata")
                    db.execute("UPDATE meta SET value='1' WHERE key='schema'")
                    for profile in (self.profile, other_profile):
                        for n, item_id in enumerate(ids):
                            db.execute(f'INSERT INTO personal(profile_id,{key},{flag},rating,modified_at) VALUES(?,?,?,?,?)',
                                       (profile, item_id, 1, n or None, 'unchanged'))
                for profile in (self.profile, other_profile):
                    reopened = cls(store.path, profile)
                    for n, item_id in enumerate(ids):
                        item = reopened.get(item_id)
                        self.assertEqual(item.rating, (n + 1) // 2 if n else None)
                        self.assertTrue(getattr(item, flag))
                        self.assertEqual(item.revision, 0)
                    reopened.initialize()  # must not halve ratings again
                    self.assertEqual(reopened.get(ids[8]).rating, 4)
                with sqlite3.connect(store.path) as db:
                    self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], '3')
                    self.assertEqual(db.execute('SELECT DISTINCT modified_at FROM personal').fetchall(), [('unchanged',)])

    def test_failed_migration_rolls_back_ratings_and_schema(self):
        for name, cls, error in (('movie', MovieStore, MovieStoreError), ('music', MusicStore, MusicStoreError)):
            store = cls(self.root / f'{name}.sqlite', self.profile)
            item = (store.add_movie if name == 'movie' else store.add_album)(dict(title='Legacy'))
            store.set_personal(item, True, 5)
            with sqlite3.connect(store.path) as db:
                db.execute("UPDATE meta SET value='1' WHERE key='schema'")
                db.execute('UPDATE personal SET rating=9')
                db.execute("CREATE TRIGGER fail_schema BEFORE UPDATE ON meta BEGIN SELECT RAISE(ABORT, 'test failure'); END")
            with self.assertRaises(error):
                store.load()
            with sqlite3.connect(store.path) as db:
                self.assertEqual(db.execute('SELECT rating FROM personal').fetchone()[0], 9)
                self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], '1')

    def test_invalid_legacy_rating_is_preserved(self):
        for name, cls, error in (('movie', MovieStore, MovieStoreError), ('music', MusicStore, MusicStoreError)):
            store = cls(self.root / f'{name}.sqlite', self.profile)
            item = (store.add_movie if name == 'movie' else store.add_album)(dict(title='Legacy'))
            store.set_personal(item, True, 5)
            with sqlite3.connect(store.path) as db:
                db.execute("UPDATE meta SET value='1' WHERE key='schema'")
                db.execute('UPDATE personal SET rating=11')
            before = store.path.read_bytes()
            with self.assertRaises(error):
                store.load()
            self.assertEqual(store.path.read_bytes(), before)

    def test_paper_legacy_ownership_and_failed_migration_preserve_library(self):
        store = PaperStore(self.root / 'paper', self.profile)
        store.add_item(dict(title='Legacy'))
        with sqlite3.connect(store.path) as db:
            db.execute('ALTER TABLE items DROP COLUMN rating')
            db.execute('ALTER TABLE items DROP COLUMN catalog_metadata')
            db.execute("UPDATE meta SET value='1' WHERE key='schema'")
        before = store.path.read_bytes()
        with self.assertRaises(PaperStoreError):
            PaperStore(store.root, str(uuid4())).load()
        self.assertEqual(store.path.read_bytes(), before)
        with sqlite3.connect(store.path) as db:
            db.execute("CREATE TRIGGER fail_schema BEFORE UPDATE ON meta BEGIN SELECT RAISE(ABORT, 'test failure'); END")
        with self.assertRaises(PaperStoreError):
            store.load()
        with sqlite3.connect(store.path) as db:
            self.assertNotIn('rating', [r[1] for r in db.execute('PRAGMA table_info(items)')])
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], '1')

    def test_book_storage_isolation_clear_and_corruption_preservation(self):
        args = (self.root / 'ratings', self.root / 'books', 'library-uuid', self.profile)
        store = BookRatingStore(*args)
        store.set('book-a', 4)
        store.set('book-b', 2)
        self.assertEqual(BookRatingStore(*args).load(), {'book-a': 4, 'book-b': 2})
        self.assertEqual(BookRatingStore(*args[:-1], str(uuid4())).load(), {})
        self.assertEqual(BookRatingStore(args[0], args[1], 'other-library', self.profile).load(), {})
        store.set('book-a', None)
        self.assertEqual(store.load(), {'book-b': 2})
        store.path.write_text('{broken')
        with self.assertRaises(ValueError):
            store.set('book-a', 5)
        self.assertEqual(store.path.read_text(), '{broken')

    def test_book_ui_persists_without_changing_calibre_or_reading_status(self):
        library = self.root / 'books'; library.mkdir()
        with sqlite3.connect(library / 'metadata.db') as db:
            db.execute('CREATE TABLE library_id(uuid TEXT)')
            db.execute("INSERT INTO library_id VALUES('library-uuid')")
        original = (library / 'metadata.db').read_bytes()
        host = QWidget(); host.store = SimpleNamespace(path=self.root / 'settings.json')
        self.addCleanup(host.close)
        state = defaults(); state['selected_book'] = '1'
        book = Book('1', 'Imported book', 'Author', (), (), uuid='book-uuid')
        tab = Bookinator(state, lambda: None)
        tab.setParent(host); tab.library = library; tab.books = (book,); tab.render()
        self.addCleanup(tab.close)
        self.assertTrue(tab.rating.isEnabled())
        tab.rating.buttons[4].click()
        self.assertEqual(tab.rating_store.load(), {'book-uuid': 5})
        self.assertEqual(tab.table.model().data(tab.table.model().index(0, 5)), '★★★★★')
        tab.render()
        self.assertEqual(tab.rating.currentIndex(), 5)
        with patch.object(BookRatingStore, 'set', side_effect=OSError('disk full')), patch('mediainator.window.QMessageBox.warning'):
            tab.rating.buttons[0].click()
        self.assertEqual(tab.rating.currentIndex(), 5)
        tab.rating.clear_button.click()
        self.assertEqual(tab.rating_store.load(), {})
        self.assertEqual(book.reading_status, 'Unknown')
        self.assertEqual((library / 'metadata.db').read_bytes(), original)

    def test_movie_music_uncompleted_items_rate_clear_and_rollback(self):
        for name, cls, ui, error in (('movie', MovieStore, Movieinator, MovieStoreError),
                                     ('music', MusicStore, Musicinator, MusicStoreError)):
            state = defaults()
            store = cls(self.root / f'{name}.sqlite', state['profile_id'])
            item_id = (store.add_movie if name == 'movie' else store.add_album)(dict(title='Imported'))
            state['selected_movie' if name == 'movie' else 'selected_album'] = item_id
            tab = ui(state, lambda: None, store=store)
            self.addCleanup(tab.close)
            tab.grid.setCurrentRow(0)
            self.assertTrue(tab.rating.isEnabled())
            tab.rating.buttons[2].click()
            self.assertEqual(store.get(item_id).rating, 3)
            self.assertFalse(getattr(store.get(item_id), 'watched' if name == 'movie' else 'favourite'))
            with patch.object(store, 'set_personal', side_effect=error('disk full')), patch(f'mediainator.{name}_ui.QMessageBox.warning'):
                tab.rating.buttons[4].click()
            self.assertEqual(tab.rating.currentIndex(), 3)
            tab.rating.clear_button.click()
            self.assertIsNone(store.get(item_id).rating)
            tab.reload()
            self.assertEqual(tab.rating.currentIndex(), 0)

    def test_paper_legacy_migration_rating_trash_restore_and_ui(self):
        state = defaults()
        store = PaperStore(self.root / 'paper', state['profile_id'])
        item_id = store.add_item(dict(type='Research paper', title='Imported paper'))
        with sqlite3.connect(store.path) as db:
            db.execute('ALTER TABLE items DROP COLUMN rating')
            db.execute('ALTER TABLE items DROP COLUMN catalog_metadata')
            db.execute("UPDATE meta SET value='1' WHERE key='schema'")
        self.assertIsNone(store.get_item(item_id).rating)
        state['selected_paper'] = item_id
        tab = Paperinator(state, lambda: None, store=store)
        self.addCleanup(tab.close)
        tab.table.selectRow(0)
        self.assertTrue(tab.rating.isEnabled())
        tab.rating.buttons[3].click()
        self.assertEqual(store.get_item(item_id).rating, 4)
        self.assertEqual(store.get_item(item_id).reading, 'Unread')
        self.assertEqual(store.get_item(item_id).revision, 0)
        with patch.object(store, 'set_rating', side_effect=PaperStoreError('disk full')), patch('mediainator.paper_ui.QMessageBox.warning'):
            tab.rating.buttons[1].click()
        self.assertEqual(tab.rating.currentIndex(), 4)
        batch = store.trash([('item', item_id)])
        store.restore(batch)
        self.assertEqual(PaperStore(store.root, state['profile_id']).get_item(item_id).rating, 4)
        tab.reload(); tab.table.selectRow(0); tab.rating.clear_button.click()
        self.assertIsNone(store.get_item(item_id).rating)
        for bad in (0, 6, True, 1.5):
            with self.assertRaises(PaperStoreError):
                store.set_rating(item_id, bad)
