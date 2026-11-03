import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QMessageBox
from mediainator.modules import MODULES, launch_module, close_module, module_panel
from mediainator.settings import defaults, SettingsStore, SettingsError
from mediainator.window import Hub

APP = QApplication.instance() or QApplication([])


class HubModuleSettingsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.state = defaults(); self.state['bookinator_open'] = False
        self.store = SettingsStore(self.root / 'settings.json')
        self.hub = Hub(self.store, self.state, collection_library=self.root / 'collections')
        self.hub.workspaces.timer.stop(); self.hub.workspaces.starting = False
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for panel in self.hub.collections.values():
            if panel.editor: panel.editor.discard()
            panel.shutdown()
        for name in ('movieinator', 'musicinator', 'paperinator'):
            panel = getattr(self.hub, name, None)
            if panel: panel.shutdown()
        if self.hub.appearance_dialog: self.hub.appearance_dialog.close()
        self.hub.deleteLater(); APP.processEvents()

    def settings(self):
        self.hub.show_appearance(); return self.hub.appearance_dialog

    def test_all_registry_buttons_launch_focus_and_close(self):
        for module in MODULES:
            with self.subTest(module=module.id):
                button = self.hub.module_tiles[module.id]
                self.assertEqual(button.text(), module.name); self.assertTrue(button.icon().isNull())
                self.assertEqual(self.hub.module_launchers.status_labels[module.id].text().strip(), '')
                button.click(); panel = module_panel(module.id, self.hub)
                self.assertEqual(self.hub.module_launchers.status_labels[module.id].text(), 'Running')
                self.assertIsNotNone(panel); self.assertIs(self.hub.tabs.currentWidget(), panel)
                button.click(); self.assertIs(module_panel(module.id, self.hub), panel)
                self.assertEqual(self.hub.tabs.count(), 2)
                self.assertTrue(close_module(module.id, self.hub))
                self.assertIsNone(module_panel(module.id, self.hub)); self.assertEqual(self.hub.tabs.count(), 1)
                self.assertFalse(self.store.load()[module.id + '_open'])
                self.assertEqual(self.hub.module_launchers.status_labels[module.id].text().strip(), '')
        self.assertFalse(close_module('missing', self.hub))

    def test_every_module_registers_editable_settings_without_launch(self):
        dialog = self.settings()
        self.assertEqual(dialog.module_choice.count(), len(MODULES))
        for module in MODULES:
            dialog.module_choice.setCurrentIndex(dialog.module_choice.findData(module.id))
            self.assertEqual(set(dialog.module_controls), {s.key for s in module.settings})
            if module.id!='documentinator':self.assertTrue(module.settings)
            else:self.assertEqual(module.settings,()) # File workspace has no catalog-view preference.
            for setting in module.settings:
                if setting.choices:
                    self.assertTrue(dialog.change(setting.key, setting.choices[-1]))
                    self.assertEqual(self.store.load()[setting.key], setting.choices[-1])
            self.assertIsNone(module_panel(module.id, self.hub))
        self.assertEqual(self.hub.tabs.count(), 1)

    def test_live_and_future_view_settings(self):
        dialog = self.settings()
        for module in MODULES:
            launch_module(module.id, self.hub); panel = module_panel(module.id, self.hub)
            dialog.module_choice.setCurrentIndex(dialog.module_choice.findData(module.id))
            if module.id=='documentinator':
                self.assertTrue(panel.run_action.isEnabled());close_module(module.id,self.hub);continue
            setting = module.settings[0]
            new = setting.choices[-1]
            self.assertTrue(dialog.change(setting.key, new))
            control = panel.startup if module.id == 'paperinator' else panel.view
            self.assertEqual(control.currentText(), new)
            self.assertTrue(close_module(module.id, self.hub))
            launch_module(module.id, self.hub); panel = module_panel(module.id, self.hub)
            control = panel.startup if module.id == 'paperinator' else panel.view
            self.assertEqual(control.currentText(), new)
            close_module(module.id, self.hub)

    def test_general_preferences_persist_and_apply_to_future_imports(self):
        dialog = self.settings(); self.assertTrue(dialog.change('import_mode', 'copy'))
        panel = self.hub.open_collection('recipeinator')
        self.assertEqual(panel.open_import().file_options.mode(), 'copy')
        dialog.module_choice.setCurrentIndex(dialog.module_choice.findData('currencyinator'))
        self.assertNotIn('reporting_currency', dialog.module_controls)
        currency = self.hub.open_collection('currencyinator')
        self.assertEqual(currency.open_import().file_options.mode(), 'copy')
        self.assertEqual(self.store.load()['import_mode'], 'copy')

    def test_failed_saves_and_invalid_values_preserve_state(self):
        dialog = self.settings(); before = self.store.path.read_bytes()
        with patch.object(self.store, 'save', side_effect=SettingsError('disk full')):
            self.assertFalse(dialog.change('import_mode', 'link'))
        self.assertEqual(self.state['import_mode'], 'move'); self.assertEqual(self.store.path.read_bytes(), before)
        self.assertFalse(dialog.change('reporting_currency', 'not-a-currency'))
        self.assertEqual(self.state['reporting_currency'], 'EUR')
        self.assertFalse(dialog.change('movie_player', '"unterminated'))

    def test_registry_close_cannot_discard_drafts(self):
        panel = self.hub.open_collection('gameinator'); panel.add_item(); panel.editor.title.setText('Unsaved')
        with patch('mediainator.collection_ui.QMessageBox.question', return_value=QMessageBox.StandardButton.Cancel):
            self.assertFalse(close_module('gameinator', self.hub))
        self.assertTrue(panel.editor.dirty())
        self.assertEqual(self.hub.module_launchers.status_labels['gameinator'].text(), 'Running')

    def test_shared_appearance_reaches_open_and_new_modules(self):
        dialog = self.settings(); launch_module('bookinator', self.hub)
        from mediainator.settings import appearance_defaults
        self.hub.appearance.change(dict(appearance_defaults(), theme='Dark'))
        panel = self.hub.open_collection('recipeinator')
        self.assertEqual(panel.palette().color(panel.backgroundRole()), APP.palette().color(panel.backgroundRole()))
        self.assertEqual(self.store.load()['appearance']['theme'], 'Dark')
