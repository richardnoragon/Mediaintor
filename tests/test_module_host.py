import fcntl
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QMessageBox
from mediainator.module_host import ModuleHost
from mediainator.process_settings import ProcessSettingsStore
from mediainator.activity import ActivityStore

APP = QApplication.instance() or QApplication([])


class ModuleHostTests(unittest.TestCase):
    def test_close_cancel_keeps_unsaved_work_and_reports_to_hub(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root/'settings.json'
            store = ProcessSettingsStore(path); state = store.load(); store.save(state)
            child_store = ProcessSettingsStore(path, 'gameinator')
            window = ModuleHost(child_store, child_store.load(), host_module='gameinator', collection_library=root/'collections')
            events = []
            window.service = SimpleNamespace(broadcast=events.append)
            try:
                window.show(); panel = window.collections['gameinator']
                help_menu=next(a.menu() for a in window.menuBar().actions() if a.text()=='Help')
                about=next(a for a in help_menu.actions() if a.text().startswith('About '))
                self.assertEqual(about.text(),'About Game-inator')
                with patch('mediainator.window.QMessageBox.about') as message:
                    about.trigger()
                    self.assertEqual(message.call_args.args[1],'About Game-inator')
                    self.assertTrue(message.call_args.args[2].startswith('Game-inator '))

                panel.add_item(); panel.editor.title.setText('Unfinished game')
                with patch('mediainator.collection_ui.QMessageBox.question', return_value=QMessageBox.StandardButton.Cancel):
                    self.assertFalse(window.close())
                self.assertTrue(window.isVisible()); self.assertTrue(panel.editor.dirty())
                self.assertEqual(events[-1]['event'], 'close_cancelled')
                # A hosted module cannot open another module in its UI process.
                window.open_movies(); self.assertIsNone(window.movieinator)
            finally:
                panel.editor.discard(); panel.shutdown()
                window.deleteLater(); APP.processEvents()

    def test_activity_recovery_is_module_scoped_and_lock_is_nonblocking(self):
        with tempfile.TemporaryDirectory() as folder:
            store = ActivityStore(Path(folder), 'profile', 'device')
            store.record('Import', 'game', module='gameinator', outcome='running')
            store.record('Import', 'music', module='musicinator', outcome='running')
            store.recover_interrupted(module='gameinator')
            rows = {r['module']: r for r in store.records()}
            self.assertEqual(rows['gameinator']['attempts'][-1]['outcome'], 'interrupted')
            self.assertEqual(rows['musicinator']['attempts'][-1]['outcome'], 'running')
            store.scope = 'gameinator'
            self.assertEqual(len(store.records()), 1)
            with (store.folder/'.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with self.assertRaises(OSError): store.records()

    def test_nonbook_module_cannot_own_book_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            store = ProcessSettingsStore(Path(folder)/'settings.json', 'musicinator')
            projected = store.project({'reader': {'pid': 42}})
            self.assertNotIn('reader', projected)
