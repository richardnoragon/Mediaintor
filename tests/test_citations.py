"""Reference interchange, source identity, style processing and Writer packaging."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from uuid import uuid4
from zipfile import ZipFile
from mediainator.citations import (ASSETS, STYLES, import_fields, item_record, missing_fields,
                                   parse_references, plain, render)
from mediainator.citation_bridge import execute, library_records, book_records
from mediainator.paper_store import PaperStore


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.profile = str(uuid4())
        self.store = PaperStore(self.root/'paper', self.profile); self.store.initialize()
        self.connection = dict(root=str(self.store.root), profile_id=self.profile, library_uuid=self.store.library_uuid())
        self.records = [dict(id='a', type='book', title='A Book', author=[dict(family='Smith', given='Jane')],
                             issued={'date-parts': [[2020]]}, publisher='Press'),
                        dict(id='b', type='book', title='Second Book', author=[dict(family='Smith', given='Jane')],
                             issued={'date-parts': [[2020]]}, publisher='Press')]

    def file(self, name, text):
        path=self.root/name; path.write_text(text, encoding='utf-8'); return path

    def test_interchange_and_preferred_version(self):
        path=self.file('refs.bib', '@article{key, title={Nested {Braces} and accents}, author={Doe, Jane and Smith, John}, year={2023}, journal={Journal}, volume={4}, number={2}, pages={12--20}, doi={10.1000/abc}}')
        record=parse_references(path)[0]
        self.assertEqual(record['author'][0], {'family':'Doe','given':'Jane'})
        key=self.store.add_item(import_fields(record), versions=[dict(label='Published',year=2024,doi='10.1000/updated',venue='New Journal')])
        r=item_record(self.store.get_item(key));self.assertEqual(r['issued']['date-parts'][0][0],2024)
        self.assertEqual(r['DOI'],'10.1000/updated');self.assertEqual(r['volume'],'4');self.assertEqual(r['page'],'12--20')
        self.assertEqual(r['container-title'],'New Journal')
        ris=self.file('refs.ris','TY  - JOUR\nTI  - Test title\nAU  - Doe, Jane\nPY  - 2022/03/01\nJO  - Journal\nSP  - 10\nEP  - 20\nDO  - 10.1000/test\nER  - \n')
        r=parse_references(ris)[0];self.assertEqual(r['page'],'10–20');self.assertEqual(r['type'],'article-journal')
        self.assertEqual(parse_references(self.file('refs.json',json.dumps(self.records))),self.records)

    def test_reject_malformed_imports_before_writes(self):
        for name,text in [('bad.ris','TY  - JOUR\nTI  - Unclosed'),('bad.json','[{"title":"X","author":"invalid"}]'),
                          ('bad.bib','@article{bad, title={Unclosed'),('date.json','[{"title":"X","issued":{"date-parts":"wrong"}}]')]:
            with self.subTest(name=name),self.assertRaises(ValueError):parse_references(self.file(name,text))
        self.assertEqual(self.store.load().items,())

    def test_csl_names_dates_and_unicode_roundtrip(self):
        r=dict(id='corp',type='report',title='Énergie',author=[{'literal':'World Health Organization'}],
               issued={'date-parts':[[2024,3,12]]},editor=[{'family':'Mueller','given':'J'}],publisher='UN')
        key=self.store.add_item(import_fields(r)); result=item_record(self.store.get_item(key))
        self.assertEqual(result['author'],r['author']);self.assertEqual(result['issued'],r['issued']);self.assertEqual(result['editor'],r['editor'])
        self.assertFalse(missing_fields(result))

    def test_all_styles_and_locators(self):
        for style in STYLES:
            with self.subTest(style=style):
                result=render(self.records[:1],[dict(citationID='one',citationItems=[dict(id='a',locator='12',label='page')])],style)
                citation=plain(result['citations'][0]);bib=''.join(result['bibliography'])
                self.assertIn('12',citation);self.assertIn('A Book',bib);self.assertIn('<i>',bib)
                self.assertEqual(result['noteStyle'], style=='chicago-notes-bibliography')
                self.assertIn('[1',citation) if style=='ieee' else self.assertIn('Smith',citation)

    def test_disambiguation_subsequent_notes_and_numeric_order(self):
        clusters=[dict(citationID='c1',citationItems=[dict(id='b')]),dict(citationID='c2',citationItems=[dict(id='a')])]
        result=render(self.records,clusters,'apa')
        self.assertIn('2020b',result['citations'][0]);self.assertIn('2020a',result['citations'][1])
        result=render(self.records,clusters,'ieee');self.assertEqual(result['citations'],['[1]','[2]'])
        clusters=[dict(citationID='n1',citationItems=[dict(id='a')]),dict(citationID='n2',citationItems=[dict(id='a',locator='5',label='page')])]
        result=render(self.records,clusters,'chicago-notes-bibliography')
        self.assertNotIn('Press',result['citations'][1]);self.assertIn('5',result['citations'][1])

    def test_refresh_metadata_and_deleted_sources(self):
        key=self.store.add_item(import_fields(self.records[0]));record=item_record(self.store.get_item(key))
        request=dict(connection=self.connection,records=[record],clusters=[dict(citationID='c',citationItems=[dict(id=record['id'])])],style='apa')
        current=self.store.get_item(key);self.store.update_item(key,current.revision,dict(title='Changed title'))
        result=execute(request);self.assertIn('Changed title',''.join(result['bibliography']))
        self.store.trash([('item',key)])
        deleted=execute(request)
        self.assertTrue(any('retained embedded reference' in warning for warning in deleted['warnings']))
        broken=dict(self.connection,library_uuid=str(uuid4()))
        with self.assertRaises(ValueError):library_records(broken)
        # An embedded document remains format-able when explicitly disconnected.
        result=execute(dict(request,connection=None));self.assertIn('A Book',''.join(result['bibliography']))

    def test_multi_source_and_uncited_bibliography(self):
        result=render(self.records,[dict(citationID='multi',citationItems=[dict(id='a'),dict(id='b')])],'apa')
        self.assertEqual(len(result['citations']),1);self.assertEqual(len(result['bibliography']),2)
        result=render(self.records,style='apa',uncited=['a','b']);self.assertEqual(len(result['bibliography']),2)
        with self.assertRaises(ValueError):render(self.records,[dict(citationID='bad',citationItems=[dict(id='missing')])])

    def test_pinned_asset_integrity(self):
        sources=json.loads((ASSETS/'sources.json').read_text())
        for repo in sources.values():
            for name,digest in repo['files'].items():
                self.assertEqual(hashlib.sha256((ASSETS/name).read_bytes()).hexdigest(),digest)

    def test_book_links_read_current_metadata_without_writes(self):
        folder=self.root/'books';folder.mkdir();db=sqlite3.connect(folder/'metadata.db')
        db.executescript('CREATE TABLE books(id,uuid,title,pubdate); CREATE TABLE authors(id,name); CREATE TABLE books_authors_link(id,book,author); CREATE TABLE publishers(id,name); CREATE TABLE books_publishers_link(book,publisher); CREATE TABLE identifiers(book,type,val);')
        db.execute('INSERT INTO books VALUES(1,?,?,?)',('book-uuid','Source book','2020-01-01'))
        db.execute('INSERT INTO authors VALUES(1,?)',('Doe, Jane',));db.execute('INSERT INTO books_authors_link VALUES(1,1,1)');db.commit()
        record=book_records(folder)[0];fields=import_fields(record)
        fields['catalog_metadata']['bookinator_link']=dict(root=str(folder),uuid='book-uuid')
        self.store.add_item(fields)
        db.execute('UPDATE books SET title=?',('Updated book',));db.commit();db.close()
        before=(folder/'metadata.db').read_bytes();records,_=library_records(self.connection)
        self.assertEqual(records[0]['title'],'Updated book');self.assertEqual((folder/'metadata.db').read_bytes(),before)

    def test_extension_contains_runtime_and_manifest(self):
        from mediainator.citation_ui import build_extension
        path=self.root/'paperinator.oxt';build_extension(path)
        with ZipFile(path) as archive:
            self.assertIn('META-INF/manifest.xml',archive.namelist());self.assertIn('Addons.xcu',archive.namelist())
            runtime=json.loads(archive.read('Scripts/python/runtime.json'))
            self.assertTrue(Path(runtime['python']).is_file())
            import xml.etree.ElementTree as ET
            ET.fromstring(archive.read('Addons.xcu'));ET.fromstring(archive.read('META-INF/manifest.xml'))


    def test_extension_builds_from_epoch_timestamped_package_files(self):
        from unittest.mock import patch
        from mediainator.citation_ui import build_extension
        import os
        real_stat = os.stat
        def epoch_stat(path, *args, **kwargs):
            result = real_stat(path, *args, **kwargs)
            if 'writer_extension' in str(path):
                values = list(result); values[8] = 0
                return os.stat_result(values)
            return result
        target = self.root/'epoch.oxt'
        with patch('zipfile.os.stat', side_effect=epoch_stat): build_extension(target)
        with ZipFile(target) as archive:
            self.assertTrue(all(info.date_time[0] >= 1980 for info in archive.infolist()))


class CitationUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        from mediainator.paper_ui import Paperinator
        from mediainator.settings import defaults
        from mediainator.citation_ui import BibliographyDialog
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.state=defaults();self.store=PaperStore(self.root/'paper',self.state['profile_id'])
        self.owner=Paperinator(self.state,lambda:None,self.store);self.addCleanup(self.owner.deleteLater)
        self.key=self.store.add_item(dict(title='Test reference',authors=['Doe, Jane'],year=2022));self.owner.reload()
        self.dialog=BibliographyDialog(self.owner);self.addCleanup(self.dialog.deleteLater)

    def test_checkboxes_survive_filter_and_supply_bibliography(self):
        from PyQt6.QtCore import Qt
        self.owner.table.item(0,0).setCheckState(Qt.CheckState.Checked)
        self.assertIn(self.key,self.owner.checked_ids)
        self.owner.search.setText('no-match');self.owner.search_changed()
        self.owner.search.clear();self.owner.search_changed()
        self.assertEqual(self.owner.table.item(0,0).checkState(),Qt.CheckState.Checked)
        self.assertTrue(self.dialog.preview());self.assertIn('Test reference',self.dialog.html)
        self.assertIn('paper:'+self.key,[r['id'] for r in self.dialog.selected_records()])

    def test_reference_import_review_defaults_duplicates_unchecked(self):
        from unittest.mock import patch
        from PyQt6.QtWidgets import QDialog,QListWidget
        from PyQt6.QtCore import Qt
        path=self.root/'references.json';path.write_text(json.dumps([
            dict(id='duplicate',type='article-journal',title='Test reference'),
            dict(id='new',type='report',title='New reference',author=[dict(family='Smith')])]))
        states=[]
        def accept(dialog):
            listing=dialog.findChild(QListWidget)
            states.extend(listing.item(i).checkState() for i in range(listing.count()))
            return QDialog.DialogCode.Accepted
        with patch('mediainator.citation_ui.QFileDialog.getOpenFileName',return_value=(str(path),'')),patch.object(QDialog,'exec',accept):
            self.dialog.import_references()
        self.assertEqual(states,[Qt.CheckState.Unchecked,Qt.CheckState.Checked])
        self.assertEqual(len(self.store.load().items),2)
        added=next(i for i in self.store.load().items if i.title=='New reference')
        self.assertTrue(added.needs_review);self.assertEqual(added.catalog_metadata['citation']['id'],'new')

    def test_project_selection_and_connection_identity(self):
        from mediainator.citation_ui import connection
        project=self.store.add_container('project','Research')
        self.store.add_members(project,[('item',self.key)]);self.owner.reload()
        from mediainator.citation_ui import BibliographyDialog
        dialog=BibliographyDialog(self.owner);self.addCleanup(dialog.deleteLater)
        dialog.scope.setCurrentIndex(1)
        self.assertEqual(dialog.selected_records()[0]['id'],'paper:'+self.key)
        self.owner.checked_ids.add(self.key);config=connection(self.owner)
        self.assertEqual(config['profile_id'],self.state['profile_id']);self.assertEqual(config['selected_ids'],['paper:'+self.key])

    def test_project_membership_updates_on_manual_refresh(self):
        project=self.store.add_container('project','Research')
        self.store.add_members(project,[('item',self.key)])
        config=dict(root=str(self.store.root),profile_id=self.store.profile_id,library_uuid=self.store.library_uuid())
        request=dict(connection=config,records=[],clusters=[],uncited=[],bibliography_scope=dict(kind='project',id=project))
        self.assertEqual(len(execute(request)['bibliography']),1)
        second=self.store.add_item(dict(title='Another source'))
        self.store.add_members(project,[('item',second)])
        self.assertEqual(len(execute(request)['bibliography']),2)


if __name__=='__main__':unittest.main()
