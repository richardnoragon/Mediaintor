import io
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
from PyQt6.QtCore import QRect, QSize
from PyQt6.QtGui import QColor, QImage, QPainter, QPdfWriter
from PyQt6.QtWidgets import QApplication, QWidget
from mediainator.thumbnails import sources, paper_sources, fingerprint, render, ThumbnailLoader
from mediainator.paper_model import KnowledgeItem, Version, DocumentFile

APP=QApplication.instance() or QApplication([])


class ThumbnailTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for name,color in [('metadata','red'),('attachment','blue'),('override','green')]:
            image=QImage(100,150,QImage.Format.Format_RGB32);image.fill(QColor(color))
            image.save(str(self.root/(name+'.png')))

    def test_metadata_precedes_attachment_and_override_wins(self):
        metadata=str(self.root/'metadata.png');attachment=str(self.root/'attachment.png')
        for module,key in [('stampinator','image_path'),('coininator','obverse_url'),('currencyinator','obverse_url'),
                           ('gameinator','cover_url'),('recipeinator','hero_image'),('videoinator','thumbnail_url'),
                           ('movieinator','cover'),('musicinator','cover')]:
            with self.subTest(module=module):
                candidates=sources(module,{key:metadata},[{'path':attachment}])
                self.assertEqual(candidates[0],('image',metadata))
                image=render(candidates,self.root/(module+'.png'))
                self.assertEqual(image.pixelColor(20,20),QColor('red'))
                custom=sources(module,dict(thumbnail_path=str(self.root/'override.png'),**{key:metadata}))
                self.assertEqual(custom[0][1],str(self.root/'override.png'))

    def test_missing_metadata_falls_back_and_disabled_modules_have_no_sources(self):
        candidates=sources('stampinator',{'image_path':str(self.root/'missing.png')},[{'path':str(self.root/'attachment.png')}])
        self.assertEqual(render(candidates,self.root/'fallback.png').pixelColor(20,20),QColor('blue'))
        for module in ('organizeinator','documentinator'):
            self.assertEqual(sources(module,{'thumbnail_path':'image.png'},[{'path':'attachment.png'}]),())
        self.assertTrue(render((('image',str(self.root/'missing.png')),),self.root/'missing-cache.png').isNull())

    def test_remote_artwork_is_bounded_and_cached(self):
        class Response(io.BytesIO):
            url='https://example.invalid/cover.png'
        url=Response.url
        with patch('mediainator.thumbnails.urlopen',return_value=Response((self.root/'metadata.png').read_bytes())) as get:
            cache=self.root/'remote.png'
            self.assertFalse(render((('image',url),),cache).isNull())
            self.assertFalse(render((('image',url),),cache).isNull())
            self.assertEqual(get.call_count,1)
        with patch('mediainator.thumbnails.urlopen',return_value=Response(b'x'*8_000_001)):
            self.assertTrue(render((('image',url),),self.root/'oversize.png').isNull())

    def test_first_pdf_page_and_source_change_invalidation(self):
        pdf=self.root/'paper.pdf';writer=QPdfWriter(str(pdf));painter=QPainter(writer)
        painter.fillRect(QRect(0,0,writer.width(),writer.height()),QColor('red'))
        writer.newPage();painter.fillRect(QRect(0,0,writer.width(),writer.height()),QColor('blue'));painter.end()
        candidates=(('pdf',str(pdf)),);before=fingerprint(candidates)
        image=render(candidates,self.root/'paper.png')
        self.assertFalse(image.isNull());self.assertGreater(image.pixelColor(image.width()//2,image.height()//2).red(),200)
        self.assertLessEqual(image.width(),160);self.assertLessEqual(image.height(),200)
        pdf.write_bytes(b'changed');self.assertNotEqual(fingerprint(candidates),before)

    def test_paper_preferred_version_and_manual_override(self):
        from types import SimpleNamespace as NS
        a=NS(path='a.pdf');b=NS(path='b.pdf')
        item=NS(catalog_metadata={'thumbnail_path':'custom.png'},preferred_version=NS(documents=[b]),documents=[a,b])
        self.assertEqual(paper_sources(item),(('image','custom.png'),('pdf','b.pdf'),('pdf','a.pdf')))

    def test_editor_override_is_draft_then_saved_and_can_reset(self):
        from mediainator.movie_store import MovieStore
        from mediainator.music_store import MusicStore
        from mediainator.paper_store import PaperStore
        from mediainator.movie_ui import MovieEditor
        from mediainator.music_ui import AlbumEditor
        from mediainator.paper_ui import ItemEditor
        for name,store_class,editor_class,attr in [('movie',MovieStore,MovieEditor,'movie'),('music',MusicStore,AlbumEditor,'album'),('paper',PaperStore,ItemEditor,'item')]:
            with self.subTest(module=name):
                store=store_class(self.root/name,str(uuid4()));editor=editor_class(store,None)
                editor.title.setText('Sample');self.assertTrue(editor.save_changes(),editor.status.text())
                item=getattr(editor,attr);get=store.get_item if name=='paper' else store.get
                source=self.root/'override.png'
                with patch('mediainator.thumbnails.QFileDialog.getOpenFileName',return_value=(str(source),'')):
                    editor.thumbnail.choose()
                self.assertTrue(editor.dirty());self.assertNotIn('thumbnail_path',get(item.id).catalog_metadata)
                chosen=editor.thumbnail.value()
                editor.fill(get(item.id))  # Same reload used when discarding a draft.
                self.assertEqual(editor.thumbnail.value(),'');self.assertFalse(editor.dirty())
                editor.thumbnail.set_value(chosen)
                self.assertTrue(editor.save_changes(),editor.status.text())
                path=get(item.id).catalog_metadata['thumbnail_path'];self.assertTrue(Path(path).is_file())
                editor.thumbnail.set_value('');self.assertTrue(editor.save_changes(),editor.status.text())
                self.assertNotIn('thumbnail_path',get(item.id).catalog_metadata)
                editor.deleteLater()

    def test_background_completion_and_shutdown(self):
        parent=QWidget();loader=ThumbnailLoader(parent);loader.cache=self.root/'cache'
        candidates=(('image',str(self.root/'metadata.png')),)
        self.assertFalse(loader.icon(candidates).isNull())
        end=time.monotonic()+3
        while loader.pending and time.monotonic()<end:APP.processEvents();time.sleep(.01)
        self.assertFalse(loader.pending)
        self.assertEqual(loader.images[fingerprint(candidates)].pixelColor(20,20),QColor('red'))
        loader.shutdown();parent.deleteLater()

    def test_collection_override_round_trip_and_excluded_editor(self):
        from mediainator.collection_ui import CollectionEditor
        from mediainator.collection_store import CollectionStore
        from mediainator.collection_specs import SPECS
        for module in ('coininator','currencyinator','gameinator','recipeinator','pictureinator','stampinator','videoinator','organizeinator'):
            owner=QWidget();owner.spec=SPECS[module];owner.store=CollectionStore(self.root/module,module,str(uuid4()))
            owner.store.initialize();owner.state={};owner.record=lambda *_:None;owner.reload=lambda:None
            editor=CollectionEditor(owner);editor.title.setText('Sample')
            if module=='organizeinator':
                self.assertFalse(hasattr(editor,'thumbnail'))
            else:
                editor.thumbnail.set_value(str(self.root/'override.png'))
                self.assertTrue(editor.save_changes(),editor.status.text())
                self.assertEqual(owner.store.get(editor.item.id).fields['thumbnail_path'],str(self.root/'override.png'))
                editor.thumbnail.set_value('');self.assertTrue(editor.save_changes())
                self.assertNotIn('thumbnail_path',owner.store.get(editor.item.id).fields)
            owner.deleteLater()
