import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QComboBox, QDialogButtonBox, QDialog
from mediainator.download_metadata import combine, validate_catalog_metadata, Client, allowed
from mediainator.metadata_sources import movie_record, music_record, paper_record, stamp_record, search
from mediainator.catalog_download_ui import download, review, CatalogDownloadDialog, _workers
from mediainator.movie_store import MovieStore, ConflictError as MovieConflict
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore
from mediainator.movie_ui import MovieEditor
from mediainator.music_ui import AlbumEditor
from mediainator.paper_ui import ItemEditor
from mediainator.collection_specs import SPECS
from mediainator.collection_store import CollectionStore
from mediainator.collection_ui import CollectionPanel, CollectionEditor
from mediainator.settings import defaults

APP=QApplication.instance() or QApplication([])
MBID='12345678-1234-1234-1234-123456789012'


def claim(value):return {'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':value}}}


class AdapterTests(unittest.TestCase):
    def test_movie_native_fields_and_provenance_without_personal_data(self):
        result=movie_record(dict(id=12,title='Film',original_title='Original',release_date='2020-03-04',runtime=98,
            overview='<p>Plot</p>',imdb_id='tt123',poster_path='/poster.jpg',genres=[{'name':'Drama'}],
            credits={'crew':[{'job':'Director','name':'A'}],'cast':[{'name':'Actor'}]}))
        self.assertEqual(result['year'],2020);self.assertEqual(result['directors'],['A'])
        self.assertEqual(result['catalog_metadata']['imdb_id'],'tt123');self.assertEqual(result['synopsis'],'Plot')
        self.assertNotIn('notes',result);self.assertNotIn('rating',result)

    def test_music_release_and_original_year_are_distinct_tracks_retained(self):
        result=music_record({'id':MBID,'title':'Album','date':'2009','artist-credit':[{'name':'Artist'}],
            'release-group':{'first-release-date':'1979','primary-type':'Album'},'media':[{'position':2,'tracks':[{'number':'3','title':'Track','length':1000}]}],
            'label-info':[{'label':{'name':'Label'},'catalog-number':'CAT1'}],'barcode':'0012'})
        self.assertEqual(result['year'],1979);self.assertEqual(result['catalog_metadata']['release_date'],'2009')
        self.assertEqual(result['catalog_metadata']['tracks'][0]['disc'],2)
        self.assertNotIn('year',music_record({'id':MBID,'title':'Unknown original','date':'2000'}))

    def test_paper_full_bibliography_and_author_ids(self):
        result=paper_record({'DOI':'10.1234/x','title':['A <i>paper</i>'],'published':{'date-parts':[[2020,2]]},
            'author':[{'given':'Ada','family':'Lovelace','ORCID':'https://orcid.org/1','affiliation':[{'name':'Institute'}]}],
            'container-title':['Journal'],'volume':'8','issue':'2','page':'10-20','publisher':'Publisher','ISSN':['1234-5678'],
            'abstract':'<jats:p>Abstract</jats:p>'})
        self.assertEqual(result['authors'],['Ada Lovelace']);self.assertEqual(result['abstract'],'Abstract')
        self.assertEqual(result['catalog_metadata']['pages'],'10-20');self.assertEqual(result['identifiers'],[['ISSN','1234-5678']])
        self.assertEqual(result['catalog_metadata']['publication_date'],'2020-02');self.assertNotIn('tags',result)

    def test_stamp_rejects_nonstamp_preserves_date_precision(self):
        entity={'id':'Q1','labels':{'en':{'value':'Stamp'}},'claims':{'P31':[claim({'id':'Q16937116'})],
            'P17':[claim({'id':'Q2'})],'P577':[claim({'time':'+1840-00-00T00:00:00Z','precision':9})],
            'P3934':[claim({'amount':'+1','unit':'http://www.wikidata.org/entity/Q3'})]}}
        value=stamp_record(entity,{'Q2':'Country','Q3':'penny'})
        self.assertEqual(value['year'],1840);self.assertNotIn('issue_date',value);self.assertEqual(value['denomination'],'1')
        self.assertEqual(value['currency'],'penny');self.assertNotIn('price',value)
        entity['claims']['P31']=[claim({'id':'Q5'})]
        with self.assertRaises(ValueError):stamp_record(entity,{})

    def test_policies_preserve_personal_and_nested_missing_fields(self):
        old={'title':'Mine','notes':'Private','catalog_metadata':{'imdb_id':'tt1','collection':'Local'}}
        new={'title':'Remote','catalog_metadata':{'imdb_id':'tt2','source':'TMDb'}}
        self.assertEqual(combine('movie',old,new,'keep')[0],old)
        merged,conflicts=combine('movie',old,new,'merge')
        self.assertEqual(set(conflicts),{'title','catalog_metadata.imdb_id'})
        self.assertEqual(merged['catalog_metadata']['source'],'TMDb')
        overwritten,_=combine('movie',old,new,'overwrite')
        self.assertEqual(overwritten['notes'],'Private');self.assertEqual(overwritten['catalog_metadata']['collection'],'Local')
        with self.assertRaises(ValueError):combine('movie',old,{'notes':'Provider notes'},'overwrite')
        # Authors stay an explicit conflict: don't silently combine different works.
        self.assertEqual(combine('paper',{'authors':['A']},{'authors':['B']},'merge')[1],['authors'])

    def test_response_size_and_credentials_never_follow_redirects(self):
        from mediainator.download_metadata import Redirects
        from urllib.request import Request
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,size):return b'x'*size
        opener=unittest.mock.Mock();opener.open.return_value=Response()
        with patch('mediainator.download_metadata.build_opener',return_value=opener):
            with self.assertRaisesRegex(ValueError,'limit'):Client().get('https://api.crossref.org/works')
        request=Request('https://api.themoviedb.org/3/movie/1',headers={'Authorization':'Bearer private'})
        with self.assertRaises(ValueError):Redirects().redirect_request(request,None,302,'redirect',{},'https://image.tmdb.org/file')

    def test_transport_and_structured_value_limits(self):
        for url in ('http://api.crossref.org','https://api.crossref.org.evil.test','file:///etc/passwd','https://user:pass@api.crossref.org'):
            self.assertFalse(allowed(url))
        with self.assertRaises(ValueError):validate_catalog_metadata({'bad':float('nan')})
        with self.assertRaises(ValueError):validate_catalog_metadata({'huge':'x'*150001})
        with self.assertRaises(ValueError):Client().get('https://api.themoviedb.org/3/search/movie')
        with self.assertRaises(InterruptedError):Client(cancelled=lambda:True).get('https://api.crossref.org/works')


