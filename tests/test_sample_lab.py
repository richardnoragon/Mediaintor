"""Disposable-lab reset boundaries, baseline integrity and Hub confirmation."""
import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from mediainator.sample_lab import register,restore,available,files,usage_lock

APP=QApplication.instance() or QApplication([])

class SampleLabTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'lab';self.root.mkdir()
        (self.root/'lab.json').write_text('{}')
        (self.root/'sample.txt').write_text('baseline')
        (self.root/'profile').mkdir();(self.root/'profile/settings.txt').write_text('original settings')

    def test_restore_clears_test_outputs_and_settings_keeps_previous_run(self):
        baseline=register(self.root)
        (self.root/'sample.txt').write_text('changed');(self.root/'new-report.html').write_text('report')
        (self.root/'profile/settings.txt').write_text('changed setting')
        outside=Path(self.temp.name)/'personal.txt';outside.write_text('untouched')
        (self.root/'outside-link').symlink_to(outside)
        backup=restore(self.root)
        self.assertEqual((self.root/'sample.txt').read_text(),'baseline')
        self.assertEqual((self.root/'profile/settings.txt').read_text(),'original settings')
        self.assertFalse((self.root/'new-report.html').exists())
        self.assertEqual((backup/'new-report.html').read_text(),'report')
        self.assertEqual(outside.read_text(),'untouched')
        self.assertTrue(baseline.is_dir())
        second=restore(self.root);self.assertTrue(second.exists());self.assertNotEqual(second,backup)

    def test_corrupt_baseline_does_not_reset(self):
        baseline=register(self.root);before=files(self.root)
        (baseline/'sample.txt').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'verification'):restore(self.root)
        self.assertEqual(files(self.root),before)

    def test_copy_failure_preserves_current_run(self):
        register(self.root);before=files(self.root)
        with patch('mediainator.sample_lab.shutil.copytree',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):restore(self.root)
        self.assertEqual(files(self.root),before)

    def test_unregistered_paths_and_baseline_links_rejected(self):
        with self.assertRaises(OSError):restore(self.root)
        (self.root/'link').symlink_to(self.root/'sample.txt')
        with self.assertRaisesRegex(ValueError,'symbolic'):register(self.root)
        (self.root/'link').unlink();register(self.root)
        with patch.dict(os.environ,{'MEDIAINATOR_SAMPLE_LAB':str(self.root)}):
            self.assertIsNone(available(Path(self.temp.name)/'personal/Hub.db'))
            self.assertEqual(available(self.root/'profile/config/Media-inator/Media-inator/Hub.db'),self.root)

    def test_reset_exclusive_lock_rejects_new_module(self):
        import fcntl
        lock=usage_lock(self.root)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            code='from mediainator.sample_lab import usage_lock; import sys; usage_lock(sys.argv[1])'
            result=subprocess.run([sys.executable,'-c',code,str(self.root)],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'being reset',result.stderr)
        finally:lock.close()

    def test_hub_reset_confirmation_and_cancelled_module_close(self):
        from mediainator.process_settings import ProcessSettingsStore
        from mediainator.process_hub import ProcessHub
        path=self.root/'profile/config/Media-inator/Media-inator/Hub.db'
        store=ProcessSettingsStore(path);state=store.load();state['bookinator_open']=False;store.save(state)
        register(self.root)
        with patch.dict(os.environ,{'MEDIAINATOR_SAMPLE_LAB':str(self.root)}):hub=ProcessHub(store,state)
        self.assertTrue(hasattr(hub,'reset_lab_button'))
        with patch('mediainator.process_hub.QMessageBox.warning',return_value=QMessageBox.StandardButton.Cancel),patch.object(hub,'close') as close:
            hub.reset_lab_button.click();close.assert_not_called();self.assertIsNone(hub.sample_reset_requested)
        with patch('mediainator.process_hub.QMessageBox.warning',return_value=QMessageBox.StandardButton.Yes),patch.object(hub,'close',return_value=True):
            hub.reset_lab_button.click();self.assertEqual(hub.sample_reset_requested,self.root)
        hub.module_message('bookinator',{'event':'close_cancelled'})
        self.assertIsNone(hub.sample_reset_requested);self.assertTrue(hub.reset_lab_button.isEnabled())
        hub.sync_timer.stop();hub.workspaces.timer.stop();hub.processes.timer.stop();hub.deleteLater();APP.processEvents()
