"""End-to-end Qt workflows for the seven new module tiles and their catalogs."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication, QMessageBox
from mediainator.collection_specs import SPECS
from mediainator.modules import MODULES, launch_module
from mediainator.settings import SettingsStore, defaults, validate, SettingsError
from mediainator.window import Hub
from mediainator.workspace_ui import capture, check_idle, WorkspaceBusy
from mediainator.workspaces import snapshot

APP = QApplication.instance() or QApplication([])


class CollectionUITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.state = defaults(); self.state['bookinator_open'] = False
        self.settings = SettingsStore(self.root / 'settings.json')
        self.hub = Hub(self.settings, self.state, collection_library=self.root / 'collections')
        self.hub.workspaces.timer.stop(); self.hub.workspaces.starting = False
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for p in self.hub.collections.values():
            if p.editor: p.editor.discard()
            p.shutdown()
        self.hub.deleteLater(); APP.processEvents()

    def wait(self, dialog):
        deadline = time.monotonic() + 10
        while dialog.busy() and time.monotonic() < deadline:
            APP.processEvents(); time.sleep(.01)
        APP.processEvents(); self.assertFalse(dialog.busy(), dialog.status.text())

    def test_all_tiles_launch_focus_edit_and_remember(self):
        for module_id, spec in SPECS.items():
            if module_id=='documentinator':continue
            with self.subTest(module=module_id):
                self.assertTrue(next(m for m in MODULES if m.id == module_id).available)
                self.assertTrue(launch_module(module_id, self.hub))
                panel = self.hub.collections[module_id]
                self.assertIs(self.hub.tabs.currentWidget(), panel)
                panel.add_item(); editor = panel.editor
                editor.load(spec.sample); editor.title.setText('My ' + spec.singular)
                self.assertTrue(editor.save_changes(), editor.status.text())
                self.assertEqual(len(panel.items), 1)
                panel.view.setCurrentText('List'); panel.rating.setCurrentIndex(4)
                self.assertEqual(panel.store.load()[0].fields['rating'], 4)
                panel.search.setText('no-match'); self.assertEqual(panel.visible, ())
                panel.clear_filters(); self.assertEqual(len(panel.visible), 1)
                self.assertTrue(launch_module(module_id, self.hub)); self.assertIs(self.hub.collections[module_id], panel)
                self.assertTrue(self.settings.load()[module_id + '_open'])
        validate(self.state)

    def test_import_default_move_and_shared_preference(self):
        panel = self.hub.open_collection('recipeinator')
        source = self.root / 'letter.txt'; source.write_text('letter contents')
        dialog = panel.open_import([str(source)]); self.assertEqual(dialog.file_options.mode(), 'move')
        dialog.build_preview(); self.wait(dialog)
        self.assertEqual(dialog.table.rowCount(), 1); self.assertTrue(dialog.confirm.isEnabled())
        self.assertTrue(source.exists()); self.assertFalse(panel.items)
        dialog.apply(); self.wait(dialog)
        self.assertFalse(source.exists()); self.assertEqual(len(panel.items), 1)
        self.assertTrue(Path(panel.items[0].files[0]['path']).exists())
        dialog.file_options.choice.setCurrentIndex(dialog.file_options.choice.findData('link')); dialog.file_options.remember.setChecked(True)
        recipe = self.hub.open_collection('recipeinator')
        other = recipe.open_import(); self.assertEqual(other.file_options.mode(), 'link')

    def test_currency_import_creates_banknotes_and_accepts_attachments(self):
        panel = self.hub.open_collection('currencyinator')
        source = self.root / 'Banknote scan.pdf'; source.write_bytes(b'Example banknote scan')
        dialog = panel.open_import([str(source)])
        dialog.file_options.choice.setCurrentIndex(dialog.file_options.choice.findData('copy'))
        dialog.build_preview(); self.wait(dialog); dialog.apply(); self.wait(dialog)
        self.assertEqual(len(panel.items), 1)
        self.assertEqual(panel.items[0].fields['status'], 'Owned')
        self.assertEqual(len(panel.items[0].files), 1); self.assertTrue(source.exists())
        self.assertTrue(panel.acceptDrops())
        self.assertFalse(hasattr(panel, 'finance'))
        panel.edit_item()
        self.assertIn('serial_number', panel.editor.widgets)
        self.assertIn('watermark', panel.editor.widgets)
        self.assertNotIn('opening_balance', panel.editor.widgets)

    def test_source_url_is_opened_only_explicitly(self):
        panel = self.hub.open_collection('videoinator')
        with patch('mediainator.collection_ui.QDesktopServices.openUrl', return_value=True) as opened:
            panel.store.save(dict(title='Online tutorial', kind='YouTube / online video', source_url='https://www.youtube.com/watch?v=example'))
            panel.reload(); opened.assert_not_called()
            panel.open_url(); self.assertEqual(opened.call_args.args[0].toString(), 'https://www.youtube.com/watch?v=example')

    def test_unsaved_changes_cancel_tab_close_and_workspace_restore(self):
        empty = capture(self.hub)
        panel = self.hub.open_collection('gameinator'); panel.add_item(); panel.editor.title.setText('Unsaved')
        with patch('mediainator.collection_ui.QMessageBox.question', return_value=QMessageBox.StandardButton.Cancel):
            self.hub.close_tab(self.hub.tabs.indexOf(panel))
            self.assertIn('gameinator', self.hub.collections)
            self.assertFalse(self.hub.workspaces.restore(empty))
        self.assertTrue(panel.editor.dirty())

    def test_workspace_captures_restores_all_modules_and_selections(self):
        empty = capture(self.hub)
        for module_id in SPECS:
            panel = self.hub.open_collection(module_id)
            if module_id=='documentinator':
                ident=panel.store.add(dict(operation='Extract text',inputs=['sample.pdf'],destination=str(self.root/'output')))
                self.state['selected_documentinator']=ident
            else:panel.store.save(panel.spec.sample)
            panel.reload()
        full = snapshot(capture(self.hub))
        self.assertEqual(len(full['modules']), len(SPECS) + 1)
        self.assertEqual(full['active'], 'currencyinator')
        self.hub.workspaces.restore(empty)
        self.assertFalse(self.hub.collections)
        self.hub.workspaces.restore(full)
        self.assertEqual(set(self.hub.collections), set(SPECS))
        for module_id, panel in self.hub.collections.items():
            self.assertEqual(panel.current().id, full[module_id + '_selection']['item_id'])

    def test_settings_reopen_profiles_and_read_only_sample(self):
        panel = self.hub.open_collection('stampinator'); panel.store.save(panel.spec.sample)
        self.hub.persist()
        restarted = Hub(self.settings, self.settings.load(), collection_library=self.root / 'collections')
        restarted.workspaces.timer.stop(); self.addCleanup(restarted.deleteLater)
        self.assertEqual(len(restarted.collections['stampinator'].items), 1)
        state = defaults(); state['bookinator_open'] = False
        sample = Hub(SettingsStore(self.root / 'sample-settings.json'), state)
        sample.workspaces.timer.stop(); self.addCleanup(sample.deleteLater)
        for module_id in SPECS:
            p = sample.open_collection(module_id)
            self.assertFalse(p.actions['add'].isEnabled()); self.assertIsNone(p.store)
        self.assertFalse((self.root / 'data' / 'Collections').exists())

    def test_hidden_selection_is_not_replaced_by_another_item(self):
        panel = self.hub.open_collection('gameinator')
        first = panel.store.save(dict(title='First'))
        panel.store.save(dict(title='Second'))
        self.state['selected_gameinator'] = first; panel.reload()
        panel.search.setText('Second')
        self.assertEqual(self.state['selected_gameinator'], first)
        self.assertIsNone(panel.current())
        panel.clear_filters(); self.assertEqual(panel.current().id, first)

    def test_suite_cancel_preserves_multiple_new_module_drafts(self):
        for module_id in ('gameinator', 'recipeinator'):
            panel = self.hub.open_collection(module_id); panel.add_item(); panel.editor.title.setText('Unsaved ' + module_id)
        with patch('mediainator.close_review.collect', return_value=None):
            self.assertFalse(self.hub.review_close())
        self.assertTrue(all(p.editor.dirty() for p in self.hub.collections.values()))
        self.assertTrue(all(not p.store.load() for p in self.hub.collections.values()))

    def test_workspace_refuses_changes_during_background_import(self):
        panel = self.hub.open_collection('recipeinator'); dialog = panel.open_import()
        dialog.applying = True
        try:
            with self.assertRaises(WorkspaceBusy): check_idle(self.hub)
            self.assertFalse(panel.review_close())
        finally: dialog.applying = False

    def test_banknote_export_and_report_contain_collector_fields(self):
        import json
        from mediainator.reports import snapshot
        panel = self.hub.open_collection('currencyinator')
        panel.store.save(dict(title='Ten mark note', country='Germany', currency='Mark', serial_number='00042', grade='Fine'))
        panel.reload()
        path = self.root / 'banknotes.json'
        with patch('mediainator.report_ui.QFileDialog.getSaveFileName', return_value=(str(path), '')) as picker:
            panel.export()
            picker.assert_not_called()
            dialog=panel.export_dialog
            dialog.apply(dict(fields=['title','serial_number'],scope='all',sort='title',paths=False))
            dialog.generate()
            deadline=time.monotonic()+5
            while dialog.worker and time.monotonic()<deadline:APP.processEvents();time.sleep(.01)
            dialog.close()
        payload = json.loads(path.read_text())
        self.assertEqual(payload['items'][0]['serial_number'], '00042')
        self.assertNotIn('transactions', payload); self.assertNotIn('rates', payload)
        records, _ = snapshot(panel, 'currencyinator')
        record = next(iter(records.values()))
        self.assertEqual(record['serial_number'], '00042')
        self.assertNotIn('balance', record); self.assertNotIn('exchange_rates', record)

    def test_invalid_preferences_fail_without_mutating_settings(self):
        bad = dict(self.state, reporting_currency='euro')
        with self.assertRaises(SettingsError): self.settings.save(bad)
        bad = dict(self.state, gameinator_view='Tree')
        with self.assertRaises(SettingsError): validate(bad)
