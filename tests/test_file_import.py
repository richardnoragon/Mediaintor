import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from PyQt6.QtWidgets import QApplication
from mediainator.file_import import placed_editions, digest, finish_move
from mediainator.ebook_links import create_link, allowed_link
from mediainator.import_options import ImportOptions
from mediainator.settings import SettingsStore, defaults, validate, SettingsError
from mediainator.movie_store import MovieStore, MovieStoreError
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore, PaperStoreError

APP = QApplication.instance() or QApplication([])


class FileImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / 'source.epub'; self.source.write_bytes(b'original bytes')
        self.profile = str(uuid4())

    def test_movie_and_music_modes(self):
        for cls, kind in ((MovieStore, 'file'), (MusicStore, 'digital')):
            for mode in ('copy', 'move', 'link'):
                with self.subTest(store=cls.__name__, mode=mode):
                    self.source.write_bytes(b'original bytes')
                    store = cls(self.root / (cls.__name__ + mode) / 'catalog.sqlite', self.profile)
                    store.initialize()
                    file = dict(path=str(self.source))
                    copy = dict(kind=kind, **file) if kind == 'file' else dict(kind=kind, files=[file])
                    editions = [dict(label='Import', copies=[copy])]
                    store.apply_group('create', editions, title='Imported', file_mode=mode)
                    paths = list(store.known_paths())
                    self.assertEqual(len(paths), 1)
                    self.assertEqual(Path(paths[0]).read_bytes(), b'original bytes')
                    self.assertEqual(self.source.exists(), mode != 'move')
                    self.assertEqual(paths[0] == str(self.source), mode == 'link')
                    self.assertEqual(file['path'], str(self.source))

    def test_failed_commit_preserves_source_and_removes_staging(self):
        store = MovieStore(self.root / 'movies.sqlite', self.profile); store.initialize()
        editions = [dict(label='Imported', copies=[dict(kind='file', path=str(self.source))])]
        with self.assertRaises(MovieStoreError):
            store.apply_group('attach', editions, movie_id='missing', file_mode='move')
        self.assertTrue(self.source.exists())
        self.assertFalse(list((self.root / 'movies-files').rglob('*.epub')))

    def test_paper_move_and_rollback(self):
        store = PaperStore(self.root / 'paper', self.profile); store.initialize()
        with self.assertRaises(PaperStoreError):
            store.import_document(self.source, 'move', item_id='missing')
        self.assertTrue(self.source.exists())
        store.import_document(self.source, 'move', item_fields=dict(title='Imported'))
        self.assertFalse(self.source.exists())
        self.assertEqual(Path(store.load().items[0].default_document.path).read_bytes(), b'original bytes')

    def test_changed_source_is_retained_after_commit(self):
        editions = [dict(copies=[dict(path=str(self.source))])]
        with self.assertRaises(ValueError):
            with placed_editions(editions, self.root / 'files', 'move') as placed:
                target = Path(placed[0]['copies'][0]['path'])
                self.source.write_bytes(b'changed')
        self.assertEqual(target.read_bytes(), b'original bytes')
        self.assertEqual(self.source.read_bytes(), b'changed')

    def test_ebook_link_registration_snapshot_and_reader_path(self):
        from mediainator.snapshot import inventory
        from mediainator.library import local_path
        library = self.root / 'books'; library.mkdir()
        target = library / 'book.epub'; target.write_bytes(self.source.read_bytes())
        create_link(library, target, self.source, digest(self.source))
        self.assertTrue(target.is_symlink())
        self.assertTrue(allowed_link(library, target))
        self.assertIn('book.epub', inventory(library))
        self.assertEqual(local_path(library, str(target)), target)
        self.assertTrue(self.source.exists())
        bad = library / 'metadata.db'; bad.symlink_to(self.source)
        self.assertFalse(allowed_link(library, bad))
        with self.assertRaises(Exception): inventory(library)

    def test_move_does_not_remove_destination_on_recovery(self):
        finish_move(self.source, self.source, digest(self.source))
        self.assertTrue(self.source.exists())

    def test_preference_is_optional_shared_and_persistent(self):
        settings = SettingsStore(self.root / 'settings.json'); state = defaults()
        owner = SimpleNamespace(state=state, save=lambda: settings.save(state))
        first = ImportOptions(owner); self.addCleanup(first.deleteLater)
        self.assertEqual(first.mode(), 'move')
        first.choice.setCurrentIndex(first.choice.findData('link'))
        self.assertEqual(state['import_mode'], 'move')
        first.remember.setChecked(True)
        second = ImportOptions(SimpleNamespace(state=settings.load())); self.addCleanup(second.deleteLater)
        self.assertEqual(second.mode(), 'link')
        state['import_mode'] = 'invalid'
        with self.assertRaises(SettingsError): validate(state)
