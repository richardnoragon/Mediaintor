"""End-to-end assistance requirements: no implicit writes, isolation and all modules."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from urllib.parse import parse_qs, urlparse
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QAction
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QVBoxLayout, QLineEdit, QMessageBox, QPushButton
from mediainator.settings import defaults, SettingsStore
from mediainator.window import Hub
from mediainator.assistance_core import Preferences, NAMES, bindings, tasks
from mediainator.assistance_content import articles, search
from mediainator.assistance_ui import PaletteDialog, ReportDialog, TaskChooser, Troubleshooter

APP = QApplication.instance() or QApplication([])


class AssistanceContentTests(unittest.TestCase):
    def test_all_modules_have_guides_tasks_and_natural_task_search(self):
        catalog = articles()
        for module in NAMES:
            self.assertTrue(any(a.id == 'guide:' + module for a in catalog))
            self.assertTrue(tasks(module))
        for term in ('add book', 'how do I create coins', 'libraries', 'missing files', 'greyed out', 'backup', 'Docker'):
            self.assertTrue(search(term), term)
        with patch('mediainator.compatibility.service.check', side_effect=AssertionError('Help must stay offline and not inspect catalogs')):
            self.assertTrue(search('import'))

    def test_profile_and_module_state_are_independent_and_tips_rate_limited(self):
        with tempfile.TemporaryDirectory() as root:
            profile = str(uuid4()); a = Preferences(root, profile, 'hub'); b = Preferences(root, profile, 'coininator')
            self.assertFalse(a.tip_due(1000000))
            a.update(onboarding_dismissed=True, last_tip=1000000)
            self.assertFalse(a.tip_due(1000001)); self.assertTrue(a.tip_due(1000000 + 7 * 86400))
            a.update(tips_enabled=False); self.assertFalse(a.tip_due(9000000))
            self.assertEqual(b.read(), {})
            self.assertEqual(Preferences(root, str(uuid4()), 'hub').read(), {})
            b.update(onboarding_dismissed=True); self.assertFalse(a.read()['tips_enabled'])

    def test_practice_creates_separate_catalogs_and_synthetic_files(self):
        from mediainator.assistance_practice import prepare
        from mediainator.hub_store import HubStore
        from mediainator.collection_store import CollectionStore
        with tempfile.TemporaryDirectory() as folder:
            sentinel = Path(folder) / 'real-catalog.txt'; sentinel.write_text('Real data unchanged')
            with patch.dict(os.environ, {'MEDIAINATOR_SAMPLE_LAB': '/do/not/use'}):
                root, args, env = prepare(Path(folder) / 'Practice', 'currencyinator')
            self.assertNotIn('MEDIAINATOR_SAMPLE_LAB', env)
            self.assertEqual(env['XDG_CONFIG_HOME'], str(root / 'config'))
            state = HubStore(root / 'config/Media-inator/Media-inator/Hub.db').load()
            self.assertIn('PRACTICE', state['profile_name']); self.assertTrue(state['currencyinator_open'])
            self.assertEqual(state['import_mode'], 'copy')
            records = CollectionStore(root / 'collections/currencyinator/profiles' / state['profile_id'], 'currencyinator', state['profile_id']).load()
            self.assertEqual(len(records), 2); self.assertTrue(all('Synthetic' in i.title for i in records))
            self.assertTrue((root / 'sample-files/Synthetic document.pdf').is_file())
            self.assertEqual(sentinel.read_text(), 'Real data unchanged')
            other, _, _ = prepare(Path(folder) / 'Practice', 'hub'); self.assertNotEqual(root, other)


class AssistanceUITests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'MEDIAINATOR_DISABLE_ONBOARDING': '1'}); self.env.start(); self.addCleanup(self.env.stop)
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup); self.root = Path(temp.name)
        state = defaults(); state['bookinator_open'] = False
        self.hub = Hub(SettingsStore(self.root / 'settings.json'), state, collection_library=self.root / 'collections')
        self.hub.workspaces.timer.stop(); self.hub.workspaces.starting = False
        self.service = self.hub.assistance; self.service.timer.stop(); self.addCleanup(self.cleanup)

    def cleanup(self):
        self.service.shutdown()
        for panel in self.hub.collections.values():
            if panel.editor: panel.editor.discard()
            panel.shutdown()
        self.hub.deleteLater(); APP.processEvents()

    def open_coin(self):
        panel = self.hub.open_collection('coininator'); self.hub.show(); APP.processEvents(); return panel

    def test_identical_help_menu_and_bindings_in_every_module(self):
        from mediainator.modules import launch_module
        expected = list(self.service.actions)
        for module in NAMES:
            if module != 'hub': launch_module(module, self.hub)
            else: self.hub.tabs.setCurrentIndex(0)
            self.assertEqual(self.service.module, module)
            self.assertEqual(list(self.service.actions), expected)
            live = bindings(self.hub, module)
            self.assertIn('help', live); self.assertIn('settings', live)
            if module == 'documentinator': self.assertIn('process', live)
            elif module == 'organizeinator': self.assertIn('organize', live)
            elif module != 'hub': self.assertIn('search', live)
            self.assertTrue(tasks(module))
        for module in ('movieinator', 'musicinator', 'paperinator'):
            panel = getattr(self.hub, module, None)
            if panel: panel.shutdown()

    def test_onboarding_hub_then_module_once_with_skip_replay_and_profile_storage(self):
        self.open_coin()
        with patch.dict(os.environ, {'MEDIAINATOR_DISABLE_ONBOARDING': '0'}):
            self.service.refresh(); self.assertEqual(self.service.welcome.module, 'hub')
            self.service.welcome.reject(); self.service.refresh()
            self.assertEqual(self.service.welcome.module, 'coininator')
            self.service.welcome.reject(); self.service.refresh(); self.assertIsNone(self.service.welcome)
            self.assertFalse(self.service.preferences().read()['onboarding_completed'])
            self.assertFalse(self.service.tip_box.isVisible())
        self.service.onboarding(); welcome = self.service.welcome
        for _ in range(5): welcome.change(1)
        self.assertTrue(self.service.preferences().read()['onboarding_completed'])
        self.service.onboarding(); self.service.welcome.reject()
        self.assertTrue(self.service.preferences().read()['onboarding_completed'])

    def test_search_history_returning_to_guides_and_context_f1(self):
        self.open_coin(); center = self.service.open_help('guide:coininator')
        center.global_search.setText('how do I create coins'); self.assertGreater(center.results.count(), 0)
        center.open_id('learning'); center.move_history(-1); self.assertIn('Coin-inator', center.browser.toPlainText())
        center.follow_link(QUrl('../currencyinator/USER_GUIDE.md'))
        center.follow_link(QUrl('../coininator/USER_GUIDE.md'))
        self.assertIn('Coin-inator', center.browser.toPlainText())
        dialog = QDialog(self.hub); dialog.setWindowTitle('File importer'); layout = QVBoxLayout(dialog); edit = QLineEdit(); layout.addWidget(edit)
        dialog.show(); APP.processEvents()
        self.assertTrue(any('Help for this screen' in b.text() for b in dialog.findChildren(QPushButton)))
        QTest.keyClick(edit, Qt.Key.Key_F1); self.assertIn('Help for this screen', center.browser.toPlainText())
        dialog.close()

    def test_interactive_tour_observes_typing_and_requires_result_verification(self):
        panel = self.open_coin(); original = panel.store.load()
        self.service.start_tour(('search', 'verify'), True, 'Find an item', 'Verify the expected visible result.')
        tour = self.service.tour; self.assertFalse(tour.next.isEnabled())
        tour.change(1); self.assertEqual(tour.index, 0)
        QTest.keyClicks(panel.search, 'Synthetic'); self.assertTrue(tour.next.isEnabled())
        tour.change(1); self.assertFalse(tour.next.isEnabled()); tour.confirm.setChecked(True); self.assertTrue(tour.next.isEnabled())
        tour.reject(); self.assertEqual(panel.store.load(), original)
        self.assertIsNone(self.service.tour)

    def test_palette_displays_disabled_actions_and_preserves_guards(self):
        self.open_coin(); action = QAction('Dangerous unavailable command', self.hub); action.setEnabled(False)
        called = []; action.triggered.connect(lambda: called.append(True))
        with patch.object(self.service, 'commands', return_value=[('Test command', action)]):
            dialog = PaletteDialog(self.service); dialog.query.setText('Test command')
            item = dialog.results.item(0); self.assertFalse(item.flags() & Qt.ItemFlag.ItemIsEnabled)
            dialog.run(item); self.assertFalse(called)
            action.setEnabled(True); dialog.refresh(); dialog.run(dialog.results.item(0)); self.assertTrue(called)
            dialog.close()

    def test_problem_report_is_reviewed_before_any_external_draft(self):
        self.open_coin(); dialog = ReportDialog(self.service)
        text = dialog.text.toPlainText(); self.assertNotIn(str(self.root), text); self.assertNotIn(self.hub.state['profile_id'], text)
        dialog.text.setPlainText('Reviewed report & details')
        with patch('mediainator.assistance_ui.QDesktopServices.openUrl', return_value=True) as browser:
            dialog.copy(); browser.assert_not_called()
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Cancel): dialog.github()
            browser.assert_not_called()
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes): dialog.github()
            url = browser.call_args.args[0].toString(); self.assertEqual(parse_qs(urlparse(url).query)['body'], ['Reviewed report & details'])
        dialog.close()

    def test_empty_filters_catalog_errors_and_troubleshooting_do_not_write(self):
        panel = self.open_coin(); self.service.refresh_empty('coininator')
        box = self.service.empty_panels['coininator']; self.assertIn('No records', box[2].text())
        panel.store.save(panel.spec.sample); panel.reload(); panel.search.setText('not-present')
        self.service.refresh_empty('coininator'); self.assertEqual(box[3].text(), 'Clear filters')
        self.service.empty_action('coininator'); self.assertTrue(panel.visible)
        panel.load_error = 'Unavailable'; self.service.refresh_empty('coininator'); self.assertIn('not an empty', box[2].text())
        with patch.object(self.hub, 'show_appearance') as settings: self.service.empty_action('coininator'); settings.assert_called_once()
        before = panel.store.load(); dialog = Troubleshooter(self.service); dialog.answer(True)
        self.assertTrue(dialog.related.isEnabled()); self.assertEqual(panel.store.load(), before); dialog.close()

    def test_guided_tasks_require_explicit_data_mode(self):
        self.open_coin(); dialog = TaskChooser(self.service)
        self.assertFalse(dialog.start.isEnabled())
        with patch.object(self.service, 'practice') as practice:
            dialog.begin(); practice.assert_not_called()
            dialog.mode.setCurrentIndex(1); dialog.begin(); practice.assert_called_once_with(task='Add an item')

    def test_tooltips_and_corrupt_preferences_do_not_break_help(self):
        panel = self.open_coin(); self.service.refresh()
        self.assertIn('narrows', panel.search.toolTip())
        pref = self.service.preferences(); pref.path.parent.mkdir(parents=True, exist_ok=True)
        pref.path.write_text('{"last_tip": "invalid"}')
        with self.assertRaises(ValueError): pref.read()
        with patch.dict(os.environ, {'MEDIAINATOR_DISABLE_ONBOARDING': '0'}): self.service.refresh()
        self.assertTrue(self.service.open_help('learning').browser.toPlainText())

    def test_packaged_help_assets_and_all_guides_are_installed(self):
        import tarfile
        from tools.build_package import build
        from mediainator.guide_paths import GUIDES
        bundle, _ = build(self.root / 'bundle')
        with tarfile.open(bundle) as archive:
            names = set(archive.getnames())
            for name in ('getting-started.md', 'concepts.md', 'tasks.md', 'troubleshooting.md', 'reference.md', 'release-notes.md'):
                self.assertIn('mediainator/help_assets/' + name, names)
            self.assertIn('mediainator/assistance_practice.py', names)
            for guide in GUIDES.values(): self.assertIn(guide, names)
