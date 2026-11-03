"""Add five runnable cases per document operation and five export presets per module.
Run only against a newly generated lab, before registering its reset baseline.
"""
from pathlib import Path
import sys,json,shutil,sqlite3
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage,QPainter,QColor,QFont,QPdfWriter
from mediainator.document_core import OPERATIONS,DocumentJobs,office_text,convert
from mediainator.reports import ReportPreferences
from mediainator.modules import MODULES
from mediainator.hub_store import HubStore
from sample_dialog_cases import create


def make_pdf(path,index,image,scan=False):
    writer=QPdfWriter(str(path));writer.setResolution(96);painter=QPainter(writer)
    for page in range(1,2 if scan else 6):
        if page>1:writer.newPage()
        if scan:painter.drawImage(20,20,image.scaledToWidth(700))
        else:
            painter.setFont(QFont('DejaVu Sans',16));painter.drawText(30,60,f'Document test {index}, page {page}')
            painter.setFont(QFont('DejaVu Sans Mono',12))
            painter.drawText(30,110,'Item           Quantity        Price')
            painter.drawText(30,140,'Apples         5               12.50')
            painter.drawText(30,170,'Books          3               24.00')
            painter.drawImage(30,220,image.scaledToWidth(600))
    painter.end()


def extend(root):
    from extend_organize_lab import extend as extend_organize
    extend_organize(root)
    from create_thumbnail_cases import create as create_thumbnails
    create_thumbnails(root)
    from create_online_metadata_cases import create as create_metadata_cases
    create_metadata_cases(root)
    root=Path(root).resolve();lab=json.loads((root/'lab.json').read_text());profile=lab['profile_id']
    target=root/'document-interactions'
    if target.exists() or root.with_name(root.name+'.baseline').exists():raise ValueError('Use a fresh, unregistered lab; existing interactions/baselines are never overwritten.')
    target.mkdir();master=target/'sources';master.mkdir();dest=target/'prepared-outputs';dest.mkdir()
    store=DocumentJobs(root/'databases/Collections/documentinator/profiles'/profile/'DocumentJobs.sqlite')
    app=QApplication.instance() or QApplication([])
    for i in range(1,6):
        case=master/f'Case {i}';case.mkdir()
        image=QImage(1600,500,QImage.Format.Format_RGB32);image.fill(QColor('white'));painter=QPainter(image);painter.setPen(QColor('black'));painter.setFont(QFont('DejaVu Sans',28))
        lines=[f'OCR sample {i}. Five apples and three books.',f'Guten Morgen. Grüße aus Deutschland. Beispiel {i}.','Prüfen Sie Wörter, Zahlen und die Ausgabe.']
        for n,line in enumerate(lines):painter.drawText(50,100+n*100,line)
        painter.end();image.save(str(case/'Scan English German.png'))
        make_pdf(case/'Five page document.pdf',i,image);make_pdf(case/'Scanned document.pdf',i,image,True)
        for kind,ext in [('docx','odt'),('xlsx','ods'),('pptx','odp')]:
            source=case/('Office sample.'+ext);office_text([f'Editable sample {i}\nName      Quantity\nApples    5\nGrüße aus Deutschland'],kind,source)
            work=case/('conversion-'+kind);work.mkdir();convert(source,kind,case,work);shutil.rmtree(work)
        (case/'Notes.txt').write_text(f'Original sample notes {i}. Use for supporting-file selection and unsupported-input errors.\n')
    specs=[];manifest=[]
    for op in OPERATIONS:
        group=target/op;group.mkdir();cases=[]
        for i in range(1,6):
            folder=group/f'Case {i}';folder.mkdir();source=master/f'Case {i}'
            for file in source.iterdir():shutil.copy2(file,folder/file.name)
            inputs=[str(folder/'Five page document.pdf')]
            if op=='Merge PDFs':inputs.append(str(folder/'Scanned document.pdf'))
            elif op=='Office to PDF' or op=='Edit Office working copy':inputs=[str(folder/('Office sample.'+['docx','xlsx','pptx','odt','ods'][i-1]))]
            elif op=='OCR to searchable PDF and text':inputs=[str(folder/('Scanned document.pdf' if i%2 else 'Scan English German.png'))]
            spec=dict(operation=op,inputs=inputs,destination=str(dest),pages={'Reorder pages':'5,3,1,2,4','Delete pages':'2','Extract pages':'2-4','Rotate pages':'2,4'}.get(op,''),angle=90,insert_file=str(folder/'Scanned document.pdf'),insert_after=2,ocr_language='eng+deu',metadata={'Title':f'Test title {i}','Author':f'Sample author {i}','Subject':f'Subject {i}','Keywords':f'sample;case {i}'})
            ident=store.add(spec);specs.append(ident)
            entry=dict(case=i,folder=str(folder),job_id=ident,spec=spec,expected='Success; source files unchanged; new outputs in job folder')
            cases.append(entry);(folder/'case.json').write_text(json.dumps(entry,indent=2))
        manifest.append(dict(interaction=op,cases=cases))
    # Five examples for each native editor and OCR language selection.
    for kind in ('docx','xlsx','pptx'):
        cases=[]
        for i in range(1,6):
            spec=dict(operation='Edit Office working copy',inputs=[str(master/f'Case {i}'/('Office sample.'+kind))],destination=str(dest))
            ident=store.add(spec);specs.append(ident);cases.append(dict(case=i,job_id=ident,spec=spec))
        manifest.append(dict(interaction='Edit in '+{'docx':'Writer','xlsx':'Calc','pptx':'Impress'}[kind],cases=cases))
    for lang in ('eng','deu','eng+deu'):
        cases=[]
        for i in range(1,6):
            spec=dict(operation='OCR to searchable PDF and text',inputs=[str(master/f'Case {i}'/'Scan English German.png')],destination=str(dest),ocr_language=lang)
            ident=store.add(spec);specs.append(ident);cases.append(dict(case=i,job_id=ident,spec=spec))
        manifest.append(dict(interaction='OCR language '+lang,cases=cases))
    print(f'Processing {len(specs)} prepared successful jobs without opening Office windows…',flush=True)
    store.run(specs)
    failures=[j for j in store.rows() if j['status']!='Success']
    if failures:raise ValueError(json.dumps(failures,indent=2))
    # Record real missing-input failures, then supply the files so Retry is runnable.
    retry=target/'Retry failed jobs';retry.mkdir();failed=[];cases=[]
    for i in range(1,6):
        folder=retry/f'Case {i}';folder.mkdir();path=folder/'Repaired input.pdf'
        spec=dict(operation='Extract text',inputs=[str(path)],destination=str(root/'exports/documentinator'/f'Case {i}'))
        ident=store.add(spec);failed.append(ident);cases.append(dict(case=i,job_id=ident,spec=spec))
    store.run(failed)
    for case in cases:shutil.copy2(master/f"Case {case['case']}"/'Five page document.pdf',case['spec']['inputs'][0])
    manifest.append(dict(interaction='Retry failed jobs / error log',cases=cases,note='These jobs failed with missing inputs. Inputs are now supplied; Retry should succeed and preserve the failed history.'))
    with closing(store.connect()) as db,db:
        db.execute('CREATE TABLE IF NOT EXISTS document_workspace(id INTEGER PRIMARY KEY,value TEXT)')
        workspace=dict(inputs=[str(master/f'Case {i}'/'Scanned document.pdf') for i in range(1,6)],operation='OCR to searchable PDF and text',destination=str(root/'exports/documentinator/Case 1'),ocr_language='eng+deu')
        db.execute('INSERT OR REPLACE INTO document_workspace VALUES(1,?)',(json.dumps(workspace),))
    cfg=root/'profile/config/Media-inator/Media-inator';hub=HubStore(cfg/'Hub.db')
    with closing(hub.connect()) as db:user=db.execute('SELECT user_id FROM profiles WHERE id=?',(profile,)).fetchone()[0]
    for module in MODULES:
        prefs=ReportPreferences(cfg,user,'export')
        fields=['title','status','operation','outputs'] if module.id=='documentinator' else ['title','attachments']
        for slot,scope in enumerate(('all','view','selected','all','view'),1):prefs.save(module.id,slot,f'Export case {slot} — {scope}',dict(fields=fields,scope=scope,sort='title' if slot%2 else 'current',paths=slot==4),slot==1)
    prefs=ReportPreferences(cfg,user)
    for slot,scope in enumerate(('all','view','selected','all','view'),1):prefs.save('documentinator',slot,f'Document job report {slot}',dict(fields=['title','status','operation','outputs','error'],scope=scope,sort='title',paths=slot==4),slot==1)
    (root/'interaction-cases.json').write_text(json.dumps(manifest,indent=2))
    create(root,Path(__file__).resolve().parents[1])
    lines=['# Document-inator: five cases per interaction','', 'Open document-interactions. Every operation has Case 1–5 folders containing five-page PDFs, scanned PDF/images, native Office documents and case.json with exact settings. No Office windows were opened while preparing this lab.','', 'The workspace initially contains five scanned PDFs. Existing history includes five successful examples per operation, five copies for each native editor, five examples per OCR language, and five failed jobs whose inputs have now been repaired for Retry.','', 'Use Actions to process, Tools for PDF metadata, job report/export and error logs. Open working-copy outputs in LibreOffice; save there. Reset Sample Lab restores all prepared fixtures and jobs.','']
    for entry in manifest:lines.extend(['## '+entry['interaction'],'']+[f"- [ ] Case {c['case']}: job {c['job_id']}" for c in entry['cases']]+[''])
    (root/'DOCUMENT INTERACTIONS.md').write_text('\n'.join(lines))
    with (root/'START HERE.md').open('a') as stream:stream.write('\n## Updated interactions — 2026-10-09\n\nSee DOCUMENT INTERACTIONS.md for document/OCR/native Office cases and DIALOG TEST CASES.md for all current dialogs. All modules now have five catalog-export configurations as well as five report preferences. Catalogs and data from the previous lab remain in its original folder.\n')
    lab['created']='2026-10-09';lab['document_jobs']=len(store.rows());lab['interaction_groups']=len(manifest);(root/'lab.json').write_text(json.dumps(lab,indent=2))
    print(json.dumps(dict(jobs=len(store.rows()),interaction_groups=len(manifest),scenarios=sum(len(e['cases']) for e in manifest)),indent=2))

if __name__=='__main__':extend(sys.argv[1])
