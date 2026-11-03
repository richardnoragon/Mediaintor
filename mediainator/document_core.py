"""Document jobs and processing. Originals are read-only; outputs are isolated per job."""
from pathlib import Path
import json, sqlite3, uuid, subprocess, sys, tempfile, os, shutil, re, csv, zipfile, signal
from datetime import datetime, timezone
from contextlib import closing

OPERATIONS = ('Merge PDFs','Split PDF','Rotate pages','Reorder pages','Insert pages','Delete pages','Extract pages',
              'Office to PDF','PDF to DOCX (text only)','PDF to XLSX (text rows)','PDF to PPTX (text slides)',
              'Extract text','Extract images','Extract tables (text layout)','Edit PDF metadata',
              'OCR to searchable PDF and text','Edit Office working copy')

class DocumentJobs:
    def __init__(self,path):self.path=Path(path)
    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path,timeout=5)
        db.execute('CREATE TABLE IF NOT EXISTS document_jobs(id TEXT PRIMARY KEY,created TEXT,spec TEXT,status TEXT,outputs TEXT,error TEXT,retry_of TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS document_identity(id TEXT)')
        if not db.execute('SELECT id FROM document_identity').fetchone():db.execute('INSERT INTO document_identity VALUES(?)',(str(uuid.uuid4()),))
        db.commit();return db
    def catalog_uuid(self):
        with closing(self.connect()) as db:return db.execute('SELECT id FROM document_identity').fetchone()[0]
    def recover(self):
        with closing(self.connect()) as db,db:
            db.execute("UPDATE document_jobs SET status='Interrupted',error='Application stopped before completion. Inspect the job output folder before retrying.' WHERE status IN ('Queued','Running')")
    def add(self,spec,retry_of=''):
        ident=str(uuid.uuid4())
        with closing(self.connect()) as db,db:db.execute('INSERT INTO document_jobs VALUES(?,?,?,?,?,?,?)',(ident,datetime.now(timezone.utc).isoformat(),json.dumps(spec),'Queued','[]','',retry_of))
        return ident
    def update(self,ident,status,outputs=(),error=''):
        with closing(self.connect()) as db,db:db.execute('UPDATE document_jobs SET status=?,outputs=?,error=? WHERE id=?',(status,json.dumps(list(outputs)),error,ident))
    def rows(self):
        with closing(self.connect()) as db:
            return [dict(id=r[0],created=r[1],spec=json.loads(r[2]),status=r[3],outputs=json.loads(r[4]),error=r[5],retry_of=r[6]) for r in db.execute('SELECT * FROM document_jobs ORDER BY created DESC')]
    def run(self,ids):
        jobs={j['id']:j for j in self.rows()}
        for ident in ids:
            spec=jobs[ident]['spec'];self.update(ident,'Running')
            try:
                worker=subprocess.Popen([sys.executable,'-m','mediainator.document_worker'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                try:stdout,stderr=worker.communicate(json.dumps(dict(id=ident,spec=spec)),timeout=240)
                except subprocess.TimeoutExpired:
                    worker.terminate()
                    try:worker.communicate(timeout=5)
                    except subprocess.TimeoutExpired:worker.kill();worker.communicate()
                    raise ValueError('Document processing timed out after 240 seconds.')
                if worker.returncode:raise ValueError(stderr.strip()[-4000:] or stdout.strip()[-4000:] or 'Document worker failed.')
                outputs=json.loads(stdout);self.update(ident,'Success',outputs)
            except Exception as exc:self.update(ident,'Failed',error=str(exc))
        return self.rows()


def pages(value,count):
    if not value.strip():return list(range(count))
    result=[]
    for part in value.split(','):
        match=re.fullmatch(r'\s*(\d+)(?:\s*-\s*(\d+))?\s*',part)
        if not match:raise ValueError('Pages must be numbers/ranges such as 1,3-5,2.')
        first=int(match[1]);last=int(match[2] or first)
        if min(first,last)<1 or max(first,last)>count:raise ValueError(f'Page range must be within 1–{count}.')
        result.extend(range(first-1,last,1) if last>=first else range(first-1,last-2,-1))
    return result


def command(args,timeout=120):
    if not shutil.which(args[0]):raise ValueError('Required tool is not installed: '+args[0])
    process=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    try:stdout,stderr=process.communicate(timeout=timeout)
    except BaseException:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        process.communicate();raise
    if process.returncode:raise ValueError((stderr or stdout or 'Command failed')[-3000:])
    return stdout


def convert(source,extension,output,work):
    profile=work/'lo-profile'
    command(['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to',extension,'--outdir',str(output),str(source)])
    expected=output/(source.stem+'.'+extension)
    if not expected.is_file() or not expected.stat().st_size:raise ValueError('LibreOffice did not produce the requested format. This conversion may not be supported.')


def office_text(texts,kind,path):
    """Create minimal OpenDocument content for explicit text-only PDF reconstruction."""
    from xml.sax.saxutils import escape
    namespaces='xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0"'
    para=lambda text:'<text:p>'+escape(text)+'</text:p>'
    if kind=='docx':body='<office:text>'+''.join(para(line) for text in texts for line in text.splitlines())+'</office:text>';mime='text'
    elif kind=='xlsx':
        rows=''.join('<table:table-row>'+''.join('<table:table-cell office:value-type="string">'+para(cell)+'</table:table-cell>' for cell in re.split(r'\s{2,}|\t',line.strip()))+'</table:table-row>' for text in texts for line in text.splitlines() if line.strip())
        body='<office:spreadsheet><table:table table:name="Extracted text">'+rows+'</table:table></office:spreadsheet>';mime='spreadsheet'
    else:
        body='<office:presentation>'+''.join(f'<draw:page draw:name="Page {i+1}"><draw:frame svg:x="1cm" svg:y="1cm" svg:width="25cm" svg:height="18cm"><draw:text-box>'+''.join(para(line) for line in text.splitlines())+'</draw:text-box></draw:frame></draw:page>' for i,text in enumerate(texts))+'</office:presentation>';mime='presentation'
    mimetype='application/vnd.oasis.opendocument.'+mime
    with zipfile.ZipFile(path,'w') as archive:
        archive.writestr('mimetype',mimetype)
        archive.writestr('content.xml','<?xml version="1.0" encoding="UTF-8"?><office:document-content '+namespaces+' office:version="1.2"><office:body>'+body+'</office:body></office:document-content>')
        archive.writestr('META-INF/manifest.xml','<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+mimetype+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>')


def ocr_document(source,result,work,language='eng'):
    from pypdf import PdfReader,PdfWriter
    if not re.fullmatch(r'[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*',language):raise ValueError('Invalid OCR language code.')
    data=Path.home()/'.local/share/mediainator-ocr/tessdata'
    data_args=['--tessdata-dir',str(data)] if all((data/(code+'.traineddata')).is_file() for code in language.split('+')) else []
    installed=set(command(['tesseract',*data_args,'--list-langs']).splitlines()[1:])
    missing=set(language.split('+'))-installed
    if missing:raise ValueError('OCR language data is not installed: '+', '.join(sorted(missing)))
    if source.suffix.lower()=='.pdf':
        reader=PdfReader(source)
        if reader.is_encrypted:raise ValueError('Encrypted PDFs require an unlocked input copy.')
        count=len(reader.pages)
    elif source.suffix.lower() in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp'):count=1
    else:raise ValueError('OCR accepts PDF, PNG, JPEG, TIFF or BMP files.')
    writer=PdfWriter();texts=[]
    for number in range(1,count+1):
        image=source
        if source.suffix.lower()=='.pdf':
            prefix=work/'ocr-page'
            command(['pdftoppm','-f',str(number),'-l',str(number),'-r','200','-png','-singlefile',str(source),str(prefix)])
            image=prefix.with_suffix('.png')
        base=work/'recognized'
        command(['tesseract',str(image),str(base),'-l',language,*data_args,'pdf','txt'])
        writer.append(str(base.with_suffix('.pdf')),import_outline=False)
        texts.append(base.with_suffix('.txt').read_text(encoding='utf-8'))
    if not any(text.strip() for text in texts):raise ValueError('OCR found no readable text. Check scan quality, orientation and language.')
    writer.write(result/(source.stem+'_ocr.pdf'))
    (result/(source.stem+'_ocr.txt')).write_text('\n\f\n'.join(texts),encoding='utf-8')


def process_job(ident,spec):
    from pypdf import PdfReader,PdfWriter
    op=spec['operation']
    if op not in OPERATIONS:raise ValueError('Unknown document operation.')
    inputs=[Path(p).expanduser().resolve() for p in spec['inputs']]
    if not inputs or any(not p.is_file() for p in inputs):raise ValueError('An input file is missing or unavailable.')
    output=Path(spec['destination']).expanduser().resolve();output.mkdir(parents=True,exist_ok=True)
    final=output/('document-job-'+str(uuid.UUID(ident)))
    if final.exists():raise ValueError('Job output already exists; it will not be overwritten.')
    with tempfile.TemporaryDirectory(prefix='.document-work-',dir=output) as temporary:
        work=Path(temporary);result=work/'result';result.mkdir()
        def read(path):
            reader=PdfReader(path)
            if reader.is_encrypted:raise ValueError('Encrypted PDFs are not supported; provide an unlocked copy.')
            return reader
        def save(writer,name):
            if not len(writer.pages):raise ValueError('Operation would create an empty PDF.')
            with (result/name).open('xb') as stream:writer.write(stream)
        if op=='Edit Office working copy':
            if inputs[0].suffix.lower() not in ('.doc','.docx','.odt','.rtf','.xls','.xlsx','.ods','.ppt','.pptx','.odp'):raise ValueError('Native editing requires an Office file. Convert PDFs first.')
            target=result/inputs[0].name;shutil.copy2(inputs[0],target);target.chmod(target.stat().st_mode|0o200)
            import hashlib
            with inputs[0].open('rb') as original,target.open('rb') as copied:
                if hashlib.file_digest(original,'sha256').digest()!=hashlib.file_digest(copied,'sha256').digest():raise ValueError('Source changed while preparing the working copy. Retry.')
        elif op=='OCR to searchable PDF and text':
            ocr_document(inputs[0],result,work,spec.get('ocr_language','eng'))
        elif op=='Office to PDF':
            if inputs[0].suffix.lower() not in ('.doc','.docx','.odt','.rtf','.xls','.xlsx','.ods','.ppt','.pptx','.odp'):raise ValueError('Choose a supported Office document.')
            convert(inputs[0],'pdf',result,work)
        elif op=='Extract images':
            read(inputs[0]);command(['pdfimages','-all',str(inputs[0]),str(result/'image')])
            if not list(result.iterdir()):raise ValueError('No embedded images found.')
        else:
            reader=read(inputs[0]);selected=pages(spec.get('pages',''),len(reader.pages))
            if op.startswith('PDF to ') or op in ('Extract text','Extract tables (text layout)'):
                text=command(['pdftotext','-layout',str(inputs[0]),'-'])
                if not text.strip():raise ValueError('No extractable text found. Run OCR to searchable PDF and text first, then use that PDF as input.')
                if op=='Extract text':(result/'text.txt').write_text(text,encoding='utf-8')
                elif op=='Extract tables (text layout)':
                    rows=[re.split(r'\s{2,}|\t',line.strip()) for line in text.splitlines() if line.strip()]
                    rows=[r for r in rows if len(r)>1]
                    if not rows:raise ValueError('No table-like text rows detected. Scanned or complex tables are not supported.')
                    with (result/'tables.csv').open('w',newline='',encoding='utf-8') as stream:csv.writer(stream).writerows(rows)
                else:
                    kind={'PDF to DOCX (text only)':'docx','PDF to XLSX (text rows)':'xlsx','PDF to PPTX (text slides)':'pptx'}[op]
                    source=work/('extracted.'+{'docx':'odt','xlsx':'ods','pptx':'odp'}[kind]);office_text(text.split('\f'),kind,source);convert(source,kind,result,work)
            elif op=='Split PDF':
                for index in selected:
                    writer=PdfWriter();writer.add_page(reader.pages[index]);save(writer,f'page-{index+1}.pdf')
            else:
                writer=PdfWriter()
                if op=='Merge PDFs':
                    for source in inputs:writer.append(read(source),import_outline=False)
                elif op=='Insert pages':
                    extra=read(Path(spec.get('insert_file','')).expanduser().resolve());position=int(spec.get('insert_after',0))
                    if not 0<=position<=len(reader.pages):raise ValueError('Insert position must be 0 (before first) through the page count.')
                    for page in reader.pages[:position]:writer.add_page(page)
                    for page in extra.pages:writer.add_page(page)
                    for page in reader.pages[position:]:writer.add_page(page)
                else:
                    if op=='Reorder pages' and sorted(selected)!=list(range(len(reader.pages))):raise ValueError('Reorder must list every page exactly once.')
                    if op=='Delete pages' and not spec.get('pages','').strip():raise ValueError('Specify which pages to delete.')
                    indexes=selected if op in ('Reorder pages','Extract pages') else [i for i in range(len(reader.pages)) if op!='Delete pages' or i not in selected]
                    angle=int(spec.get('angle',90))
                    if angle not in (90,180,270):raise ValueError('Rotation must be 90, 180 or 270 degrees.')
                    for i in indexes:
                        page=writer.add_page(reader.pages[i])
                        if op=='Rotate pages' and i in selected:page.rotate(angle)
                    if reader.metadata:writer.add_metadata({k:str(v) for k,v in reader.metadata.items() if v is not None})
                    if op=='Edit PDF metadata':writer.add_metadata({'/'+k:str(v) for k,v in spec.get('metadata',{}).items() if k in ('Title','Author','Subject','Keywords')})
                save(writer,inputs[0].stem+'_processed.pdf')
        if not any(result.iterdir()):raise ValueError('No output generated.')
        # Unique job directory; never replace an existing output or input.
        result.rename(final)
    return [str(p) for p in sorted(final.iterdir()) if p.is_file()]
