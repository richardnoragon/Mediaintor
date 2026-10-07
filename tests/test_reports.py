from pathlib import Path
from types import SimpleNamespace
import tempfile
import sqlite3
from contextlib import closing
import time
import unittest
from unittest.mock import patch
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication, QPushButton, QFileDialog
from mediainator.reports import ReportPreferences,render,snapshot,owner_id
from mediainator.report_ui import ReportDialog,ReportViewer
from mediainator.settings import defaults,SettingsStore
from mediainator.window import Hub
from mediainator.modules import MODULES,launch_module
from mediainator.hub_store import HubStore
from mediainator.database_info import REPORT_MENU_MODULES

APP=QApplication.instance() or QApplication([])


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_five_preferences_user_module_isolation_default_replace_delete(self):
        store=ReportPreferences(self.root,'one');prefs=dict(fields=['title','notes'],sort='title',paths=False,scope='all')
        for slot in range(1,6):store.save('bookinator',slot,str(slot),prefs,default=slot==1)
        with self.assertRaises(ValueError):store.save('bookinator',6,'six',prefs)
        self.assertEqual(len(store.load('bookinator')),5)
        store.save('bookinator',5,'Default',prefs,True)
        values=store.load('bookinator');self.assertFalse(values[1]['default']);self.assertTrue(values[5]['default'])
        self.assertEqual(ReportPreferences(self.root,'two').load('bookinator'),{})
        self.assertEqual(store.load('movieinator'),{})
        store.delete('bookinator',5);self.assertEqual(len(store.load('bookinator')),4)
        with self.assertRaises(ValueError):store.save('bookinator',5,'bad',dict(prefs,fields=[]))
        self.assertEqual(len(store.load('bookinator')),4)
    def test_html_field_exclusion_sort_and_escaping(self):
        records=[dict(title='Zebra',notes='<script>secret</script>',attachments=[dict(path='/private/location/book.pdf')],editions=[dict(notes='nested secret',label='Blu-ray')]),dict(title='Alpha')]
        prefs=dict(fields=['title','attachments','editions'],sort='title',scope='all',paths=False)
        html=render('movieinator',records,prefs)
        self.assertLess(html.index('<h2>Alpha'),html.index('<h2>Zebra'))
        self.assertNotIn('secret',html);self.assertNotIn('/private/',html);self.assertIn('book.pdf',html)
        html=render('movieinator',records,dict(prefs,fields=['notes'],sort='current'))
        self.assertIn('&lt;script&gt;',html);self.assertNotIn('<script>',html);self.assertNotIn('Zebra',html)
    def test_central_identity_uses_user_not_device_or_profile(self):
        store=HubStore(self.root/'Hub.db');store.initialize();state=store.load()
        hub=SimpleNamespace(store=store,state=state);user=owner_id(hub)
        with closing(store.connect()) as db,db:
            db.execute('INSERT INTO profiles VALUES(?,?,?)',('another-profile',user,'Other profile'))
        hub.state=dict(state,profile_id='another-profile',device_id='different-device')
        self.assertEqual(owner_id(hub),user)
    def test_preference_transactions_preserve_other_windows(self):
        a=ReportPreferences(self.root,'user');b=ReportPreferences(self.root,'user')
        value=dict(fields=['title'],scope='view')
        a.save('musicinator',1,'First',value,True);b.save('musicinator',2,'Second',value,True)
        a.save('movieinator',1,'Movie',value,True)
        saved=a.load('musicinator');self.assertEqual(len(saved),2);self.assertTrue(saved[2]['default']);self.assertFalse(saved[1]['default'])
        self.assertTrue(b.load('movieinator')[1]['default'])

    def test_book_enrichment_reads_metadata_and_checks_identity(self):
        from mediainator.reports import enrich_books
        library=self.root/'library';library.mkdir();path=library/'metadata.db'
        with closing(sqlite3.connect(path)) as db,db:
            db.executescript("CREATE TABLE books(id,uuid,pubdate,series_index);CREATE TABLE comments(book,text);CREATE TABLE identifiers(book,type,val);CREATE TABLE publishers(id,name);CREATE TABLE books_publishers_link(book,publisher);CREATE TABLE languages(id,lang_code);CREATE TABLE books_languages_link(book,lang_code);")
            db.execute('INSERT INTO books VALUES(1,?,?,?)',('uuid','2020-01-01',2))
            db.execute('INSERT INTO comments VALUES(1,?)',('<p>A description</p>',))
            db.execute("INSERT INTO identifiers VALUES(1,'isbn','123')")
        original=path.read_bytes();record=dict(id='library:1',uuid='uuid',title='Book',series='Series')
        enrich_books([record],library);self.assertEqual(record['description'],'A description');self.assertEqual(record['identifiers'],{'isbn':'123'})
        self.assertEqual(path.read_bytes(),original)
        with self.assertRaises(ValueError):enrich_books([dict(record,uuid='changed')],library)

    def test_rtf_save_unicode_escaping_and_whole_report_clipboard(self):
        from mediainator.report_rtf import document_rtf,rtf_text
        from PyQt6.QtGui import QTextCursor
        viewer=ReportViewer('<h1>Résumé 漢 😀</h1><p><b>Bold</b> {braces} &#92; path</p><ul><li>First</li><li>Second</li></ul>')
        self.addCleanup(viewer.deleteLater)
        buttons={b.text() for b in viewer.findChildren(QPushButton)}
        self.assertTrue({'Save as RTF…','Save as HTML…','Copy to Clipboard','Print…'}<=buttons)
        rtf=document_rtf(viewer.browser.document())
        self.assertTrue(rtf.startswith(r'{\rtf1'))
        self.assertIn(r'\u233?',rtf);self.assertIn(r'\u28450?',rtf)
        self.assertIn(r'\u-10179?\u-8704?',rtf)
        self.assertIn(r'\{braces\}',rtf);self.assertIn(r'\b ',rtf)
        self.assertEqual(rtf_text('a\\b{c}'),r'a\\b\{c\}')
        target=self.root/'report.rtf'
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(target),'RTF')):viewer.save_rtf()
        self.assertEqual(target.read_text(),rtf)
        cursor=viewer.browser.textCursor();cursor.movePosition(QTextCursor.MoveOperation.Start)
        cursor.movePosition(QTextCursor.MoveOperation.NextCharacter,QTextCursor.MoveMode.KeepAnchor)
        viewer.browser.setTextCursor(cursor);viewer.copy_report()
        mime=QApplication.clipboard().mimeData()
        self.assertEqual(mime.text(),viewer.browser.toPlainText());self.assertIn('Second',mime.text())
        self.assertEqual(mime.html(),viewer.html);self.assertEqual(bytes(mime.data('text/rtf')),rtf.encode('ascii'))
        QApplication.clipboard().clear()

    def test_export_cancellation_and_failure_leave_existing_file_intact(self):
        viewer=ReportViewer('<p>Report</p>');self.addCleanup(viewer.deleteLater)
        with patch.object(QFileDialog,'getSaveFileName',return_value=('','')):viewer.save_rtf()
        path=self.root/'existing.rtf';path.write_text('original')
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),'RTF')),patch('mediainator.report_ui.os.replace',side_effect=OSError('disk error')):viewer.save_rtf()
        self.assertEqual(path.read_text(),'original');self.assertIn('not saved',viewer.status.text())
        self.assertFalse(list(self.root.glob('.report-*')))

    def test_print_document_to_pdf(self):
        from PyQt6.QtPrintSupport import QPrinter
        html=render('paperinator',[dict(title='Research',abstract='Abstract')],dict(fields=['title','abstract']))
        viewer=ReportViewer(html);printer=QPrinter();printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        path=self.root/'report.pdf';printer.setOutputFileName(str(path));viewer.browser.document().print(printer)
        self.assertTrue(path.read_bytes().startswith(b'%PDF'));viewer.deleteLater()

    def test_every_module_has_reports_and_snapshot_and_html(self):
        state=defaults();state['bookinator_open']=False
        hub=Hub(SettingsStore(self.root/'settings.json'),state,app_data=self.root/'data')
        hub.workspaces.timer.stop();self.addCleanup(hub.deleteLater)
        for module in MODULES:
            with self.subTest(module=module.id):
                launch_module(module.id,hub);panel=getattr(hub,module.id)
                self.assertIsNotNone(panel.findChild(QAction if module.id in REPORT_MENU_MODULES else QPushButton,'generate_report'))
                records,scopes=snapshot(panel,module.id)
                self.assertIn('all',scopes)
                html=render(module.id,list(records.values()),dict(fields=['title','notes','attachments'],scope='all'))
                self.assertIn(module.name,html)
                dialog=ReportDialog(panel,module.id,hub);self.assertEqual(dialog.slots.count(),5);dialog.reject();dialog.deleteLater()
        for panel in hub.collections.values():panel.shutdown()
    def test_dialog_default_generation_and_save_exact_html(self):
        state=defaults();state['bookinator_open']=False
        hub=Hub(SettingsStore(self.root/'settings.json'),state,app_data=self.root/'data');hub.workspaces.timer.stop();self.addCleanup(hub.deleteLater)
        hub.open_books();panel=hub.bookinator
        prefs=ReportPreferences(self.root,state['profile_id']);prefs.save('bookinator',2,'Titles',dict(fields=['title'],scope='all',sort='title',paths=False),True)
        dialog=ReportDialog(panel,'bookinator',hub);self.assertEqual(dialog.slots.currentData(),2);self.assertEqual(dialog.values()['fields'],['title'])
        dialog.generate();end=time.monotonic()+5
        while dialog.worker and time.monotonic()<end:APP.processEvents();time.sleep(.01)
        self.assertIsNone(dialog.worker);self.assertTrue(hasattr(dialog,'viewer'),dialog.status.text())
        target=self.root/'report.html'
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(target),'HTML')):dialog.viewer.save()
        self.assertEqual(target.read_text(),dialog.viewer.html)
        dialog.viewer.close();dialog.reject();dialog.deleteLater()


if __name__=='__main__':unittest.main()
