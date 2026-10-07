import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from PyQt6.QtCore import QLockFile
from mediainator.hub_store import HubStore
from mediainator.modules import MODULES
from mediainator.process_settings import ProcessSettingsStore
from mediainator.settings import SettingsStore, SettingsError, defaults


class HubStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.path = self.root/'Hub.db'

    def test_migration_preserves_identity_preferences_and_original_json(self):
        old = defaults(); old.update(music_player='vlc', library='/existing/calibre', import_mode='copy')
        legacy = SettingsStore(self.root/'settings.json'); legacy.save(old)
        original = legacy.path.read_bytes()
        store = HubStore(self.path); self.assertEqual(store.load(), old)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM users').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM modules').fetchone()[0], len(MODULES))
            self.assertEqual(db.execute('SELECT id FROM profiles').fetchone()[0], old['profile_id'])
            self.assertEqual(db.execute("SELECT module_id FROM module_settings WHERE key='music_player'").fetchone()[0], 'musicinator')
            self.assertEqual(db.execute('SELECT path FROM library_connections').fetchone()[0], '/existing/calibre')
        old['import_mode'] = 'link'; store.save(old)
        self.assertEqual(store.load()['import_mode'], 'link')
        self.assertEqual(legacy.path.read_bytes(), original)

    def test_database_is_authoritative_and_concurrent_snapshots_merge(self):
        hub = ProcessSettingsStore(self.path); hs = hub.load()
        game = ProcessSettingsStore(self.path, 'gameinator'); gs = game.load()
        gs['gameinator_view'] = 'List'; game.save(gs)
        hs['import_mode'] = 'copy'; hub.save(hs)
        self.assertEqual(hub.disk.load()['gameinator_view'], 'List')
        (self.root/'settings.json').write_text('invalid old file')
        self.assertEqual(hub.disk.load()['import_mode'], 'copy')

    def test_bad_legacy_or_failed_migration_leaves_no_database(self):
        (self.root/'settings.json').write_text('{broken')
        with self.assertRaises(SettingsError): HubStore(self.path).load()
        self.assertFalse(self.path.exists())
        (self.root/'settings.json').unlink()
        with patch.object(HubStore, 'write', side_effect=sqlite3.OperationalError('disk full')):
            with self.assertRaises(SettingsError): HubStore(self.path).load()
        self.assertFalse(self.path.exists())
        self.assertFalse(list(self.root.glob('*.tmp')))

    def test_live_legacy_module_blocks_migration(self):
        folder = self.root/'module-runtime/gameinator'; folder.mkdir(parents=True)
        lock = QLockFile(str(folder/'instance.lock')); self.assertTrue(lock.tryLock(0))
        try:
            with self.assertRaisesRegex(SettingsError, 'Close all module windows'): HubStore(self.path).load()
            self.assertFalse(self.path.exists())
        finally: lock.unlock()

    def test_unknown_schema_preserved(self):
        store = HubStore(self.path); store.load()
        with sqlite3.connect(self.path) as db: db.execute('PRAGMA user_version=99')
        before = self.path.read_bytes()
        with self.assertRaises(SettingsError): store.load()
        self.assertEqual(self.path.read_bytes(), before)

    def test_connections_do_not_create_or_merge_catalogs(self):
        store = HubStore(self.path); store.load()
        paths = [('gameinator', 'catalog', self.root/'games/catalog.sqlite'), ('stampinator','catalog',self.root/'stamps/catalog.sqlite')]
        store.register_connections(paths)
        self.assertFalse((self.root/'games').exists()); self.assertFalse((self.root/'stamps').exists())
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(DISTINCT path) FROM library_connections').fetchone()[0],2)

    def test_two_modules_cannot_share_a_database(self):
        store = HubStore(self.path); store.load()
        shared = self.root/'shared.sqlite'
        with self.assertRaisesRegex(SettingsError, 'own database'):
            store.register_connections([('gameinator','catalog',shared), ('stampinator','catalog',shared)])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM library_connections').fetchone()[0], 0)

    def test_module_cannot_use_a_hard_link_to_hub_database(self):
        import os
        store = HubStore(self.path); before = store.load()
        alias = self.root/'movie.sqlite'; os.link(self.path, alias)
        with self.assertRaisesRegex(SettingsError, 'hard links'):
            store.register_connections([('movieinator','catalog',alias)])
        self.assertEqual(store.load(), before)

    def test_existing_database_registers_new_module_before_connections(self):
        from contextlib import closing
        store = HubStore(self.path)
        before = store.load()
        with closing(store.connect()) as db, db:
            db.execute("DELETE FROM modules WHERE id='organizeinator'")
            preferences = db.execute('SELECT * FROM preferences ORDER BY key').fetchall()
        target = self.root / 'organizer' / 'catalog.sqlite'
        store.register_connections([('organizeinator', 'catalog', target)])
        store.register_connections([('organizeinator', 'catalog', target)])
        self.assertEqual(store.load(), before)
        self.assertFalse(target.exists())
        with closing(store.connect()) as db:
            self.assertEqual(db.execute('SELECT * FROM preferences ORDER BY key').fetchall(), preferences)
            self.assertEqual(db.execute("SELECT name FROM modules WHERE id='organizeinator'").fetchone()[0], 'Organize-inator')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM library_connections WHERE module_id='organizeinator'").fetchone()[0], 1)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
