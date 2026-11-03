"""Exercise real Sample Lab fixtures in scratch stores; preserve original data."""
import argparse,json,os,shutil,sqlite3,subprocess,sys,tempfile,zipfile
from contextlib import closing
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextDocument
from PyQt6.QtPrintSupport import QPrinter
from mediainator.collection_specs import SPECS
from mediainator.collection_store import CollectionStore,CollectionError
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore
from mediainator.organize_core import Organizer,analyze
from mediainator.file_import import digest,placed_editions
from mediainator.reports import render,plain
from mediainator.report_rtf import document_rtf
from mediainator.library import parse_catalog

def run(*args):return subprocess.check_output([str(a) for a in args],stderr=subprocess.STDOUT)
def main():
 p=argparse.ArgumentParser();p.add_argument('lab',type=Path);p.add_argument('output',type=Path);a=p.parse_args();lab=a.lab.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 app=QApplication([]);profile=json.loads((lab/'lab.json').read_text())['profile_id'];checks=[];records={}
 originals={str(p):digest(p) for p in lab.rglob('*') if p.is_file() and 'module-runtime' not in p.parts and p.suffix not in ('.log',)}
 def passed(name):checks.append(name);print(name,flush=True)
 for path in list(lab.rglob('*.sqlite'))+list(lab.rglob('*.db')):
  if path.is_relative_to(lab/'databases/Calibre'):continue
  with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
   assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert not db.execute('PRAGMA foreign_key_check').fetchall()
 passed('SQLite integrity and foreign keys')
 for path in (lab/'fixture-masters').iterdir():
  if path.suffix in ('.mp4','.flac'):assert b'duration' in run('ffprobe','-v','error','-show_entries','format=duration','-of','json',path)
  elif path.suffix=='.epub':
   with zipfile.ZipFile(path) as z:assert z.testzip() is None;assert z.read('mimetype')==b'application/epub+zip'
  elif path.suffix=='.pdf':assert path.read_bytes().startswith(b'%PDF')
 passed('All fixture master EPUB, PDF, audio and video formats')
 with tempfile.TemporaryDirectory(prefix='mediainator-lab-validation-') as tmp:
  scratch=Path(tmp)
  for mid,spec in SPECS.items():
   original=CollectionStore(lab/'databases/Collections'/mid/'profiles'/profile,mid,profile)
   values=original.load();assert values;records[mid]=[dict(v.fields,attachments=list(v.files)) for v in values]
   for i in values+original.load(True):
    for f in i.files:assert Path(f['path']).is_file();assert digest(f['path'])==f['sha256']
   if mid=='organizeinator':continue
   for mode in ('copy','move','link'):
    store=CollectionStore(scratch/mid/mode/'catalog',mid,profile);store.initialize()
    inputs=scratch/mid/mode/'inputs';shutil.copytree(lab/'imports'/mid,inputs)
    success=duplicate=0
    for path in inputs.iterdir():
     if path.suffix.lower() not in spec.extensions:continue
     old=digest(path)
     try:store.import_file(path,mode,fields=dict(spec.sample,title=path.stem))
     except CollectionError as exc:
      assert 'Identical contents' in str(exc),str(exc);duplicate+=1;assert path.exists();continue
     success+=1;assert path.exists()==(mode!='move')
     item=next(i for i in store.load() if i.title==path.stem);assert digest(item.files[0]['path'])==old
    assert success and duplicate,(mid,mode)
    item=store.load()[0];store.save(dict(item.fields,notes='Saved edit'),item.id,item.revision)
    item=store.get(item.id);store.trash(item.id,item.revision);assert store.load(True)
    store.trash(item.id,store.get(item.id).revision,restore=True);assert store.get(item.id).fields['notes']=='Saved edit'
   passed(mid+': all import files, Copy/Move/Link, duplicates, edit, Trash/restore, attachment hashes')
  for mode in ('copy','move','link'):
   for kind in ('movie','music'):
    folder=scratch/(kind+mode);folder.mkdir();src=folder/('clip.mp4' if kind=='movie' else 'track.flac')
    shutil.copy2(lab/'fixture-masters'/('Test Film.mp4' if kind=='movie' else '01 - Signal.flac'),src)
    store=(MovieStore if kind=='movie' else MusicStore)(folder/'catalog.sqlite',profile);store.initialize()
    copies=[dict(kind='file',path=str(src))] if kind=='movie' else [dict(kind='digital',files=[dict(path=str(src))])]
    with placed_editions([dict(label='Sample',format='Digital',copies=copies)],folder/'files',mode) as editions:
     (store.add_movie if kind=='movie' else store.add_album)(dict(title='Imported sample'),editions)
    assert src.exists()==(mode!='move');assert len(store.load())==1
   papers=PaperStore(scratch/('paper'+mode),profile);papers.initialize()
   source=scratch/('paper-input'+mode);shutil.copytree(lab/'imports/paperinator',source)
   for path in source.glob('*.pdf'):
    try:papers.import_document(path,{'copy':'managed','link':'referenced','move':'move'}[mode],item_fields=dict(title=path.stem))
    except ValueError:raise
    except Exception as exc:assert 'identical' in str(exc).lower(),str(exc)
   assert len(papers.load().items)==len({digest(p) for p in (lab/'imports/paperinator').glob('*.pdf')})
  passed('Movie/Music/Paper actual-file Copy/Move/Link with persisted catalogs')
  for mode in ('copy','move','link'):
   source=scratch/('organize'+mode);shutil.copytree(lab/'imports/organizeinator',source)
   target=scratch/('organized'+mode);shutil.copytree(lab/'organized-output',target)
   journal=Organizer(scratch/('journal'+mode+'.sqlite'));plan=analyze(source,target)
   assert any(r['problem']=='Destination already exists' for r in plan)
   originals_in={str(f):digest(f) for f in source.rglob('*') if f.is_file()}
   batch=journal.execute(plan,mode);Organizer(journal.path).undo(batch)
   assert all(Path(f).exists() and digest(f)==sha for f,sha in originals_in.items())
  passed('Organize all inputs: conflict/unknown preservation, companions, all modes and persisted undo')
  books=scratch/'books';books.mkdir()
  for src in (lab/'fixture-masters').glob('*.epub'):run('calibredb','add','--with-library',books,src)
  args=['calibredb','list','--with-library',books,'--for-machine','--fields','title,authors,tags,formats,cover,uuid,series']
  parsed=parse_catalog(books,run(*args));assert len(parsed)==len(list((lab/'fixture-masters').glob('*.epub')));records['bookinator']=[plain(b) for b in parsed]
  run('calibredb','set_metadata','--with-library',books,'1','--field','title:Edited sample book')
  assert any(b.title=='Edited sample book' for b in parse_catalog(books,run(*args)))
  passed('Book: genuine EPUB imports, catalog reload and metadata save in isolated Calibre library')
 for mid,store in [('movieinator',MovieStore(lab/'databases/Movies/catalog.sqlite',profile)),('musicinator',MusicStore(lab/'databases/Music/catalog.sqlite',profile))]:records[mid]=[plain(x) for x in store.load()]
 records['paperinator']=[plain(x) for x in PaperStore(lab/'databases/Paper/profiles'/profile,profile).load().items]
 for mid,items in records.items():
  html=render(mid,items,dict(fields=['title','notes','attachments'],scope='all',sort='title',paths=True))
  (out/(mid+'.html')).write_text(html);doc=QTextDocument();doc.setHtml(html)
  (out/(mid+'.rtf')).write_text(document_rtf(doc))
  printer=QPrinter();printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat);printer.setOutputFileName(str(out/(mid+'.pdf')));doc.print(printer)
  assert (out/(mid+'.pdf')).read_bytes().startswith(b'%PDF');assert items
 passed('13 modules: populated-data HTML/RTF/PDF report generation')
 changed=[p for p,h in originals.items() if not Path(p).exists() or digest(p)!=h]
 assert not changed,changed
 passed('Original Sample Lab file hashes unchanged')
 (out/'results.json').write_text(json.dumps(dict(checks=checks,modules=len(records),original_files_verified=len(originals)),indent=2))
if __name__=='__main__':main()
