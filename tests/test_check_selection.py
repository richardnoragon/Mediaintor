import tempfile,unittest
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from mediainator.settings import defaults
from mediainator.collection_specs import SPECS
from mediainator.collection_store import CollectionStore
from mediainator.collection_ui import CollectionPanel
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.movie_ui import Movieinator
from mediainator.music_ui import Musicinator
from mediainator.check_selection import COLLECTIONS,select_visible,clear
from mediainator.reports import snapshot
APP=QApplication.instance() or QApplication([])

class CheckboxTests(unittest.TestCase):
    def test_eight_modules_grid_list_filter_reload_and_report(self):
        for mid in sorted(COLLECTIONS|{'movieinator','musicinator'}):
            with self.subTest(module=mid),tempfile.TemporaryDirectory() as folder:
                state=defaults();root=Path(folder);profile=state['profile_id']
                if mid in COLLECTIONS:
                    store=CollectionStore(root,mid,profile);store.initialize()
                    for i in range(3):store.save(dict(SPECS[mid].sample,title=f'Example {i}'))
                    panel=CollectionPanel(SPECS[mid],state,lambda:None,store)
                else:
                    store=(MovieStore if mid=='movieinator' else MusicStore)(root/'catalog.sqlite',profile)
                    store.initialize()
                    for i in range(3):getattr(store,'add_movie' if mid=='movieinator' else 'add_album')(dict(title=f'Example {i}'))
                    panel=(Movieinator if mid=='movieinator' else Musicinator)(state,lambda:None,store)
                ids=[i.id for i in panel.visible]
                for row in (0,1):
                    if mid in COLLECTIONS:panel.grid.item(row).setCheckState(Qt.CheckState.Checked)
                    else:panel.grid.model().setData(panel.grid.model().index(row,0),Qt.CheckState.Checked,Qt.ItemDataRole.CheckStateRole)
                self.assertEqual(panel.checked_ids,set(ids[:2]));self.assertEqual(panel.selection_count.text(),'2 selected')
                for row in (0,1):self.assertEqual(panel.table.model().data(panel.table.model().index(row,0),Qt.ItemDataRole.CheckStateRole),Qt.CheckState.Checked if mid not in COLLECTIONS else Qt.CheckState.Checked.value)
                panel.search.setText('Example 2')
                self.assertEqual(panel.checked_ids,set(ids[:2]))
                self.assertEqual(set(snapshot(panel,mid)[1]['selected']),set(ids[:2]))
                select_visible(panel);self.assertEqual(panel.selection_count.text(),'3 selected')
                panel.search.clear();panel.reload()
                self.assertEqual(panel.checked_ids,set(ids))
                if mid in COLLECTIONS:panel.table.item(0,0).setCheckState(Qt.CheckState.Unchecked)
                else:panel.table.model().setData(panel.table.model().index(0,0),Qt.CheckState.Unchecked,Qt.ItemDataRole.CheckStateRole)
                self.assertEqual(len(panel.checked_ids),2)
                clear(panel);self.assertEqual(panel.selection_count.text(),'0 selected')
                select_visible(panel)
                if mid in COLLECTIONS:store.trash(ids[0],store.get(ids[0]).revision)
                else:getattr(store,'remove_movie' if mid=='movieinator' else 'remove_album')(ids[0])
                panel.reload();self.assertNotIn(ids[0],panel.checked_ids)
                panel.shutdown();panel.deleteLater();APP.processEvents()
