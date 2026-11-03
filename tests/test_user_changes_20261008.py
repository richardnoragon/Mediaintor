"""User-approved common menus and temporary manual-only Book refresh."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from PyQt6.QtWidgets import QApplication,QPushButton,QMenuBar
from mediainator.settings import defaults,SettingsStore
from mediainator.window import Hub
from mediainator.report_ui import ReportDialog
APP=QApplication.instance() or QApplication([])

class CommonMenuTests(unittest.TestCase):
    def test_report_settings_menu_and_manual_book_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            state=defaults();state['bookinator_open']=False
            hub=Hub(SettingsStore(Path(folder)/'settings.json'),state,host_module='bookinator')
            hub.workspaces.timer.stop();hub.open_books();panel=hub.bookinator
            self.assertFalse(panel.refresh_timer.isActive())
            self.assertEqual([a.text() for a in hub.book_actions_menu.actions()],['Add','Edit','Attach Files','Move to Trash','Restore','Refresh'])
            self.assertIn(panel.bulk_action,hub.book_tools_menu.actions())
            panel.loader=Mock(active=False);panel.library=Path(folder);panel.retry.setEnabled(True)
            panel.auto_refresh();panel.after_metadata();panel.loader.load.assert_not_called()
            with patch('mediainator.reader.external_readers',return_value=[]):panel.retry.trigger()
            panel.loader.load.assert_called_once();panel.loader=None;panel.library=None
            callbacks=['load_slot','save_slot','delete_slot','choose_items']
            from contextlib import ExitStack
            with ExitStack() as stack:
                mocks=[stack.enter_context(patch.object(ReportDialog,n)) for n in callbacks]
                dialog=ReportDialog(panel,'bookinator',hub)
                self.assertEqual(dialog.windowTitle(),'Report settings')
                menu=dialog.findChild(QMenuBar).actions()[0].menu()
                self.assertEqual([a.text() for a in menu.actions()],['Load preference','Save preference','Delete preference','Choose report items…'])
                for action in menu.actions():action.trigger()
                for m in mocks:m.assert_called_once()
                self.assertFalse({'Load preference','Save preference','Delete preference','Choose report items…'} & {b.text() for b in dialog.findChildren(QPushButton)})
                dialog.reject();dialog.deleteLater()
            hub.close_tab(hub.tabs.indexOf(panel));hub.deleteLater();APP.processEvents()

    def test_close_action_uses_window_close_review_and_save(self):
        from mediainator.module_host import ModuleHost
        with tempfile.TemporaryDirectory() as folder:
            state=defaults();state['bookinator_open']=False
            hub=ModuleHost(SettingsStore(Path(folder)/'settings.json'),state,host_module='bookinator')
            hub.open_books();hub.show()
            self.assertIsNone(hub.close_action.menu())
            with patch.object(hub,'review_close',return_value=False) as review, patch.object(hub,'save_geometry') as save:
                hub.close_action.trigger()
                review.assert_called_once();save.assert_not_called()
                self.assertTrue(hub.isVisible());self.assertFalse(hub.closing)
            with patch.object(hub,'review_close',return_value=True), patch.object(hub.workspaces,'flush',return_value=True) as flush, patch.object(hub,'save_geometry',wraps=hub.save_geometry) as save:
                hub.close_action.trigger()
                flush.assert_called_once_with(closing=True);save.assert_called_once()
                self.assertFalse(hub.isVisible())
            self.assertTrue((Path(folder)/'settings.json').exists())
            hub.deleteLater();APP.processEvents()

    def test_hub_settings_menu_replaces_button(self):
        from mediainator.process_hub import ProcessHub
        from mediainator.process_settings import ProcessSettingsStore
        with tempfile.TemporaryDirectory() as folder:
            store=ProcessSettingsStore(Path(folder)/'settings.json');state=store.load();state['bookinator_open']=False;store.save(state)
            hub=ProcessHub(store,state)
            self.assertNotIn('Settings…',[b.text() for b in hub.findChildren(QPushButton)])
            menu=next(a.menu() for a in hub.menuBar().actions() if a.text()=='Settings')
            self.assertEqual(menu.actions()[0].text(),'Preferences…')
            menu.actions()[0].trigger();self.assertIsNotNone(hub.appearance_dialog)
            hub.appearance_dialog.close();hub.sync_timer.stop();hub.workspaces.timer.stop();hub.processes.timer.stop();hub.deleteLater();APP.processEvents()
