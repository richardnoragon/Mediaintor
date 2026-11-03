import tempfile
import unittest
from pathlib import Path
from mediainator.organize_core import analyze, Organizer

class OrganizeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'incoming';self.src.mkdir();self.dst=self.root/'sorted'
        self.journal=Organizer(self.root/'organize.sqlite')
    def put(self,name,data=b'test'):
        path=self.src/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);return path
    def test_companions_tv_music_documents_and_undo(self):
        for name in ['Movie.mkv','Movie.en.srt','Movie-poster.jpg','Show.S02E01.mp4','Show.S02E01.srt','Album/01.flac','Album/02.flac','Album/cover.jpg','invoice.pdf','unknown.bin']:
            self.put(name)
        plan=analyze(self.src,self.dst)
        self.assertEqual(sum(not r['problem'] for r in plan),9)
        self.assertFalse(self.dst.exists())
        batch=self.journal.execute(plan)
        self.assertTrue((self.dst/'Videos/Movies/Movie/Movie.en.srt').exists())
        self.assertTrue((self.dst/'Videos/TV Shows/Show/Season 2/Show.S02E01.srt').exists())
        self.assertTrue((self.dst/'Music/Album/cover.jpg').exists())
        self.assertTrue((self.src/'unknown.bin').exists())
        Organizer(self.journal.path).undo(batch)
        self.assertTrue((self.src/'Movie.mkv').exists());self.assertFalse((self.dst/'Videos/Movies/Movie/Movie.mkv').exists())
    def test_conflicts_block_companion_group(self):
        self.put('Movie.mkv');self.put('Movie.srt')
        target=self.dst/'Videos/Movies/Movie/Movie.srt';target.parent.mkdir(parents=True);target.write_bytes(b'original')
        plan=analyze(self.src,self.dst);self.assertTrue(all(r['problem'] for r in plan))
        with self.assertRaises(ValueError):self.journal.execute(plan)
        self.assertEqual(target.read_bytes(),b'original')
    def test_changed_source_and_changed_undo_target_are_preserved(self):
        src=self.put('test.pdf');plan=analyze(self.src,self.dst);src.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.journal.execute(plan)
        plan=analyze(self.src,self.dst);batch=self.journal.execute(plan)
        target=Path(plan[0]['target']);target.write_bytes(b'edited')
        with self.assertRaises(ValueError):self.journal.undo(batch)
        self.assertEqual(target.read_bytes(),b'edited')
    def test_copy_link_and_preferences(self):
        for mode in ('copy','link'):
            with self.subTest(mode=mode):
                self.put('test.pdf');plan=analyze(self.src,self.dst,'By name')
                batch=self.journal.execute(plan,mode)
                self.assertTrue((self.src/'test.pdf').exists())
                self.assertEqual(Path(plan[0]['target']).parent.name,'test')
                self.journal.undo(batch);self.assertFalse(Path(plan[0]['target']).exists())
    def test_ambiguous_companions_and_overlapping_roots(self):
        self.put('Film.mkv');self.put('Film.en.mkv');self.put('Film.en.srt')
        rows=analyze(self.src,self.dst);self.assertTrue(next(r for r in rows if r['source'].endswith('.srt'))['problem'])
        with self.assertRaises(ValueError):analyze(self.src,self.src/'output')
        with self.assertRaises(ValueError):analyze('',self.dst)

class OrganizeUITests(unittest.TestCase):
    def test_background_preview_execute_and_close_review(self):
        import time
        from unittest.mock import patch
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from mediainator.window import Hub
        from mediainator.settings import SettingsStore,defaults
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);src=root/'incoming';src.mkdir();(src/'a.pdf').write_bytes(b'document')
            state=defaults();state['bookinator_open']=False
            hub=Hub(SettingsStore(root/'settings.json'),state,collection_library=root/'catalogs',host_module='organizeinator')
            hub.workspaces.timer.stop();panel=hub.open_collection('organizeinator');panel.open_organizer()
            panel.index.scan(src);panel.open_references();panel.open_rules()
            self.assertEqual(len(panel.reference_dialog.rows),1)
            panel.source.setText(str(src));panel.destination.setText(str(root/'sorted'));panel.start_analysis()
            with patch.object(QMessageBox,'information'):
                self.assertFalse(hub.review_close())
            def wait():
                end=time.monotonic()+5
                while panel.busy() and time.monotonic()<end:app.processEvents();time.sleep(.01)
                self.assertFalse(panel.busy())
            wait();self.assertTrue(panel.execute_button.isEnabled());self.assertTrue((src/'a.pdf').exists())
            with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):panel.execute()
            wait();self.assertFalse((src/'a.pdf').exists());self.assertEqual(len(panel.items),1)
            self.assertIn('/sorted/',panel.index.files()[0]['path'])
            panel.submit('undo',panel.run_undo,panel.items[0].fields['batch']);wait()
            self.assertTrue((src/'a.pdf').exists());self.assertEqual(panel.items[0].fields['status'],'Undone')
            self.assertEqual(panel.index.files()[0]['path'],str(src/'a.pdf'))
            panel.shutdown();hub.deleteLater();app.processEvents()
