"""Metadata edits remain drafts until Save and retain provider/private data."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QWidget
from mediainator.metadata_fields_ui import CatalogFieldsDialog, edit_catalog_fields
from mediainator.catalog_download_ui import fill_catalog_ui
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore
from mediainator.movie_ui import MovieEditor
from mediainator.music_ui import AlbumEditor
from mediainator.paper_ui import ItemEditor

APP=QApplication.instance() or QApplication([])

class MetadataEditorTests(unittest.TestCase):
    def test_named_nested_fields_preserve_untouched_types_and_source(self):
        original={'source':'MusicBrainz','downloaded_utc':'2026-10-08','barcode':'001234',
                  'tracks':[{'title':'Old','disc':2,'duration_ms':1234,'artists':['A','B']}],
                  'unknown':{'number':1,'flag':True,'null':None,'numbers':[1,2]}}
        dialog=CatalogFieldsDialog(None,'music',original)
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.values(),original)
        self.assertFalse(dialog.widgets[('source',)].isEnabled())
        dialog.widgets[('tracks',0,'title')].setText('New')
        dialog.widgets[('tracks',0,'duration_ms')].setText('invalid')
        with self.assertRaises(ValueError):dialog.values()
        dialog.widgets[('tracks',0,'duration_ms')].setText('4567')
        result=dialog.values()
        self.assertEqual(result['tracks'][0]['duration_ms'],4567)
        self.assertEqual(result['unknown'],original['unknown'])
        self.assertEqual(result['barcode'],'001234')
        self.assertEqual(original['tracks'][0]['title'],'Old')

    def test_blank_schema_has_no_unintended_changes(self):
        for domain in ('movie','music','paper'):
            dialog=CatalogFieldsDialog(None,domain,{})
            self.assertEqual(dialog.values(),{})
            dialog.deleteLater()
        dialog=CatalogFieldsDialog(None,'music',{})
        dialog.widgets[('tracks',0,'title')].setText('First track')
        self.assertEqual(dialog.values(),{'tracks':[{'title':'First track'}]})
        dialog.add_record('tracks',{'title':'','disc':1})
        dialog.widgets[('tracks',1,'title')].setText('Second track')
        self.assertEqual(dialog.values()['tracks'],[{'title':'First track'},{'title':'Second track'}])
        dialog.deleteLater()

    def test_cancel_apply_save_and_reload(self):
        for domain,store_cls,editor_cls,field in [('movie',MovieStore,MovieEditor,'certification'),
                ('music',MusicStore,AlbumEditor,'barcode'),('paper',PaperStore,ItemEditor,'pages')]:
            with self.subTest(domain=domain),tempfile.TemporaryDirectory() as folder:
                store=store_cls(Path(folder)/domain,str(uuid4()))
                editor=editor_cls(store,None)
                self.addCleanup(editor.deleteLater)
                editor.title.setText('Example')
                if domain=='paper':editor.tags.setText('Private')
                else:editor.notes.setPlainText('Private')
                fill_catalog_ui(editor,{'catalog_metadata':{'source':'Provider','unknown':{'keep':True}}})
                self.assertTrue(editor.save_changes(),editor.status.text())
                before=deepcopy(editor.catalog_metadata)
                with patch('mediainator.metadata_fields_ui.CatalogFieldsDialog') as factory:
                    factory.return_value.exec.return_value=QDialog.DialogCode.Rejected
                    edit_catalog_fields(editor,domain)
                self.assertEqual(editor.catalog_metadata,before);self.assertFalse(editor.dirty())
                changed=dict(before,**{field:'123'})
                with patch('mediainator.metadata_fields_ui.CatalogFieldsDialog') as factory:
                    factory.return_value.exec.return_value=QDialog.DialogCode.Accepted
                    factory.return_value.selected=changed
                    edit_catalog_fields(editor,domain)
                obj=getattr(editor,{'movie':'movie','music':'album','paper':'item'}[domain])
                get=store.get_item if domain=='paper' else store.get
                self.assertNotIn(field,get(obj.id).catalog_metadata)
                self.assertTrue(editor.dirty())
                self.assertTrue(editor.save_changes(),editor.status.text())
                saved=get(obj.id)
                self.assertEqual(saved.catalog_metadata,changed)
                self.assertEqual(list(saved.tags) if domain=='paper' else saved.notes,['Private'] if domain=='paper' else 'Private')
                self.assertFalse(editor.dirty())

    def test_menu_routes_to_existing_editor_and_handles_no_selection(self):
        from mediainator.metadata_menu import install_metadata_action
        from unittest.mock import Mock
        for module,method in [('movieinator','edit_movie'),('musicinator','edit_album'),
                               ('paperinator','edit_item'),('coininator','edit_item'),('stampinator','edit_item'),
                               ('gameinator','edit_item'),('pictureinator','edit_item'),('recipeinator','edit_item'),('currencyinator','edit_item')]:
            panel=QWidget();panel.store=object();panel.current=Mock(return_value=None)
            setattr(panel,method,Mock());menu=QMenu(panel)
            install_metadata_action(panel,module,menu)
            with patch('mediainator.metadata_menu.QMessageBox.information') as info:
                panel.metadata_action.trigger();info.assert_called_once()
            getattr(panel,method).assert_not_called()
            panel.current.return_value=type('Item',(),{'trashed':False})()
            panel.metadata_action.trigger();getattr(panel,method).assert_called_once()
            panel.deleteLater()

    def test_waiting_modules_are_explicitly_disabled(self):
        from mediainator.metadata_menu import install_metadata_action
        for module in ('videoinator','organizeinator'):
            panel=QWidget();menu=QMenu(panel)
            install_metadata_action(panel,module,menu)
            self.assertIn('awaiting your input',menu.actions()[0].text())
            self.assertFalse(menu.actions()[0].isEnabled())
            panel.deleteLater()

    def test_new_guide_fields_save_and_reopen_without_losing_old_data(self):
        from mediainator.collection_specs import SPECS,validate_fields
        from mediainator.collection_store import CollectionStore
        from mediainator.collection_ui import CollectionPanel,CollectionEditor
        from mediainator.settings import defaults
        samples={'currencyinator':{'issuer':'Example central bank','serial_number':'AB001234','material':'Paper','watermark':'Portrait'},
                 'gameinator':{'franchise':'Example series','release_date':'2020-02-03','description':'Game story','pegi':'12','players':'2–4'},
                 'pictureinator':{'caption':'Holiday','lens':'50mm','iso':200,'latitude':'-33.86','longitude':'151.21'},
                 'recipeinator':{'description':'Family recipe','yield':'24 cookies','total_minutes':40,'last_cooked':'2026-10-08','times_cooked':3}}
        for module,fields in samples.items():
            with self.subTest(module=module),tempfile.TemporaryDirectory() as folder:
                store=CollectionStore(Path(folder),module,str(uuid4()));store.initialize()
                spec=SPECS[module]
                key=store.save(dict(spec.sample,notes='Keep me',rating=4))
                panel=CollectionPanel(spec,defaults(),lambda:None,store)
                editor=CollectionEditor(panel,store.get(key))
                draft=editor.values();draft.update(fields)
                baseline=deepcopy(editor.baseline);editor.load(draft);editor.baseline=baseline
                self.assertTrue(editor.dirty());self.assertNotIn(next(iter(fields)),store.get(key).fields)
                self.assertTrue(editor.save_changes(),editor.status.text())
                saved=store.get(key).fields
                self.assertEqual(saved['notes'],'Keep me');self.assertEqual(saved['rating'],4)
                for field in fields:self.assertEqual(saved[field],validate_fields(spec,dict(spec.sample,**fields))[field])
                again=CollectionEditor(panel,store.get(key));self.assertFalse(again.dirty())
                panel.shutdown();panel.deleteLater();APP.processEvents()
        for latitude,longitude in [('91','0'),('0','-181')]:
            with self.assertRaises(ValueError):validate_fields(SPECS['pictureinator'],dict(title='Invalid',latitude=latitude,longitude=longitude))
