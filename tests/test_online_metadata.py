import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from PyQt6.QtWidgets import QApplication,QDialog,QWidget
from mediainator.online_metadata import Preferences,origin,gate,imported,BUILTINS,context
from mediainator.source_metadata import parse_page,banknote_search,banknote_details
from mediainator.download_metadata import combine
from mediainator.settings import defaults

APP=QApplication.instance() or QApplication([])


class OnlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.owner=QWidget();self.owner.state=defaults();self.owner.app_data=self.root
        self.addCleanup(self.owner.deleteLater)
        self.prefs=context(self.owner)

    def test_preferences_are_per_profile_and_module_and_survive_reopen(self):
        value=self.prefs.load('bookinator')
        self.assertEqual(value['consent'],'ask')
        value.update(consent='allow',provider='google',websites=['https://publisher.example/books'])
        self.prefs.save('bookinator',value)
        self.assertEqual(Preferences(self.prefs.path,self.prefs.profile).load('bookinator'),value)
        self.assertEqual(self.prefs.load('movieinator')['consent'],'ask')
        self.assertEqual(Preferences(self.prefs.path,str(uuid4())).load('bookinator')['consent'],'ask')
        with self.assertRaises(ValueError):self.prefs.save('organizeinator',value)
        with self.assertRaises(ValueError):self.prefs.save('bookinator',dict(value,provider='unknown'))
        for url in ('http://example.org','file:///etc/passwd','https://name:secret@example.org','https://example.org:8443'):
            with self.assertRaises(ValueError):origin(url)

    def test_consent_blocks_requests_and_provider_changes_require_review(self):
        with patch('mediainator.online_metadata_ui.SettingsDialog') as dialog:
            dialog.return_value.exec.return_value=0
            self.assertFalse(gate(self.owner,'bookinator','openlibrary'))
        value=self.prefs.load('bookinator');value['consent']='allow';self.prefs.save('bookinator',value)
        with patch('mediainator.online_metadata_ui.SettingsDialog') as dialog:
            self.assertTrue(gate(self.owner,'bookinator','openlibrary'));dialog.assert_not_called()
            dialog.return_value.exec.return_value=0
            self.assertFalse(gate(self.owner,'bookinator','google'));dialog.assert_called_once()
        self.assertFalse(gate(self.owner,'documentinator','structured'))

    def test_settings_save_cancel_websites_and_forget_approval(self):
        from mediainator.online_metadata_ui import SettingsDialog
        dialog=SettingsDialog(self.owner,'recipeinator')
        dialog.consent.setCurrentIndex(dialog.consent.findData('allow'))
        dialog.websites.setPlainText('https://author.example/recipes\nhttps://other.example')
        dialog.reject();self.assertEqual(self.prefs.load('recipeinator')['consent'],'ask')
        dialog.save();saved=self.prefs.load('recipeinator')
        self.assertEqual(saved['consent'],'allow');self.assertEqual(len(saved['websites']),2)
        self.assertEqual(saved['approved_origins'],[])
        dialog.deleteLater()

    def test_structured_records_are_type_filtered_and_personal_data_excluded(self):
        for module,kind in [('recipeinator','Recipe'),('gameinator','VideoGame'),('pictureinator','ImageObject'),('videoinator','VideoObject')]:
            obj={'@type':kind,'name':'Example','author':{'name':'Creator'},'image':'https://img.example/a.png',
                 'notes':'Do not import','rating':5,'price':123,'recipeIngredient':['flour','water'],
                 'recipeInstructions':[{'@type':'HowToStep','text':'Mix'}]}
            html='<script type="application/ld+json">'+json.dumps({'@graph':[obj,{'@type':'Organization','name':'Wrong'}]})+'</script>'
            records=parse_page(module,html,'https://author.example/item')
            self.assertEqual(len(records),1);self.assertNotIn('notes',records[0]);self.assertNotIn('rating',records[0])
            if module=='recipeinator':self.assertEqual(records[0]['method'],'Mix')
        self.assertEqual(parse_page('recipeinator','<p>No structured data</p>','https://author.example'),[])

    def test_structured_keep_overwrite_merge_preserve_private_fields(self):
        old={'title':'Local','notes':'Private','tags':'Mine','rating':5}
        new={'title':'Remote','ingredients':'flour'}
        kept,_=combine('recipeinator',old,new,'keep');self.assertEqual(kept,old)
        over,_=combine('recipeinator',old,new,'overwrite');self.assertEqual(over['notes'],'Private')
        merged,conflicts=combine('recipeinator',old,new,'merge')
        self.assertIn('title',conflicts);self.assertEqual(merged['ingredients'],'flour')
        with self.assertRaises(ValueError):combine('recipeinator',old,{'notes':'leak'},'overwrite')

    def test_numista_banknote_filter_and_mapping(self):
        calls=[]
        record={'id':123,'category':'banknote','title':'Banknote','issuer':{'name':'Country'},
                'value':{'text':'20','currency':{'name':'Mark'}},'composition':{'text':'Paper'},
                'obverse':{'description':'Front','picture':'https://en.numista.com/front.jpg'}}
        def get(path):calls.append(path);return {'types':[record,dict(record,id=124,category='coin')]} if '?' in path and '/types?' in path else record
        self.assertEqual(len(banknote_search('20 Mark',get)),1);self.assertIn('category=banknote',calls[0])
        fields=banknote_details(123,get);self.assertEqual(fields['material'],'Paper')
        self.assertEqual(fields['obverse'],'Front');self.assertNotIn('price',fields)
        with self.assertRaises(ValueError):banknote_details(123,lambda _:dict(record,category='coin'))

    def panel(self,module='recipeinator'):
        from mediainator.collection_store import CollectionStore
        from mediainator.collection_specs import SPECS
        from mediainator.collection_ui import CollectionPanel
        store=CollectionStore(self.root/module,module,self.owner.state['profile_id']);store.initialize()
        panel=CollectionPanel(SPECS[module],self.owner.state,lambda:None,store,self.owner)
        panel.app_data=self.root
        self.addCleanup(panel.shutdown)
        ids=[store.save({'title':f'Recipe {i}'}) for i in range(2)]
        panel.reload();return panel,ids

    def test_import_queue_requires_consent_deduplicates_and_never_contacts_for_denial(self):
        panel,ids=self.panel()
        with patch('mediainator.online_lookup.lookup_editor') as lookup:
            imported(panel,'recipeinator',ids+ids);APP.processEvents()
            self.assertEqual(len(panel.online_review.ids),2);lookup.assert_not_called()
            panel.online_review.close()
            value=self.prefs.load('recipeinator');value['consent']='deny';self.prefs.save('recipeinator',value)
            with patch('mediainator.online_metadata_ui.ImportReview') as factory:
                imported(panel,'recipeinator',ids);factory.assert_not_called()
                imported(panel,'documentinator',ids);factory.assert_not_called()

    def test_allowed_imports_review_each_item_and_stop_on_close(self):
        panel,ids=self.panel();value=self.prefs.load('recipeinator');value['consent']='allow';self.prefs.save('recipeinator',value)
        with patch('mediainator.online_lookup.lookup_editor') as lookup:
            imported(panel,'recipeinator',ids);APP.processEvents();APP.processEvents()
            self.assertEqual(lookup.call_count,1)
            panel.editor.close()
            from PyQt6.QtTest import QTest
            QTest.qWait(180);APP.processEvents();APP.processEvents()
            self.assertEqual(lookup.call_count,2)
            self.assertEqual([i.title for i in panel.store.load()],['Recipe 1','Recipe 0'])
            panel.online_review.close();panel.editor.close();APP.processEvents()

    def test_source_cancel_and_new_website_approval_precede_transport(self):
        from mediainator.collection_ui import CollectionEditor
        from mediainator.online_lookup import SourceDialog
        panel,ids=self.panel();editor=CollectionEditor(panel,panel.store.get(ids[0]))
        value=self.prefs.load('recipeinator');value['consent']='allow';self.prefs.save('recipeinator',value)
        dialog=SourceDialog(editor,'recipeinator');dialog.query.setText('https://author.example/recipe')
        from PyQt6.QtWidgets import QMessageBox
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No),patch.object(dialog,'start') as start:
            dialog.search();start.assert_not_called()
        self.assertEqual(self.prefs.load('recipeinator')['approved_origins'],[])
        dialog.reject();editor.deleteLater()

    def test_preferences_not_contaminated_by_session_keys(self):
        from mediainator.online_metadata import SESSION_KEYS
        SESSION_KEYS[(self.prefs.profile,'currencyinator','banknote')]='test-secret'
        value=self.prefs.load('currencyinator');value['consent']='allow';self.prefs.save('currencyinator',value)
        self.assertNotIn(b'test-secret',self.prefs.path.read_bytes())
        SESSION_KEYS.clear()

    def test_artwork_downloads_obey_consent_and_offline_fallback_does_not_poison_cache(self):
        from mediainator.thumbnails import ThumbnailLoader,render
        from PyQt6.QtGui import QImage,QColor
        from PyQt6.QtTest import QTest
        import io
        image=QImage(20,20,QImage.Format.Format_RGB32);image.fill(QColor('blue'))
        attachment=self.root/'attached.png';image.save(str(attachment))
        candidates=(('image','https://images.example/art.png'),('image',str(attachment)))
        cache=self.root/'offline.png'
        with patch('mediainator.thumbnails.urlopen') as network:
            self.assertFalse(render(candidates,cache,allow_remote=False).isNull())
            network.assert_not_called();self.assertFalse(cache.exists())
        loader=ThumbnailLoader(self.owner,'recipeinator');loader.cache=self.root/'thumb-cache'
        with patch('mediainator.thumbnails.urlopen') as network:
            loader.icon(candidates);QTest.qWait(150)
            network.assert_not_called()
        value=self.prefs.load('recipeinator');value['consent']='allow';self.prefs.save('recipeinator',value)
        class Response(io.BytesIO):url='https://images.example/art.png'
        with patch('mediainator.thumbnails.urlopen',return_value=Response(attachment.read_bytes())) as network:
            loader.icon(candidates);QTest.qWait(150)
            network.assert_called_once()
        loader.shutdown()
