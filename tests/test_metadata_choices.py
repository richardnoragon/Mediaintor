import unittest
from mediainator.metadata_choices import combine


class MetadataChoiceTests(unittest.TestCase):
    def setUp(self):
        self.existing = dict(title='Existing', authors=['Alice'], tags=['old'], series='Series A', series_index=2, comments='', cover=None)

    def test_keep_and_overwrite_are_explicit(self):
        incoming = dict(title='Incoming', tags=[])
        self.assertEqual(combine(self.existing, incoming, 'keep')[0], self.existing)
        updated, conflicts = combine(self.existing, incoming, 'overwrite')
        self.assertEqual(updated['title'], 'Incoming'); self.assertEqual(updated['tags'], [])
        self.assertFalse(conflicts); self.assertEqual(self.existing['title'], 'Existing')

    def test_merge_fills_blanks_combines_lists_and_requires_conflict_choice(self):
        incoming = dict(title='Incoming', authors=['alice','Bob'], tags=['new'], comments='Summary')
        merged, conflicts = combine(self.existing, incoming, 'merge')
        self.assertEqual(conflicts, ['title']); self.assertEqual(merged['authors'], ['Alice','Bob'])
        self.assertEqual(merged['tags'], ['old','new']); self.assertEqual(merged['comments'], 'Summary')
        chosen, conflicts = combine(self.existing, incoming, 'merge', {'title':'incoming'})
        self.assertFalse(conflicts); self.assertEqual(chosen['title'], 'Incoming')

    def test_series_name_and_number_move_together(self):
        incoming = dict(series='Series B', series_index=9)
        kept, conflicts = combine(self.existing, incoming, 'merge', {'series':'existing'})
        self.assertEqual((kept['series'], kept['series_index']), ('Series A',2))
        taken, conflicts = combine(self.existing, incoming, 'merge', {'series':'incoming'})
        self.assertEqual((taken['series'],taken['series_index']),('Series B',9))
        self.assertFalse(conflicts)

    def test_unknown_fields_rejected(self):
        with self.assertRaises(ValueError): combine(self.existing, {'uuid':'replacement'}, 'overwrite')

    def test_dialog_requires_conflict_review_and_exposes_all_three_modes(self):
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QApplication, QComboBox, QDialogButtonBox
        from mediainator.metadata_choices import review
        app = QApplication.instance() or QApplication([])
        for mode in ('keep', 'overwrite', 'merge'):
            failures = []
            def choose(mode=mode):
                dialog = app.activeModalWidget()
                try:
                    policy = dialog.findChild(QComboBox, 'metadata_policy')
                    self.assertEqual(policy.count(), 3)
                    buttons = dialog.findChild(QDialogButtonBox)
                    self.assertFalse(buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled())
                    policy.setCurrentIndex(policy.findData(mode))
                    if mode == 'merge':
                        choice = dialog.findChild(QComboBox, 'metadata_choice_title')
                        choice.setCurrentIndex(choice.findData('incoming'))
                    self.assertTrue(buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled())
                    buttons.button(QDialogButtonBox.StandardButton.Ok).click()
                except BaseException as exc:
                    failures.append(exc); dialog.reject()
            QTimer.singleShot(0, choose)
            result = review(None, self.existing, {'title':'Incoming'})
            self.assertFalse(failures, failures)
            self.assertEqual(result['title'], 'Existing' if mode == 'keep' else 'Incoming')
