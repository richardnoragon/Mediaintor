"""Create an isolated, writable manual-testing lab; refuses to overwrite a lab.
Run with system Python (PyQt6), QT_QPA_PLATFORM=offscreen, calibredb and ffmpeg.
"""
import argparse
from contextlib import closing
from html import escape
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor,QImage,QPainter,QPdfWriter
from PyQt6.QtWidgets import QApplication
from mediainator.hub_store import HubStore
from mediainator.settings import defaults
from mediainator.collection_specs import SPECS
from mediainator.collection_store import CollectionStore
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore
from mediainator.book_store import BookStore
from mediainator.organize_core import analyze,Organizer
from mediainator.modules import MODULES
from mediainator.reports import ReportPreferences


def run(*args):
    subprocess.run([str(a) for a in args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)


def image(path,title,color='#256080'):
    canvas=QImage(640,400,QImage.Format.Format_RGB32);canvas.fill(QColor(color))
    p=QPainter(canvas);p.setPen(QColor('white'));font=p.font();font.setPointSize(22);p.setFont(font)
    p.drawText(canvas.rect().adjusted(25,25,-25,-25),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,title+'\nSYNTHETIC TEST SAMPLE');p.end();canvas.save(str(path))


def pdf(path,title):
    writer=QPdfWriter(str(path));writer.setResolution(96);p=QPainter(writer)
    font=p.font();font.setPointSize(18);p.setFont(font);p.drawText(40,80,title)
    font.setPointSize(12);p.setFont(font)
    p.drawText(40,130,'Fictional Media-inator test material. Safe to copy, move, annotate and delete.')
    p.drawText(40,165,'Use this document to test imports, search, attachments and reports.');p.end()


def epub(path,title,index):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml','<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr('content.opf',f'''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">urn:sample:{index}</dc:identifier><dc:title>{escape(title)}</dc:title><dc:creator>Sample Author</dc:creator><dc:language>en</dc:language><meta property="dcterms:modified">2026-10-07T00:00:00Z</meta></metadata><manifest><item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>''')
        z.writestr('chapter.xhtml',f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{escape(title)}</title></head><body><h1>{escape(title)}</h1><p>Original fictional test book number {index}. Edit metadata, read, rate and report on this book.</p></body></html>')
        z.writestr('nav.xhtml','<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><ol><li><a href="chapter.xhtml">Chapter one</a></li></ol></nav></body></html>')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);args=parser.parse_args()
    root=args.destination.expanduser().resolve()
    if root.exists():raise SystemExit('Destination exists. Choose a new folder; existing tests are never overwritten.')
    for tool in ('ffmpeg','calibredb'):
        if not shutil.which(tool):raise SystemExit('Required tool missing: '+tool)
    root.mkdir(parents=True);app=QApplication([])
    cfg=root/'profile/config/Media-inator/Media-inator';data=root/'profile/data/Media-inator/Media-inator'
    state=defaults();state['profile_name']='Sample Lab — disposable';state['bookinator_open']=False
    hub=HubStore(cfg/'Hub.db');hub.initialize(state);state=hub.load();profile=state['profile_id']
    hub.save(state)
    library=root/'databases/Calibre';library.mkdir(parents=True)
    (library/'.mediainator-disposable.json').write_text(json.dumps(dict(purpose='mediainator-disposable-test',root=str(library))))
    assets=root/'fixture-masters';assets.mkdir()
    for i in range(1,5):
        image(assets/f'Image {i}.png',f'Test artwork {i}',('#256080','#805025','#507040','#703080')[i-1])
        pdf(assets/f'Document {i}.pdf',f'Sample research / document {i}')
        epub(assets/f'Book {i}.epub',f'The Sample Adventure {i}',i)
    for i in (1,2):
        run('calibredb','add','--with-library',library,assets/f'Book {i}.epub')
    run('ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=320x240:rate=15','-t','2','-c:v','mpeg4','-pix_fmt','yuv420p',assets/'Test Film.mp4')
    for i in (1,2):
        run('ffmpeg','-v','error','-f','lavfi','-i',f'sine=frequency={220*i}:duration=2','-metadata','album=Sample Signals','-metadata','artist=Test Ensemble','-metadata',f'title=Signal {i}','-metadata',f'track={i}',assets/f'{i:02d} - Signal.flac')
    BookStore(data/'Books/Bookinator.db').initialize()
    for module in MODULES:
        for group in ('imports','exports','reports'):(root/group/module.id).mkdir(parents=True)
    for module in MODULES:
        incoming=root/'imports'/module.id
        if module.id=='bookinator':files=['Book 3.epub','Book 4.epub','Document 4.pdf']
        elif module.id in ('movieinator','videoinator'):files=['Test Film.mp4','Image 3.png']
        elif module.id=='musicinator':files=['01 - Signal.flac','02 - Signal.flac','Image 3.png']
        elif module.id in ('documentinator','paperinator','recipeinator','gameinator'):files=['Document 3.pdf','Document 4.pdf','Image 3.png']
        else:files=['Image 3.png','Image 4.png','Document 3.pdf']
        for name in files:shutil.copy2(assets/name,incoming/name)
        shutil.copy2(incoming/files[0],incoming/('Duplicate - '+files[0]))
    collection_root=root/'databases/Collections'
    counts={}
    for mid,spec in SPECS.items():
        store=CollectionStore(collection_root/mid/'profiles'/profile,mid,profile);store.initialize()
        if mid=='organizeinator':continue
        for i in (1,2,3):
            fields=dict(spec.sample,title=spec.name+f' sample {i}',notes='Fictional sample. Test editing, ratings, Trash/restore and reports.',tags='sample, test',rating=i+1)
            if i==2:fields['status']=spec.statuses[-2]
            key=store.save(fields)
            source=assets/(f'Document {i}.pdf' if mid in ('documentinator','recipeinator','gameinator') else 'Test Film.mp4' if mid=='videoinator' else f'Image {i}.png')
            if mid=='videoinator' and i>1:source=assets/f'Image {i}.png'
            store.import_file(source,'copy',item_id=key)
            if i==3:store.trash(key,store.get(key).revision)
        counts[mid]={'active':2,'trash':1}
    movie=MovieStore(root/'databases/Movies/catalog.sqlite',profile);movie.initialize()
    for i in (1,2):
        copies=[dict(kind='file',path=str(assets/'Test Film.mp4'))] if i==1 else [dict(kind='physical',location='Test shelf B')]
        key=movie.add_movie(dict(title=f'Sample Film {i}',year=2026,directors=['Test Director'],synopsis='Fictional two-second test movie.'),[dict(label='Test edition',format='Digital',copies=copies)])
        movie.set_personal(key,i==1,4)
    music=MusicStore(root/'databases/Music/catalog.sqlite',profile);music.initialize()
    for i in (1,2):
        copies=[dict(kind='digital',files=[dict(path=str(assets/f'{i:02d} - Signal.flac'),title=f'Signal {i}')])]
        key=music.add_album(dict(title=f'Sample Signals {i}',artists=['Test Ensemble'],year=2026),[dict(label='Test edition',format='Digital',copies=copies)])
        music.set_personal(key,True,4)
    paper=PaperStore(root/'databases/Paper/profiles'/profile,profile);paper.initialize()
    for i in (1,2):
        key,_,_=paper.import_document(assets/f'Document {i}.pdf','managed',item_fields=dict(title=f'Sample Research {i}',abstract='Fictional research for testing.'),text=f'Sample searchable research {i}')
        paper.add_note(dict(title='Review notes',body='Check report inclusion and edit this note.',item_id=key))
    # Organizer: prepared input, existing destination conflict, and a completed undoable batch.
    incoming=root/'imports/organizeinator';destination=root/'organized-output';destination.mkdir()
    for p in incoming.iterdir():p.unlink()
    for name,asset in [('Sample Movie.mp4','Test Film.mp4'),('Sample Movie-poster.png','Image 1.png'),('Demo.S01E01.mp4','Test Film.mp4'),('invoice.pdf','Document 1.pdf')]:shutil.copy2(assets/asset,incoming/name)
    (incoming/'Sample Movie.en.srt').write_text('1\n00:00:00,000 --> 00:00:02,000\nSample subtitle\n')
    album=incoming/'Test Artist/Sample Album';album.mkdir(parents=True)
    for name in ('01 - Signal.flac','02 - Signal.flac'):shutil.copy2(assets/name,album/name)
    shutil.copy2(assets/'Image 2.png',album/'cover.png')
    (incoming/'unknown.xyz').write_text('Unsupported file: should remain in place.')
    conflict=destination/'Documents/PDFs/invoice.pdf';conflict.parent.mkdir(parents=True);conflict.write_text('Intentional destination conflict; do not overwrite.')
    undo_src=root/'undo-demo/source';undo_dst=root/'undo-demo/destination';undo_src.mkdir(parents=True)
    shutil.copy2(assets/'Document 2.pdf',undo_src/'undo-me.pdf')
    organizer=CollectionStore(collection_root/'organizeinator/profiles'/profile,'organizeinator',profile)
    batch=Organizer(organizer.path).execute(analyze(undo_src,undo_dst),'move')
    organizer.save(dict(title='Ready to undo: sample move',batch=batch,status='Completed',notes='Use Tools → Undo organization batch to restore undo-me.pdf.'))
    # Linked-file relocation exercise has its own surviving copy.
    link=root/'linked-files';link.mkdir();shutil.copy2(assets/'Image 4.png',link/'relocate-me.png')
    pictures=CollectionStore(collection_root/'pictureinator/profiles'/profile,'pictureinator',profile)
    pictures.import_file(link/'relocate-me.png','link',fields=dict(title='Linked image — relocation exercise'))
    with closing(hub.connect()) as db:user=db.execute('SELECT user_id FROM profiles WHERE id=?',(profile,)).fetchone()[0]
    prefs=ReportPreferences(cfg,user)
    for module in MODULES:
        prefs.save(module.id,1,'Sample titles',dict(fields=['title','notes'],scope='all',sort='title',paths=False),True)
        prefs.save(module.id,2,'Attachment review',dict(fields=['title','attachments'],scope='all',sort='title',paths=True))
    counts.update(bookinator=2,movieinator=2,musicinator=2,paperinator=2,organizeinator=1)
    (root/'lab.json').write_text(json.dumps(dict(profile_id=profile,modules=counts,calibre=str(library),created='2026-10-07'),indent=2))
    shutil.make_archive(str(root/'original-imports'),'zip',root/'imports')
    print(root)

if __name__=='__main__':main()
