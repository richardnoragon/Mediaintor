import tempfile, unittest, hashlib, json, uuid, time
from pathlib import Path
from unittest.mock import patch
from pypdf import PdfWriter,PdfReader
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from mediainator.document_core import process_job,DocumentJobs,pages,office_text

def pdf(path,count=3):
    writer=PdfWriter()
    for i in range(count):
        page=writer.add_blank_page(width=300+i,height=400)
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
        stream=DecodedStreamObject();stream.set_data(f'BT /F1 12 Tf 20 300 Td (Sample page {i+1}) Tj 0 -30 Td (Name       Quantity) Tj 0 -20 Td (Apples     5) Tj ET'.encode());page[NameObject('/Contents')]=writer._add_object(stream)
    writer.write(path)

class DocumentCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.source=self.root/'source.pdf';pdf(self.source);self.digest=hashlib.sha256(self.source.read_bytes()).digest()
    def job(self,operation,**kwargs):
        return process_job(str(uuid.uuid4()),dict(operation=operation,inputs=[str(self.source)],destination=str(self.root/'output'),**kwargs))
    def tearDown(self):self.assertEqual(hashlib.sha256(self.source.read_bytes()).digest(),self.digest)
    def test_page_operations(self):
        self.assertEqual(len(self.job('Split PDF')),3)
        out=self.job('Reorder pages',pages='3,1,2');self.assertEqual([int(p.mediabox.width) for p in PdfReader(out[0]).pages],[302,300,301])
        self.assertEqual(len(PdfReader(self.job('Delete pages',pages='2')[0]).pages),2)
        self.assertEqual(len(PdfReader(self.job('Extract pages',pages='2-3')[0]).pages),2)
        reader=PdfReader(self.job('Rotate pages',pages='2',angle=90)[0]);self.assertEqual([p.rotation for p in reader.pages],[0,90,0])
        self.assertEqual(len(PdfReader(self.job('Insert pages',insert_file=str(self.source),insert_after=1)[0]).pages),6)
        self.assertEqual(PdfReader(self.job('Edit PDF metadata',metadata={'Title':'Edited copy'})[0]).metadata.title,'Edited copy')
    def test_merge_and_invalid_ranges(self):
        outputs=process_job(str(uuid.uuid4()),dict(operation='Merge PDFs',inputs=[str(self.source)]*2,destination=str(self.root/'output')))
        self.assertEqual(len(PdfReader(outputs[0]).pages),6)
        for value in ('0','9','word'):
            with self.assertRaises(ValueError):pages(value,3)
        with self.assertRaises(ValueError):self.job('Reorder pages',pages='1,1,2')
        with self.assertRaises(ValueError):self.job('Delete pages',pages='1-3')
    def test_extract_and_output_collision(self):
        self.assertIn('Sample page',Path(self.job('Extract text')[0]).read_text())
        self.assertIn('Apples',Path(self.job('Extract tables (text layout)')[0]).read_text())
        ident=str(uuid.uuid4());spec=dict(operation='Extract text',inputs=[str(self.source)],destination=str(self.root/'output'))
        first=process_job(ident,spec)
        with self.assertRaises(ValueError):process_job(ident,spec)
        self.assertTrue(Path(first[0]).is_file())
    def test_batch_continues_retry_and_restart_history(self):
        store=DocumentJobs(self.root/'jobs.sqlite')
        base=dict(operation='Extract text',destination=str(self.root/'output'))
        bad=store.add(dict(base,inputs=[str(self.root/'missing.pdf')]))
        good=store.add(dict(base,inputs=[str(self.source)]));store.run([bad,good])
        rows={r['id']:r for r in DocumentJobs(store.path).rows()};self.assertEqual(rows[bad]['status'],'Failed');self.assertEqual(rows[good]['status'],'Success')
        retry=store.add(dict(base,inputs=[str(self.source)]),bad);store.run([retry]);self.assertEqual(store.rows()[0]['retry_of'],bad)
        queued=store.add(dict(base,inputs=[str(self.source)]));store.recover();self.assertEqual(store.rows()[0]['status'],'Interrupted')
    def test_embedded_images_and_encrypted_pdf(self):
        from pypdf.generic import NumberObject
        writer=PdfWriter();page=writer.add_blank_page(width=300,height=400)
        image=DecodedStreamObject();image.set_data(bytes([255,0,0])*4)
        for key,value in {'/Type':NameObject('/XObject'),'/Subtype':NameObject('/Image'),'/Width':NumberObject(2),'/Height':NumberObject(2),'/ColorSpace':NameObject('/DeviceRGB'),'/BitsPerComponent':NumberObject(8)}.items():image[NameObject(key)]=value
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/XObject'):DictionaryObject({NameObject('/Im0'):writer._add_object(image)})})
        content=DecodedStreamObject();content.set_data(b'q 100 0 0 100 20 20 cm /Im0 Do Q');page[NameObject('/Contents')]=writer._add_object(content)
        source=self.root/'image.pdf';writer.write(source)
        spec=dict(operation='Extract images',inputs=[str(source)],destination=str(self.root/'output'))
        outputs=process_job(str(uuid.uuid4()),spec);self.assertTrue(outputs);self.assertTrue(all(Path(p).stat().st_size for p in outputs))
        writer.encrypt('password');encrypted=self.root/'locked.pdf';writer.write(encrypted)
        with self.assertRaisesRegex(ValueError,'Encrypted'):process_job(str(uuid.uuid4()),dict(spec,inputs=[str(encrypted)]))

    def test_ocr_searchable_pdf_and_text(self):
        outputs=self.job('OCR to searchable PDF and text',ocr_language='eng+deu')
        text=next(Path(path) for path in outputs if path.endswith('.txt'))
        searchable=next(path for path in outputs if path.endswith('.pdf'))
        self.assertIn('Sample page',text.read_text())
        reader=PdfReader(searchable);self.assertEqual(len(reader.pages),3)
        self.assertIn('Sample',reader.pages[0].extract_text())
        with self.assertRaisesRegex(ValueError,'not installed'):self.job('OCR to searchable PDF and text',ocr_language='not_a_real_language')

    def test_office_working_copy_preserves_original(self):
        source=self.root/'editable.odt';office_text(['Original text'],'docx',source)
        before=source.read_bytes()
        outputs=process_job(str(uuid.uuid4()),dict(operation='Edit Office working copy',inputs=[str(source)],destination=str(self.root/'output')))
        self.assertEqual(Path(outputs[0]).read_bytes(),before)
        Path(outputs[0]).write_bytes(b'Changed working copy')
        self.assertEqual(source.read_bytes(),before)

    def test_office_conversions(self):
        for kind,ext in [('docx','odt'),('xlsx','ods'),('pptx','odp')]:
            outputs=self.job({'docx':'PDF to DOCX (text only)','xlsx':'PDF to XLSX (text rows)','pptx':'PDF to PPTX (text slides)'}[kind])
            self.assertEqual(Path(outputs[0]).suffix,'.'+kind)
            converted=process_job(str(uuid.uuid4()),dict(operation='Office to PDF',inputs=outputs,destination=str(self.root/'output')))
            reader=PdfReader(converted[0]);self.assertGreater(len(reader.pages),0)
            self.assertIn('Sample page',' '.join(page.extract_text() or '' for page in reader.pages))

