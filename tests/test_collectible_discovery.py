"""Owned collectible discovery, dynamic facets and filtered navigation."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QMessageBox
from mediainator.collectible_discovery import Record, matching, country_key, date_range, load_catalogs, receive_navigation
from mediainator.collection_store import Item
from mediainator.collection_specs import SPECS
from mediainator.settings import defaults, SettingsStore
from mediainator.window import Hub
from mediainator.collectible_discovery_ui import DiscoveryDialog

APP = QApplication.instance() or QApplication([])


def record(module, key, **fields):
    return Record(module, Item(key, dict(title=key, status='Owned', **fields), 1))


class MatchingTests(unittest.TestCase):
    def test_country_dates_status_and_overlap(self):
        records = [record('coininator', 'penny', country='U.S.A.', year='1945', years='1909-1958'),
                   record('currencyinator', 'note', country='United States of America', years='1940–1945'),
                   record('stampinator', 'stamp', country='Germany', year='1946'),
                   record('stampinator', 'unknown', country='USA')]
        self.assertEqual([r.item.id for r in matching(records, country='US', start=1945, end=1945)], ['penny', 'note'])
        self.assertEqual([r.item.id for r in matching(records, country='USA')], ['penny', 'note', 'unknown'])
        self.assertEqual([r.item.id for r in matching(records, ('stampinator',), start=1940, end=1950)], ['stamp'])
        self.assertEqual(matching(records, start=1944, end=1944), (records[1],))
        self.assertEqual(country_key('USSR'), 'ussr')
        self.assertNotEqual(country_key('USSR'), country_key('Russia'))
        self.assertIsNone(date_range({'year': 'AH 1364'}))
        wanted = Item('wanted', {'title': 'Wanted', 'status': 'Wanted'}, 1)
        trashed = Item('trash', {'title': 'Trash', 'status': 'Owned'}, 1, True)
        self.assertEqual(matching([Record('coininator', wanted), Record('coininator', trashed)]), ())


class DiscoveryUITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); state = defaults(); state['bookinator_open'] = False
        self.hub = Hub(SettingsStore(self.root / 'settings.json'), state, collection_library=self.root / 'collections')
        self.hub.workspaces.timer.stop(); self.hub.workspaces.starting = False
        self.addCleanup(self.cleanup)
        self.ids = {}
        for module, country, year in [('coininator', 'US', '1945'), ('currencyinator', 'USA', '1945'), ('stampinator', 'Germany', '1946')]:
            panel = self.hub.open_collection(module)
            self.ids[module] = panel.store.save(dict(SPECS[module].sample, title=module, country=country, year=year, status='Owned'))
            panel.store.save(dict(SPECS[module].sample, title='Wishlist', country='France', year='2000', status=next(s for s in SPECS[module].statuses if s != 'Owned')))
            panel.reload()
        self.dialog = DiscoveryDialog(self.hub)
        deadline = time.monotonic() + 10
        while self.dialog.worker and time.monotonic() < deadline:
            APP.processEvents(); time.sleep(.01)
        self.assertIsNone(self.dialog.worker)

    def cleanup(self):
        if hasattr(self, 'dialog'): self.dialog.close()
        for panel in self.hub.collections.values(): panel.shutdown()
        self.hub.deleteLater(); APP.processEvents()

    def test_filters_facets_and_multi_item_navigation(self):
        d = self.dialog
        self.assertEqual(d.tree.topLevelItemCount(), 3)
        self.assertEqual(d.country.currentData(), '')
        self.assertTrue(all(not b.isChecked() for b in d.categories.values()))
        self.assertEqual(d.country.findData('france'), -1)
        d.country.setCurrentIndex(d.country.findData('united states'))
        self.assertEqual(d.tree.topLevelItemCount(), 2)
        self.assertFalse(d.categories['stampinator'].isEnabled())
        d.select_all()
        self.assertTrue(d.view_button.isEnabled())
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.No), patch('mediainator.collectible_discovery_ui.navigate') as nav:
            d.view_selected(); nav.assert_not_called()
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
            d.view_selected()
        for module in ('coininator', 'currencyinator'):
            panel = self.hub.collections[module]
            self.assertEqual([i.id for i in panel.visible], [self.ids[module]])
            self.assertTrue(panel.discovery_note.text().startswith('Showing 1'))
            panel.clear_filters()
            self.assertEqual(len(panel.visible), 2)
        d.reset(); d.mode.setCurrentIndex(2); d.start.setText('1945'); d.end.setText('1946')
        self.assertEqual(d.tree.topLevelItemCount(), 3)
        d.end.setText('1944'); self.assertEqual(d.tree.topLevelItemCount(), 0)
        self.assertFalse(d.view_button.isEnabled())
        d.reset(); d.categories['stampinator'].setChecked(True)
        self.assertFalse(d.country.model().item(d.country.findData('united states')).isEnabled())
        self.assertFalse(d.year.model().item(d.year.findData(1945)).isEnabled())

    def test_closed_catalog_profile_and_stale_selection(self):
        self.hub.remove_collection('stampinator')
        records, errors = load_catalogs(self.hub)
        self.assertEqual(len(records), 3); self.assertFalse(errors)
        receive_navigation(self.hub, 'stampinator', [self.ids['stampinator']], self.hub.state['profile_id'])
        self.assertIn('stampinator', self.hub.collections)
        with self.assertRaises(ValueError):
            receive_navigation(self.hub, 'coininator', [self.ids['coininator']], 'wrong-profile')
        with self.assertRaises(ValueError):
            receive_navigation(self.hub, 'coininator', ['missing'], self.hub.state['profile_id'])

    def test_multiple_items_in_one_module_and_unsaved_review(self):
        module = 'coininator'; panel = self.hub.collections[module]
        second = panel.store.save(dict(SPECS[module].sample, title='Second coin', year='1946'))
        receive_navigation(self.hub, module, [self.ids[module], second], self.hub.state['profile_id'])
        self.assertEqual({i.id for i in panel.visible}, {self.ids[module], second})
        receive_navigation(self.hub, module, [second], self.hub.state['profile_id'])
        self.assertEqual(panel.current().id, second)
        receive_navigation(self.hub, module, [self.ids[module], second], self.hub.state['profile_id'])
        panel.add_item(); panel.editor.title.setText('Unsaved')
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Cancel):
            receive_navigation(self.hub, module, [second], self.hub.state['profile_id'])
        self.assertEqual(panel.discovery_ids, {self.ids[module], second})
        panel.editor.discard(); panel.editor = None
