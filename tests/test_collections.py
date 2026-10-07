"""Seven collection modules: persistence, imports, profile isolation and banknote collecting."""
from contextlib import closing
from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from mediainator.collection_specs import SPECS, validate_fields
from mediainator.collection_store import CollectionStore, CollectionError
from mediainator.collection_import import plan
from mediainator.file_import import digest


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.profile = str(uuid4())

    def store(self, module='documentinator'):
        store = CollectionStore(self.root / module, module, self.profile); store.initialize(); return store

    def test_each_domain_round_trips_and_rejects_unknown_fields(self):
        for module, spec in SPECS.items():
            with self.subTest(module=module):
                store = self.store(module)
                key = store.save(dict(spec.sample, notes='Personal notes', rating=5, tags='example, collection'))
                item = store.get(key)
                self.assertEqual((item.title, item.fields['rating']), (spec.sample['title'], 5))
                with self.assertRaises(CollectionError): store.save(dict(spec.sample, unrelated='bad'))
                self.assertEqual(CollectionStore(store.root, module, self.profile).get(key), item)

    def test_revision_conflict_preserves_newer_edit(self):
        store = self.store(); key = store.save(dict(title='Original')); item = store.get(key)
        store.save(dict(item.fields, title='Newer'), key, item.revision)
        with self.assertRaises(CollectionError): store.save(dict(item.fields, title='Stale'), key, item.revision)
        self.assertEqual(store.get(key).title, 'Newer')

    def test_profile_and_module_mismatch_are_rejected(self):
        store = self.store()
        with self.assertRaises(CollectionError): CollectionStore(store.root, 'documentinator', str(uuid4())).initialize()
        with self.assertRaises(CollectionError): CollectionStore(store.root, 'gameinator', self.profile).load()
        self.assertEqual(store.load(), ())

    def test_all_three_import_modes_in_every_domain(self):
        for module in SPECS:
            store = self.store(module)
            for mode in ('copy', 'move', 'link'):
                with self.subTest(module=module, mode=mode):
                    source = self.root / f'{module}-{mode}.txt'; source.write_text(module + mode)
                    fields = dict(SPECS[module].sample, title=mode)
                    key, warning = store.import_file(source, mode, fields, expected=digest(source))
                    imported = store.get(key); file = imported.files[0]
                    self.assertFalse(warning)
                    self.assertEqual(Path(file['path']).read_text(), module + mode)
                    self.assertEqual(source.exists(), mode != 'move')
                    self.assertEqual(file['path'] == str(source), mode == 'link')

    def test_preview_is_read_only_and_skips_duplicates_and_library(self):
        store = self.store(); source = self.root / 'source.txt'; source.write_text('data')
        before = list(store.root.iterdir())
        rows, skipped = plan([source, source], store.spec, {}, store.root)
        self.assertEqual(len(rows), 1); self.assertFalse(skipped)
        self.assertEqual(list(store.root.iterdir()), before); self.assertTrue(source.exists())
        store.import_file(source, 'copy', rows[0]['fields'], expected=rows[0]['sha256'])
        rows, skipped = plan([source, store.root], store.spec, store.known_files(), store.root)
        self.assertFalse(rows); self.assertEqual(len(skipped), 1)

    def test_changed_preview_and_failed_commit_keep_originals(self):
        store = self.store(); source = self.root / 'source.txt'; source.write_text('first')
        expected = digest(source); source.write_text('second')
        with self.assertRaises(CollectionError): store.import_file(source, 'move', dict(title='New'), expected=expected)
        with patch.object(store, '_save', side_effect=CollectionError('injected failure')):
            with self.assertRaises(CollectionError): store.import_file(source, 'move', dict(title='New'))
        self.assertEqual(source.read_text(), 'second'); self.assertFalse(store.load())
        self.assertFalse(list((store.root / 'files').glob('*')))

    def test_move_cleanup_failure_reports_saved_record_without_losing_files(self):
        store = self.store(); source = self.root / 'source.txt'; source.write_text('data')
        with patch('mediainator.collection_store.finish_move', side_effect=OSError('read-only source folder')):
            key, warning = store.import_file(source, 'move', dict(title='New'))
        self.assertIn('source retained', warning); self.assertTrue(source.exists()); self.assertIsNotNone(store.get(key))

    def test_trash_restore_and_duplicate_detection_preserve_attachments(self):
        store = self.store(); source = self.root / 'source.txt'; source.write_text('data')
        key, _ = store.import_file(source, 'copy', dict(title='New'))
        item = store.get(key); path = Path(item.files[0]['path'])
        store.trash(key, item.revision)
        self.assertFalse(store.load()); self.assertTrue(path.exists())
        with self.assertRaises(CollectionError): store.import_file(source, 'move', dict(title='Duplicate'))
        self.assertTrue(source.exists())
        store.trash(key, store.get(key).revision, True)
        self.assertEqual(len(store.load()), 1)

    def test_attach_and_relocate_link_checks_contents(self):
        store = self.store(); key = store.save(dict(title='Document'))
        source = self.root / 'source.txt'; source.write_text('data')
        store.import_file(source, 'link', item_id=key)
        item = store.get(key); self.assertEqual(item.revision, 2)
        replacement = self.root / 'moved.txt'; source.rename(replacement)
        store.relocate(item.files[0]['id'], replacement)
        self.assertEqual(store.get(key).files[0]['path'], str(replacement))
        wrong = self.root / 'wrong.txt'; wrong.write_text('wrong')
        with self.assertRaises(CollectionError): store.relocate(item.files[0]['id'], wrong)

    def test_input_validation(self):
        cases = [('videoinator', dict(title='Video', source_url='javascript:alert(1)')),
                 ('documentinator', dict(title='Document', document_date='2026-02-30')),
                 ('recipeinator', dict(title='Food', servings=-2)),
                 ('currencyinator', dict(title='Note', width=-2)),
                 ('currencyinator', dict(title='Note', price='NaN')),
                 ('stampinator', dict(title='Stamp', price='Infinity')),
                 ('gameinator', dict(title='Game', kind='Invalid'))]
        for module, fields in cases:
            with self.subTest(module=module), self.assertRaises(ValueError): validate_fields(SPECS[module], fields)
        self.assertEqual(validate_fields(SPECS['recipeinator'], dict(title='Soup', method='Mix\nCook'))['method'], 'Mix\nCook')


