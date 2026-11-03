import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from urllib.error import HTTPError
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QComboBox, QDialogButtonBox
from mediainator.collection_specs import SPECS, validate_fields
from mediainator.collection_store import CollectionStore, CollectionError
from mediainator.coin_metadata import normalize, combine, search, details, issues, issue_fields, Numista
from mediainator.coin_metadata_dialog import review, CoinDownloadDialog, _workers
from mediainator.collection_ui import CollectionPanel, CollectionEditor
from mediainator.settings import defaults
from mediainator.modules import MODULES

APP = QApplication.instance() or QApplication([])
TYPE = dict(id=123, category='coin', title='2 Euro', issuer={'name': 'Germany'}, value={'text': '2 Euro', 'currency': {'name': 'Euro'}},
    composition={'text': 'Bimetallic'}, weight=8.5, diameter=25.75, min_year=2006, max_year=2020,
    obverse={'description': 'Eagle', 'picture': 'https://en.numista.com/obverse.jpg'}, reverse={'description': 'Map'},
    references=[{'catalogue': {'name': 'KM'}, 'number': '123'}])


class CoinTests(unittest.TestCase):
    def setUp(self):
        consent=patch('mediainator.online_metadata.gate',return_value=True);consent.start();self.addCleanup(consent.stop)
    def test_normalization_preserves_units_ids_and_year_range(self):
        value = normalize(TYPE)
        self.assertEqual(value['country'], 'Germany'); self.assertEqual(value['weight'], '8.5')
        self.assertEqual(value['catalogue'], 'KM 123'); self.assertEqual(value['numista_id'], '123')
        self.assertEqual(value['years'], '2006 – 2020'); self.assertNotIn('year', value)
        self.assertNotIn('quantity', value); self.assertNotIn('price', value)
        self.assertEqual(value['obverse'], 'Eagle'); self.assertEqual(value['currency'], 'Euro')

    def test_type_search_and_specific_issue(self):
        calls = []
        def get(path):
            calls.append(path)
            return TYPE if '/types/123?' in path else {'types': [TYPE]}
        self.assertEqual(search('N#123', get)[0]['id'], 123)
        self.assertEqual(search('Germany euro', get)[0]['title'], '2 Euro')
        self.assertIn('category=coin', calls[-1])
        self.assertEqual(details(123, get)['numista_id'], '123')
        issue = dict(id=9, year=2006, mint_letter='D', mintage=23645000)
        self.assertEqual(issues(123, lambda path: [issue]), [issue])
        self.assertEqual(issue_fields(issue)['mintage'], '23645000')
        with self.assertRaises(ValueError): details('../bad', get)
        self.assertEqual(search('note', lambda path: {'types': [dict(TYPE, category='banknote')]}), [])

    def test_three_policies_protect_personal_fields_and_absent_values(self):
        existing = dict(title='My coin', notes='Family gift', price='50', grade='XF', quantity=2, status='Owned', year='2006')
        incoming = {'title': 'Catalog coin', 'country': 'Germany'}
        self.assertEqual(combine(existing, incoming, 'keep')[0], existing)
        merged, conflicts = combine(existing, incoming, 'merge'); self.assertEqual(conflicts, ['title'])
        self.assertEqual(merged['country'], 'Germany')
        selected, conflicts = combine(existing, incoming, 'merge', {'title': 'incoming'}); self.assertFalse(conflicts)
        for policy in ('overwrite', 'merge'):
            value, _ = combine(existing, incoming, policy)
            for field in ('notes', 'price', 'grade', 'quantity', 'status', 'year'): self.assertEqual(value[field], existing[field])
        for key in ('notes', 'price', 'rating', 'status'):
            with self.assertRaises(ValueError): combine(existing, {key: 'bad'}, 'overwrite')

    def test_download_handoff_is_a_draft_until_saved(self):
        from PyQt6.QtWidgets import QDialog
        with tempfile.TemporaryDirectory() as folder:
            store = CollectionStore(folder, 'coininator', str(uuid4())); store.initialize()
            key = store.save({'title': 'My coin', 'notes': 'Gift', 'quantity': 1})
            panel = CollectionPanel(SPECS['coininator'], defaults(), lambda: None, store)
            editor = CollectionEditor(panel, store.get(key))
            selected, _ = combine(editor.values(), normalize(TYPE), 'overwrite')
            with patch('mediainator.coin_metadata_dialog.CoinDownloadDialog') as factory:
                factory.return_value.exec.return_value = QDialog.DialogCode.Accepted
                factory.return_value.selected = selected
                editor.download_metadata()
            self.assertTrue(editor.dirty()); self.assertEqual(store.get(key).title, 'My coin')
            self.assertTrue(editor.save_changes(), editor.status.text())
            self.assertEqual(store.get(key).title, '2 Euro'); self.assertEqual(store.get(key).fields['notes'], 'Gift')
            panel.shutdown(); panel.deleteLater(); APP.processEvents()

    def test_authentication_and_failures(self):
        with self.assertRaisesRegex(ValueError, 'API key'): Numista('').get('/types?q=Euro')
        opener = unittest.mock.Mock()
        opener.open.side_effect = HTTPError('https://api.numista.com', 429, 'Quota', {}, None)
        with patch('mediainator.coin_metadata.build_opener', return_value=opener):
            with self.assertRaisesRegex(ValueError, 'quota'): Numista('secret').get('/types?q=Euro')
        req = opener.open.call_args.args[0]
        self.assertEqual(req.get_header('Numista-api-key'), 'secret'); self.assertNotIn('secret', req.full_url)

    def test_own_database_and_hub_registration(self):
        self.assertTrue(next(m for m in MODULES if m.id == 'coininator').available)
        with tempfile.TemporaryDirectory() as folder:
            store = CollectionStore(Path(folder)/'coins', 'coininator', str(uuid4())); store.initialize()
            key = store.save(dict(normalize(TYPE), quantity=2, status='Owned', notes='Mine'))
            self.assertEqual(store.get(key).fields['quantity'], 2)
            with self.assertRaises(CollectionError):
                CollectionStore(Path(folder)/'coins', 'stampinator', store.profile).initialize()

    def test_review_choices(self):
        for mode in ('keep', 'overwrite', 'merge'):
            failures = []
            def choose():
                dialog = APP.activeModalWidget()
                try:
                    buttons = dialog.findChild(QDialogButtonBox)
                    self.assertFalse(buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled())
                    policy = dialog.findChild(QComboBox, 'metadata_policy'); policy.setCurrentIndex(policy.findData(mode))
                    if mode == 'merge':
                        c = dialog.findChild(QComboBox, 'metadata_choice_title'); c.setCurrentIndex(c.findData('incoming'))
                    buttons.button(QDialogButtonBox.StandardButton.Ok).click()
                except BaseException as exc: failures.append(exc); dialog.reject()
            QTimer.singleShot(0, choose)
            selected = review(None, {'title': 'Local', 'status': 'Owned'}, {'title': 'Remote'})
            self.assertFalse(failures, failures); self.assertEqual(selected['title'], 'Local' if mode == 'keep' else 'Remote')

    def wait(self, predicate):
        deadline = time.monotonic() + 3
        while not predicate() and time.monotonic() < deadline: APP.processEvents(); time.sleep(.005)
        self.assertTrue(predicate())

    def test_async_search_preview_cancel_does_not_save(self):
        with tempfile.TemporaryDirectory() as folder:
            store = CollectionStore(folder, 'coininator', str(uuid4())); store.initialize()
            panel = CollectionPanel(SPECS['coininator'], defaults(), lambda: None, store)
            editor = CollectionEditor(panel); dialog = CoinDownloadDialog(editor); dialog.key.setText('test')
            with patch.object(Numista, 'get', return_value={'types': [TYPE]}):
                dialog.query.setText('Euro'); dialog.search(); self.wait(lambda: dialog.worker is None)
            self.assertEqual(dialog.results.count(), 1)
            dialog.results.setCurrentRow(0)
            with patch.object(Numista, 'get', side_effect=[TYPE, []]):
                dialog.load_type(); self.wait(lambda: dialog.worker is None)
            self.assertEqual(dialog.fields['numista_id'], '123'); self.assertTrue(dialog.use_button.isEnabled())
            self.assertEqual(store.load(), ()); self.assertFalse(editor.dirty())
            dialog.reject(); self.assertEqual(dialog.key.text(), '')
            def slow(*args): time.sleep(.05); return {'types': [TYPE]}
            other = CoinDownloadDialog(editor); other.key.setText('test'); other.query.setText('Euro')
            with patch.object(Numista, 'get', side_effect=slow):
                other.search(); other.reject(); self.wait(lambda: not _workers)
            self.assertFalse(other.records); self.assertFalse(editor.dirty())
            panel.shutdown(); panel.deleteLater(); APP.processEvents()


if __name__ == '__main__': unittest.main()
