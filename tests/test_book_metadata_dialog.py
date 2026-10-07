import time
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QComboBox, QDialogButtonBox
from mediainator.catalog import Book
from mediainator.editor import MetadataEditor
from mediainator.book_metadata_dialog import DownloadDialog, _workers

APP = QApplication.instance() or QApplication([])
RECORD = dict(title='Local', authors=['Writer'], tags=[], series='', series_index=None, comments='', cover=None, uuid='test')


class DialogTests(unittest.TestCase):
    def wait_until(self, predicate):
        deadline = time.monotonic() + 3
        while not predicate() and time.monotonic() < deadline:
            APP.processEvents(); time.sleep(.005)
        self.assertTrue(predicate())

    def editor(self):
        editor = MetadataEditor(Path('/unused'), Book('library:1', 'Local', 'Writer', (), (), uuid='test'), Path('/unused'))
        editor.fill(RECORD); self.addCleanup(editor.deleteLater)
        return editor

    def test_search_load_review_handoff_never_writes(self):
        editor = self.editor()
        dialog = DownloadDialog(editor.draft(), editor)
        self.addCleanup(dialog.deleteLater)
        candidate = dict(title='Downloaded', authors=['Writer'], source='Google Books')
        with patch('mediainator.book_metadata_download.search', return_value=[candidate]), patch('mediainator.book_metadata_download.details', return_value=candidate), patch.object(editor, 'request') as save:
            dialog.search(); self.wait_until(lambda: dialog.worker is None)
            self.assertEqual(dialog.results.count(), 1)
            dialog.results.setCurrentRow(0); dialog.load_edition(); self.wait_until(lambda: dialog.worker is None)
            self.assertTrue(dialog.use_button.isEnabled())
            def approve():
                review = APP.activeModalWidget()
                policy = review.findChild(QComboBox, 'metadata_policy')
                policy.setCurrentIndex(policy.findData('overwrite'))
                review.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            QTimer.singleShot(0, approve); dialog.use()
            self.assertEqual(dialog.selected['title'], 'Downloaded')
            self.assertEqual(editor.draft()['title'], 'Local')
            editor.apply_pending(dialog.selected)
            self.assertTrue(editor.dirty()); save.assert_not_called()

    def test_cancel_ignores_late_result_and_keeps_editor(self):
        editor = self.editor(); dialog = DownloadDialog(editor.draft(), editor)
        self.addCleanup(dialog.deleteLater)
        def slow(*args):
            time.sleep(.08)
            return [dict(title='Late', source='Google Books')]
        with patch('mediainator.book_metadata_download.search', side_effect=slow):
            dialog.search(); dialog.reject()
            self.wait_until(lambda: not _workers)
        self.assertEqual(dialog.records, [])
        self.assertIsNone(dialog.selected); self.assertFalse(editor.dirty())

    def test_failure_is_visible_and_retry_enabled(self):
        editor = self.editor(); dialog = DownloadDialog(editor.draft(), editor)
        self.addCleanup(dialog.deleteLater)
        with patch('mediainator.book_metadata_download.search', side_effect=OSError('offline')):
            dialog.search(); self.wait_until(lambda: dialog.worker is None)
        self.assertIn('offline', dialog.status.text())
        self.assertTrue(dialog.search_button.isEnabled()); self.assertFalse(dialog.use_button.isEnabled())


if __name__ == '__main__': unittest.main()
