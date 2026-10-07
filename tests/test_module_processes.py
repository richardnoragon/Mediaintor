"""Real-process lifecycle and fault-isolation integration tests."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from mediainator.modules import MODULES
from mediainator.module_processes import ModuleProcesses
from mediainator.process_settings import ProcessSettingsStore
from mediainator.settings import SettingsStore

APP = QApplication.instance() or QApplication([])


def wait_for(predicate, timeout=12):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        APP.processEvents()
        if predicate(): return
        time.sleep(.01)
    raise AssertionError('Timed out waiting for module state')


class ProcessSettingsTests(unittest.TestCase):
    def test_delta_merge_and_module_geometry_do_not_overwrite_other_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'settings.json'
            hub = ProcessSettingsStore(path); state = hub.load(); hub.save(state)
            original_id = state['profile_id']
            book = ProcessSettingsStore(path, 'bookinator'); bs = book.load()
            music = ProcessSettingsStore(path, 'musicinator'); ms = music.load()
            bs['view'] = 'List'; bs['geometry'] = 'aabb'; bs['selected_book'] = 'book-1'; book.save(bs)
            music.refresh(ms); ms['selected_book'] = None
            ms['music_player'] = 'vlc'; ms['geometry'] = 'ccdd'; music.save(ms)
            state['import_mode'] = 'copy'; hub.save(state)
            result = SettingsStore(path).load()
            self.assertEqual(result['profile_id'], original_id)
            self.assertEqual(result['selected_book'], 'book-1')
            self.assertEqual(result['view'], 'List'); self.assertEqual(result['music_player'], 'vlc')
            self.assertEqual(result['import_mode'], 'copy'); self.assertEqual(result['geometry'], '')
            self.assertEqual(result['module_geometry'], {'bookinator': 'aabb', 'musicinator': 'ccdd'})
            changed = book.refresh(bs)
            self.assertEqual(changed['import_mode'], 'copy')
            self.assertEqual(bs['geometry'], 'aabb')
            self.assertFalse(bs.get('musicinator_open'))


class ModuleProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        store = ProcessSettingsStore(self.root/'Hub.db')
        state = store.load(); state['bookinator_open'] = False; store.save(state)
        options = dict(live=False, app_data=str(self.root/'data'), collection_library=str(self.root/'collections'))
        self.manager = ModuleProcesses(store.path, options, heartbeat_timeout=2, startup_timeout=10)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for mid in self.manager.active(): self.manager.force_stop(mid)
        wait_for(lambda: not self.manager.active())
        self.manager.timer.stop()
        self.manager.deleteLater(); APP.processEvents()
        self.temp.cleanup()

    def launch(self, mid):
        self.manager.launch(mid)
        try:
            wait_for(lambda: self.manager.status(mid) == 'Running')
        except AssertionError:
            log = self.root/'module-runtime'/mid/'module.log'
            self.fail(log.read_text() if log.exists() else self.manager.status(mid))
        return self.manager.sessions[mid]

    def test_every_module_single_instance_focus_and_normal_close(self):
        for module in MODULES:
            with self.subTest(module=module.id):
                session = self.launch(module.id)
                self.assertNotEqual(session.pid, os.getpid())
                focused = []
                callback = lambda mid, value: focused.append(mid) if value.get('event') == 'focused' else None
                self.manager.message.connect(callback)
                for _ in range(3): self.manager.launch(module.id)
                wait_for(lambda: module.id in focused)
                self.assertIs(self.manager.sessions[module.id], session)
                self.manager.message.disconnect(callback)
                self.manager.close(module.id)
                wait_for(lambda: self.manager.status(module.id) == 'Installed')

    @unittest.skipUnless(hasattr(signal, 'SIGSTOP'), 'Requires Linux process suspension')
    def test_frozen_module_does_not_block_hub_or_other_module_and_recovers(self):
        game = self.launch('gameinator'); music = self.launch('musicinator')
        ticks = []
        timer = QTimer(); timer.setInterval(30); timer.timeout.connect(lambda: ticks.append(1)); timer.start()
        os.kill(game.pid, signal.SIGSTOP)
        try:
            wait_for(lambda: game.status == 'Unresponsive')
            self.assertGreater(len(ticks), 15)
            self.assertEqual(music.status, 'Running')
            seen = music.seen
            self.manager.launch('gameinator')
            self.assertIs(self.manager.sessions['gameinator'], game)
            wait_for(lambda: music.seen > seen)
            self.manager.close('musicinator')
            wait_for(lambda: music.status == 'Installed')
        finally:
            os.kill(game.pid, signal.SIGCONT); timer.stop()
        wait_for(lambda: game.status == 'Running')

    def test_crash_error_and_force_restart(self):
        game = self.launch('gameinator'); pid = game.pid
        os.kill(pid, signal.SIGKILL)
        wait_for(lambda: game.status == 'Error')
        game = self.launch('gameinator'); self.assertNotEqual(game.pid, pid)
        pid = game.pid
        self.manager.force_stop('gameinator', restart=True)
        wait_for(lambda: self.manager.sessions['gameinator'] is not game and self.manager.status('gameinator') == 'Running')
        self.assertNotEqual(self.manager.sessions['gameinator'].pid, pid)

    def test_module_lock_rejects_an_independent_second_host(self):
        game = self.launch('gameinator')
        config = self.root/'module-runtime/gameinator/launch.json'
        duplicate = subprocess.run([sys.executable, '-m', 'mediainator.module_host', str(config)], capture_output=True, timeout=5)
        self.assertEqual(duplicate.returncode, 2)
        self.assertIn(b'already running', duplicate.stderr)
        self.assertEqual(game.status, 'Running')

    def test_concurrent_coordinators_converge_on_one_host(self):
        other = ModuleProcesses(self.manager.settings_path, self.manager.options)
        try:
            self.manager.launch('gameinator'); other.launch('gameinator')
            wait_for(lambda: self.manager.status('gameinator') == other.status('gameinator') == 'Running')
            first = self.manager.sessions['gameinator']; second = other.sessions['gameinator']
            self.assertEqual(first.pid, second.pid)
            wait_for(lambda: first.process is None or second.process is None)
            self.assertEqual(first.status, 'Running'); self.assertEqual(second.status, 'Running')
            other.close('gameinator')
            wait_for(lambda: first.status == second.status == 'Installed')
        finally:
            other.timer.stop(); other.deleteLater(); APP.processEvents()

    def test_second_coordinator_adopts_existing_window(self):
        game = self.launch('gameinator')
        other = ModuleProcesses(self.manager.settings_path, self.manager.options)
        try:
            other.launch('gameinator')
            wait_for(lambda: other.status('gameinator') == 'Running')
            self.assertEqual(other.sessions['gameinator'].pid, game.pid)
            self.assertIsNone(other.sessions['gameinator'].process)
            other.close('gameinator')
            wait_for(lambda: other.status('gameinator') == 'Installed')
            wait_for(lambda: self.manager.status('gameinator') == 'Installed')
        finally:
            other.timer.stop(); other.deleteLater(); APP.processEvents()