class DocumentUITests(unittest.TestCase):
    def test_workspace_menus_and_legacy_preservation(self):
        from PyQt6.QtWidgets import QApplication,QMessageBox
        from mediainator.window import Hub
        from mediainator.settings import SettingsStore
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);settings=SettingsStore(root/'settings.json');state=settings.load();state['bookinator_open']=False
            from mediainator.collection_store import CollectionStore
            legacy=CollectionStore(root/'Collections'/'documentinator'/'profiles'/state['profile_id'],'documentinator',state['profile_id']);legacy.initialize();legacy.save({'title':'Preserved catalog'})
            original=legacy.path.read_bytes()
            hub=Hub(settings,state,host_module='documentinator',collection_library=root/'Collections');panel=hub.open_collection('documentinator')
            self.assertEqual(panel.store.path.name,'DocumentJobs.sqlite');self.assertFalse(hasattr(panel,'add_item'));self.assertEqual(legacy.path.read_bytes(),original)
            _,tools,actions=hub.module_menus['documentinator'];self.assertIn('Process files',[a.text() for a in actions.actions()]);self.assertIn('PDF metadata settings…',[a.text() for a in tools.actions()])
            panel.inputs.addItem(str(root/'input.pdf'));panel.destination.setText(str(root/'output'));self.assertTrue(panel.review_close())
            panel.future=object()
            with patch('mediainator.document_ui.QMessageBox.information'):self.assertFalse(panel.review_close())
            panel.future=None
            pdf(root/'input.pdf');panel.inputs.addItem(str(root/'missing.pdf'));panel.operation.setCurrentText('Extract text')
            with patch('mediainator.document_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):panel.start()
            deadline=time.monotonic()+15
            while panel.busy() and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
            self.assertFalse(panel.busy());self.assertEqual(sorted(j['status'] for j in panel.store.rows()),['Failed','Success'])
            self.assertIn('1 successful',panel.note.text());self.assertIn('1 failed',panel.note.text())
            self.assertEqual(legacy.path.read_bytes(),original)
            source=root/'editable.odt';office_text(['Editable text'],'docx',source)
            panel.inputs.clear();panel.inputs.addItem(str(source));panel.operation.setCurrentText('Edit Office working copy')
            with patch.object(panel,'launch_office') as launch,patch('mediainator.document_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):
                panel.start();deadline=time.monotonic()+15
                while panel.busy() and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
                launch.assert_called_once();copy=Path(launch.call_args.args[0]);self.assertNotEqual(copy,source);self.assertEqual(copy.read_bytes(),source.read_bytes())
            with patch('mediainator.document_ui.subprocess.Popen') as process:
                panel.launch_office(copy);self.assertEqual(process.call_args.args[0][1],'--writer');self.assertEqual(process.call_args.args[0][2],str(copy.resolve()))
            panel.open_report();panel.report_dialog.close();panel.open_export();panel.export_dialog.close();hub.close()