class StoreAndUITests(unittest.TestCase):
    def setUp(self):
        consent=patch('mediainator.online_metadata.gate',return_value=True);consent.start();self.addCleanup(consent.stop)
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.profile=str(uuid4())

    def wait(self,predicate):
        deadline=time.monotonic()+4
        while not predicate() and time.monotonic()<deadline:APP.processEvents();time.sleep(.005)
        self.assertTrue(predicate())

    def test_schema2_migrations_preserve_identity_notes_and_revisions(self):
        for domain,cls,table in [('movie',MovieStore,'movies'),('music',MusicStore,'albums'),('paper',PaperStore,'items')]:
            with self.subTest(domain=domain):
                location=self.root/domain if domain=='paper' else self.root/(domain+'.sqlite')
                store=cls(location,self.profile);add=getattr(store,{'movie':'add_movie','music':'add_album','paper':'add_item'}[domain])
                key=add({'title':'Original'});get=store.get_item if domain=='paper' else store.get
                before=get(key)
                with sqlite3.connect(store.path) as db:
                    db.execute(f'ALTER TABLE {table} DROP COLUMN catalog_metadata')
                    db.execute("UPDATE meta SET value='2' WHERE key='schema'")
                fresh=cls(location,self.profile);get=fresh.get_item if domain=='paper' else fresh.get
                self.assertEqual(get(key).title,before.title);self.assertEqual(get(key).revision,before.revision)
                self.assertEqual(get(key).catalog_metadata,{})
                update=getattr(fresh,{'movie':'update_movie','music':'update_album','paper':'update_item'}[domain])
                update(key,before.revision,{'catalog_metadata':{'source':'Test','pages':'12-20'}})
                self.assertEqual(get(key).catalog_metadata['pages'],'12-20')
                with sqlite3.connect(store.path) as db:self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0],'3')

    def test_all_editors_handoff_save_reload_protects_personal_data(self):
        for domain,cls,editor_cls in [('movie',MovieStore,MovieEditor),('music',MusicStore,AlbumEditor),('paper',PaperStore,ItemEditor)]:
            with self.subTest(domain=domain):
                store=cls(self.root/domain,self.profile)
                editor=editor_cls(store,None);self.addCleanup(editor.deleteLater)
                values=editor.raw_values();values['title']='Downloaded';values['catalog_metadata']={'source':'Test','external_id':'id'}
                if domain!='paper':values['notes']='Private'
                else:values['tags']=['Personal']
                with patch('mediainator.catalog_download_ui.CatalogDownloadDialog') as factory:
                    factory.return_value.exec.return_value=QDialog.DialogCode.Accepted;factory.return_value.selected=values
                    download(editor,domain)
                self.assertTrue(editor.dirty());self.assertFalse(store.path.exists())
                self.assertTrue(editor.save_changes(),editor.status.text());self.assertFalse(editor.dirty())
                obj=getattr(editor,{'movie':'movie','music':'album','paper':'item'}[domain])
                self.assertEqual(obj.catalog_metadata['external_id'],'id')
                self.assertEqual(obj.notes if domain!='paper' else list(obj.tags),'Private' if domain!='paper' else ['Personal'])

    def test_catalog_metadata_changes_share_revision_conflict_boundary(self):
        store=MovieStore(self.root/'movie.sqlite',self.profile)
        key=store.add_movie({'title':'Original','notes':'Mine'})
        store.update_movie(key,0,{'catalog_metadata':{'source_id':'first'}})
        with self.assertRaises(MovieConflict):store.update_movie(key,0,{'catalog_metadata':{'source_id':'stale'}})
        self.assertEqual(store.get(key).catalog_metadata['source_id'],'first')
        self.assertEqual(store.get(key).notes,'Mine')

    def test_artwork_cache_validates_bytes_and_keeps_content_identity(self):
        from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
        from PyQt6.QtGui import QImage
        from mediainator.catalog_download_ui import artwork
        image=QImage(2,2,QImage.Format.Format_RGB32);image.fill(0xff00ff)
        data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG')
        fields={'catalog_metadata':{'poster_url':'https://image.tmdb.org/a.png'}}
        path=artwork(fields,'movie',lambda *args,**kwargs:bytes(data),self.root/'art')
        self.assertTrue(Path(path).is_file());self.assertEqual(fields['cover'],path)
        self.assertEqual(artwork(fields,'movie',lambda *args,**kwargs:bytes(data),self.root/'art'),path)
        with self.assertRaises(ValueError):artwork(fields,'movie',lambda *args,**kwargs:b'not image',self.root/'art')

    def test_stamp_draft_and_save(self):
        store=CollectionStore(self.root/'stamp','stampinator',self.profile);store.initialize()
        panel=CollectionPanel(SPECS['stampinator'],defaults(),lambda:None,store);editor=CollectionEditor(panel)
        values=editor.values();values.update(title='Stamp',country='Country',condition='Used',quantity='2',source_id='Q1')
        with patch('mediainator.catalog_download_ui.CatalogDownloadDialog') as factory:
            factory.return_value.exec.return_value=QDialog.DialogCode.Accepted;factory.return_value.selected=values
            download(editor,'stamp')
        self.assertTrue(editor.dirty());self.assertFalse(store.load());self.assertTrue(editor.save_changes())
        self.assertEqual(store.load()[0].fields['condition'],'Used')
        panel.shutdown();panel.deleteLater();APP.processEvents()

    def test_review_conflicts_require_choice(self):
        errors=[]
        def select():
            dialog=APP.activeModalWidget()
            try:
                buttons=dialog.findChild(QDialogButtonBox);self.assertFalse(buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled())
                policy=dialog.findChild(QComboBox,'metadata_policy');policy.setCurrentIndex(policy.findData('overwrite'))
                buttons.button(QDialogButtonBox.StandardButton.Ok).click()
            except BaseException as exc:errors.append(exc);dialog.reject()
        QTimer.singleShot(0,select)
        selected=review(None,'movie',{'title':'Local','notes':'Private'},{'title':'Remote'})
        self.assertFalse(errors,errors);self.assertEqual(selected['title'],'Remote');self.assertEqual(selected['notes'],'Private')

    def test_async_cancel_and_network_failure_never_save(self):
        editor=ItemEditor(PaperStore(self.root/'paper',self.profile),None);self.addCleanup(editor.deleteLater)
        dialog=CatalogDownloadDialog(editor,'paper');dialog.query.setText('query')
        with patch('mediainator.metadata_sources.search',side_effect=OSError('offline')):
            dialog.search();self.wait(lambda:dialog.worker is None)
        self.assertIn('offline',dialog.status.text());self.assertTrue(dialog.search_button.isEnabled())
        def slow(*args):time.sleep(.08);return [{'id':'1','label':'Late'}]
        with patch('mediainator.metadata_sources.search',side_effect=slow):
            dialog.search();dialog.reject();self.wait(lambda:not _workers)
        self.assertFalse(dialog.records);self.assertFalse(editor.dirty());self.assertFalse(editor.store.path.exists())


if __name__=='__main__':unittest.main()
