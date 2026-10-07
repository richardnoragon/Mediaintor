import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QMessageBox
from mediainator.process_hub import ProcessHub
from mediainator.process_settings import ProcessSettingsStore
from tests.test_module_processes import APP, wait_for


class ProcessHubTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.store = ProcessSettingsStore(self.root/'Hub.db')
        state = self.store.load(); state['bookinator_open'] = False; self.store.save(state)
        self.hub = ProcessHub(self.store, state, collection_library=self.root/'collections')
        self.hub.show(); APP.processEvents()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for mid in self.hub.processes.active(): self.hub.processes.force_stop(mid)
        wait_for(lambda: not self.hub.processes.active())
        self.hub.workspaces.transaction = None
        self.hub.workspaces.disabled = False
        self.hub.close(); self.hub.deleteLater(); APP.processEvents(); self.temp.cleanup()

    def launch(self, mid):
        self.hub.module_tiles[mid].click()
        wait_for(lambda: self.hub.processes.status(mid) == 'Running')
        return self.hub.processes.sessions[mid]

    def test_status_and_named_workspace_restore(self):
        session = self.launch('gameinator')
        self.assertEqual(self.hub.module_launchers.status_labels['gameinator'].text(), 'Running')
        before = self.hub.capture_workspace()
        workspaces = self.hub.workspaces
        data = workspaces.store.load()
        key = workspaces.store.save_named(data['revision'], 'Games', before)
        self.hub.processes.close('gameinator')
        wait_for(lambda: session.status == 'Installed')
        workspaces.restore_key(key)
        wait_for(lambda: workspaces.transaction is None and self.hub.processes.status('gameinator') == 'Running')
        self.assertEqual(self.hub.capture_workspace()['modules'], ['hub', 'gameinator'])

    def test_shared_preferences_propagate_without_duplicate_windows(self):
        game = self.launch('gameinator')
        self.hub.show_appearance(); settings = self.hub.appearance_dialog
        self.assertTrue(settings.change('gameinator_view', 'List'))
        self.assertTrue(settings.change('import_mode', 'copy'))
        # The module persists a later geometry save; its stale state cannot undo
        # preferences saved from the Hub while it was open.
        pid = game.pid
        self.hub.module_tiles['gameinator'].click()
        wait_for(lambda: game.seen > game.started + 1)
        self.hub.processes.close('gameinator'); wait_for(lambda: game.status == 'Installed')
        data = self.store.disk.load()
        self.assertEqual(data['gameinator_view'], 'List'); self.assertEqual(data['import_mode'], 'copy')
        self.assertEqual(game.pid, pid)

    def test_force_stop_cancel_does_not_kill_module(self):
        game = self.launch('gameinator')
        with patch('mediainator.process_hub.QMessageBox.warning', return_value=QMessageBox.StandardButton.Cancel):
            self.hub.force_stop('gameinator')
        self.assertEqual(game.status, 'Running')
        self.assertIn('gameinator', self.hub.processes.active())

    def test_suite_shutdown_waits_asynchronously_and_retains_session(self):
        self.launch('gameinator'); self.launch('musicinator')
        self.assertFalse(self.hub.close())
        self.assertTrue(self.hub.shutdown_pending)
        wait_for(lambda: self.hub.closing)
        self.assertFalse(self.hub.processes.active())
        data = self.store.disk.load()
        self.assertTrue(data['gameinator_open']); self.assertTrue(data['musicinator_open'])
        saved = self.hub.workspaces.store.load()['last_session']['snapshot']
        self.assertIn('gameinator', saved['modules']); self.assertIn('musicinator', saved['modules'])
