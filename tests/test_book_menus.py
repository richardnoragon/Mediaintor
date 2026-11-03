"""Book menus retain action routing and survive reopening the module."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QPushButton
from mediainator.settings import defaults, SettingsStore
from mediainator.window import Bookinator, Hub
from mediainator.database_info import COLLECTION_MENU_MODULES, DATABASE_MODULES, NO_DATABASE, database_path

APP = QApplication.instance() or QApplication([])


class BookMenuTests(unittest.TestCase):
    def test_menus_route_actions_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            state = defaults()
            state['bookinator_open'] = False
            with patch.object(Bookinator, 'edit_metadata') as edit, \
                 patch.object(Bookinator, 'open_imports') as imports, \
                 patch.object(Bookinator, 'open_duplicates') as duplicates, \
                 patch.object(Bookinator, 'open_discovery') as discovery, \
                 patch.object(Hub, 'choose_library') as choose, \
                 patch('mediainator.report_ui.ReportDialog') as report:
                hub = Hub(SettingsStore(Path(folder) / 'settings.json'), state, host_module='bookinator')
                hub.workspaces.timer.stop()
                hub.open_books()
                self.assertEqual([a.text() for a in hub.menuBar().actions() if a.isVisible()],
                                 ['Close', 'Actions', 'Tools', 'Settings', 'Help'])
                panel = hub.bookinator
                self.assertEqual([a.text() for a in hub.book_tools_menu.actions()],
                                 ['Report generator…', 'Catalog exporter…', 'Metadata editor…', 'File importer…', 'Duplicates…', 'Find / review…', 'Bulk edit / history…'])
                removed = {'Choose library…', 'Report generator…', 'Metadata editor…', 'File importer…', 'Duplicates…', 'Find / review…'}
                self.assertFalse(removed.intersection(b.text() for b in panel.findChildren(QPushButton)))
                self.assertFalse(panel.edit_action.isEnabled())
                self.assertFalse(panel.import_action.isEnabled())
                self.assertFalse(hub.choose_library_action.isEnabled())
                # Exercise routing without a real Calibre library or modal dialogs.
                panel.edit_action.setEnabled(True); panel.edit_action.trigger(); edit.assert_called_once()
                panel.import_action.setEnabled(True); panel.import_action.trigger(); imports.assert_called_once()
                panel.duplicates_action.trigger(); duplicates.assert_called_once()
                panel.discovery_action.trigger(); discovery.assert_called_once()
                panel.report_action.trigger(); report.assert_called_once(); report.return_value.show.assert_called_once()
                hub.choose_library_action.setEnabled(True); hub.choose_library_action.trigger(); choose.assert_called_once()
                hub.close_tab(hub.tabs.indexOf(panel))
                self.assertFalse(hub.book_tools_menu.menuAction().isVisible())
                hub.open_books()
                self.assertTrue(hub.book_tools_menu.menuAction().isVisible())
                self.assertEqual(len(hub.book_tools_menu.actions()), 7)
                self.assertIs(hub.book_tools_menu.actions()[2], hub.bookinator.edit_action)
                hub.close_tab(hub.tabs.indexOf(hub.bookinator))
                hub.deleteLater(); APP.processEvents()

    def test_other_module_menus_and_library_status(self):
        from mediainator.modules import launch_module, close_module
        cases = {
            'coininator': ['Report generator…', 'File importer…', 'Catalog exporter…'],
            'movieinator': ['Report generator…', 'File importer…'],
            'musicinator': ['Report generator…', 'File importer…'],
            'paperinator': ['Report generator…', 'File importer…'],
        }
        for module in COLLECTION_MENU_MODULES:
            cases[module] = ['Report generator…', 'File importer…', 'Catalog exporter…']
        cases['organizeinator'] = ['Report generator…', 'File references / collections…', 'Organization rules…', 'Find exact duplicates…', 'Analyze / organize folders…', 'Undo organization batch…', 'Catalog exporter…']
        for module in ('movieinator','musicinator','paperinator','coininator','stampinator','gameinator','pictureinator','recipeinator','currencyinator'):
            cases[module].insert(1, 'Metadata editor…')
        for module in ('documentinator','videoinator','organizeinator'):
            cases[module].insert(1, 'Metadata editor… (awaiting your input)')
        for labels in cases.values():
            if 'Catalog exporter…' in labels:labels.remove('Catalog exporter…')
            labels.insert(1, 'Catalog exporter…')
        cases['paperinator'].append('Bibliographies and LibreOffice…')
        cases['documentinator']=['Job history report…','Export job history…','PDF metadata settings…','View / save error log…']
        for module, labels in cases.items():
            with self.subTest(module=module), tempfile.TemporaryDirectory() as folder:
                state = defaults(); state['bookinator_open'] = False
                hub = Hub(SettingsStore(Path(folder) / 'settings.json'), state, host_module=module)
                hub.workspaces.timer.stop()
                launch_module(module, hub)
                self.assertEqual([a.text() for a in hub.menuBar().actions() if a.isVisible()],
                                 ['Close', 'Actions', 'Tools', 'Settings', 'Help'])
                panel = getattr(hub, module)
                settings, tools, actions = hub.module_menus[module]
                self.assertEqual([a.text() for a in tools.actions()], labels)
                self.assertTrue(tools.menuAction().isVisible())
                self.assertIn('Refresh', [a.text() for a in actions.actions()])
                self.assertEqual(panel.database_label.text(), NO_DATABASE)
                self.assertEqual(hub.statusBar().currentMessage(), NO_DATABASE)
                hub.show_database_settings(module)
                self.assertEqual(hub.appearance_dialog.database_details.text(), NO_DATABASE)
                hub.appearance_dialog.close()
                buttons = [b.text() for b in panel.findChildren(QPushButton)]
                self.assertFalse(set(labels).intersection(buttons))
                self.assertFalse({'Refresh', 'Reload library', 'Reload catalog'}.intersection(buttons))
                if module in COLLECTION_MENU_MODULES:
                    self.assertFalse({'Edit', 'Attach files…', 'Move to Trash', 'Restore'}.intersection(buttons))
                self.assertFalse(any(b.startswith(('Player:', 'Reader:')) for b in buttons))
                if module in ('movieinator', 'musicinator'):
                    self.assertIs(settings.actions()[1], panel.player_action)
                    self.assertEqual(hub.statusBar().currentMessage(),
                                     NO_DATABASE)
                    self.assertFalse(panel.import_action.isEnabled())
                elif module == 'paperinator':
                    self.assertIs(settings.actions()[1], panel.reader_action)
                    with patch.object(panel, 'reload') as reload:
                        panel.reload_action.setEnabled(True)
                        panel.reload_action.trigger()
                        reload.assert_called_once_with(explicit=True)
                self.assertTrue(close_module(module, hub))
                self.assertFalse(tools.menuAction().isVisible())
                launch_module(module, hub)
                self.assertEqual([a.text() for a in tools.actions()], labels)
                self.assertTrue(tools.menuAction().isVisible())
                close_module(module, hub)
                hub.deleteLater(); APP.processEvents()

    def test_configured_empty_databases_have_name_and_settings_details(self):
        from mediainator.modules import launch_module, close_module
        for module in DATABASE_MODULES:
            with self.subTest(module=module), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                state = defaults(); state['bookinator_open'] = False
                hub = Hub(SettingsStore(root / 'settings.json'), state, host_module=module,
                          movie_catalog=root / 'My movies.sqlite', music_catalog=root / 'My music.sqlite',
                          paper_library=root / 'papers', collection_library=root / 'collections')
                hub.workspaces.timer.stop()
                launch_module(module, hub)
                panel = getattr(hub, module)
                path = database_path(hub, module)
                self.assertEqual(panel.database_label.text(), path.name)
                self.assertEqual(hub.statusBar().currentMessage(), path.name)
                hub.module_menus[module][0].actions()[-1].trigger()
                dialog = hub.appearance_dialog
                self.assertEqual(dialog.module_choice.currentData(), module)
                self.assertEqual(dialog.tabs.currentIndex(), 2)
                self.assertIn(str(path.absolute()), dialog.database_details.text())
                self.assertIn(state['profile_id'], dialog.database_details.text())
                self.assertIn('Format: SQLite', dialog.database_details.text())
                dialog.close()
                close_module(module, hub)
                hub.deleteLater(); APP.processEvents()

    def test_process_hub_database_details_for_closed_modules(self):
        from mediainator.process_hub import ProcessHub
        from mediainator.process_settings import ProcessSettingsStore
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            store = ProcessSettingsStore(root / 'settings.json')
            state = store.load(); state['bookinator_open'] = False; store.save(state)
            hub = ProcessHub(store, state, live=True, app_data=root / 'data',
                             movie_catalog=root / 'Chosen movies.sqlite')
            hub.show_appearance()
            dialog = hub.appearance_dialog
            for module in DATABASE_MODULES:
                dialog.module_choice.setCurrentIndex(dialog.module_choice.findData(module))
                path = database_path(hub, module)
                self.assertIsNotNone(path)
                self.assertIn(str(path.absolute()), dialog.database_details.text())
                self.assertIn('File has not been created yet.', dialog.database_details.text())
                self.assertFalse(path.exists())
            self.assertEqual(database_path(hub, 'movieinator'), root / 'Chosen movies.sqlite')
            dialog.close(); hub.deleteLater(); APP.processEvents()