class BanknoteTests(unittest.TestCase):
    def test_banknotes_round_trip_and_preserve_legacy_ledger(self):
        import sqlite3
        import json
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); legacy = root / 'catalog.sqlite'
            with closing(sqlite3.connect(legacy)) as db, db:
                db.execute('CREATE TABLE items(id,fields)')
                db.execute('INSERT INTO items VALUES(?,?)', ('account', json.dumps(dict(title='Old account', opening_balance='123'))))
                db.execute('CREATE TABLE transactions(account_id,amount)')
                db.execute("INSERT INTO transactions VALUES('account','12.50')")
                db.execute('CREATE TABLE rates(base,quote,rate)')
                db.execute("INSERT INTO rates VALUES('USD','EUR','0.9')")
            original = legacy.read_bytes()
            attachment = root / 'old-statement.pdf'; attachment.write_bytes(b'old statement')
            store = CollectionStore(root, 'currencyinator', str(uuid4())); store.initialize()
            self.assertEqual(store.path.name, 'banknotes.sqlite')
            self.assertFalse(store.load())
            key = store.save(dict(title='Historic note', country='Germany', currency='Reichsmark',
                                  denomination='10', year='1929 / undated', serial_number='0000123A',
                                  catalogue='Pick reference', width='140.5', height='70', quantity=2,
                                  grade='Very Fine', price='12.30', status='Owned'))
            item = store.get(key)
            self.assertEqual(item.fields['serial_number'], '0000123A')
            self.assertEqual(item.fields['currency'], 'Reichsmark')
            store.save(dict(item.fields, grade='Extremely Fine'), item.id, item.revision)
            item = store.get(key); store.trash(key, item.revision)
            self.assertFalse(store.load()); self.assertEqual(len(store.load(True)), 1)
            store.trash(key, store.get(key).revision, restore=True)
            self.assertEqual(store.get(key).fields['grade'], 'Extremely Fine')
            store.initialize()
            self.assertEqual(legacy.read_bytes(), original)
            self.assertEqual(attachment.read_bytes(), b'old statement')
            with closing(sqlite3.connect(store.path)) as db:
                tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertFalse({'transactions', 'rates'} & tables)
