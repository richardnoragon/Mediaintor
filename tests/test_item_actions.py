"""Non-destructive catalog actions, batch selection and attachment verification."""
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
from uuid import uuid4
from PyQt6.QtWidgets import QApplication,QMenu,QMessageBox,QDialog,QListWidget
from mediainator.item_actions_store import ItemActionsStore
from mediainator.item_actions_ui import install
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.movie_ui import Movieinator
from mediainator.music_ui import Musicinator
from mediainator.book_store import BookStore
from mediainator.settings import defaults
APP=QApplication.instance() or QApplication([])

class ActionsTests(unittest.TestCase):
    def test_trash_keeps_records_editions_personal_and_attachments(self):
        for cls in (MovieStore,MusicStore):
            with self.subTest(store=cls.__name__),tempfile.TemporaryDirectory() as folder:
                store=cls(Path(folder)/'catalog.sqlite',str(uuid4()));store.initialize()
                add=store.add_movie if cls is MovieStore else store.add_album
                key=add(dict(title='Keep everything'),[dict(label='Edition',format='Digital',copies=[dict(kind='physical',location='Shelf')])])
                store.set_personal(key,True,4)
                original=store.get(key)
                actions=ItemActionsStore(store.path);actions.trash([key])
                self.assertEqual(store.load(),());self.assertEqual(store.load(trash=True),(original,))
                self.assertEqual(store.get(key),original)
                actions.trash([key],restore=True);self.assertEqual(store.load(),(original,))

    def test_batch_attach_all_modes_preserves_duplicates_and_restore(self):
        for mode in ('copy','move','link'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);BookStore(root/'Bookinator.db').initialize()
                store=ItemActionsStore(root/'Bookinator.db','library-1');source=root/'review.pdf';source.write_bytes(b'example supporting file')
                count,errors=store.attach(['a','b'],[str(source)],mode)
                self.assertEqual((count,errors),(2,[]));self.assertEqual(source.exists(),mode!='move')
                attached=store.attachments(['a','b']);self.assertEqual(len(attached),2)
                for row in attached:self.assertEqual(Path(row['path']).read_bytes(),b'example supporting file')
                store.trash(['a','b']);store.trash(['a','b'],True)
                self.assertEqual(store.attachments(['a','b']),attached)
                self.assertFalse(ItemActionsStore(store.path,'other-library').attachments(['a']))
                if source.exists():self.assertEqual(store.attach(['a','b'],[str(source)],mode)[0],0)

    def test_trash_attach_refused_without_removing_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);BookStore(root/'Bookinator.db').initialize();store=ItemActionsStore(root/'Bookinator.db')
            source=root/'file.txt';source.write_text('keep');store.trash(['a'])
            count,errors=store.attach(['a','b'],[str(source)],'move')
            self.assertEqual(count,0);self.assertTrue(errors);self.assertTrue(source.exists());self.assertFalse(store.attachments(['a','b']))

    def test_movie_music_menu_batch_trash_restore_and_edit_scope(self):
        for cls,panel_cls in ((MovieStore,Movieinator),(MusicStore,Musicinator)):
            with self.subTest(module=cls.__name__),tempfile.TemporaryDirectory() as folder:
                state=defaults();store=cls(Path(folder)/'catalog.sqlite',state['profile_id']);store.initialize()
                add=store.add_movie if cls is MovieStore else store.add_album
                ids=[add(dict(title='Example '+str(i))) for i in range(3)]
                panel=panel_cls(state,lambda:None,store);menu=QMenu(panel)
                install(panel,'movieinator' if cls is MovieStore else 'musicinator',menu);controller=panel.item_actions
                self.assertEqual([a.text() for a in menu.actions()],['Add','Edit','Attach Files','Move to Trash','Restore'])
                panel.checked_ids.update(ids[:2]);controller.update()
                self.assertFalse(controller.actions['restore'].isEnabled())
                controller.edit();queue=controller.dialogs[-1]
                self.assertEqual(queue.findChild(QListWidget).count(),2);queue.close()
                with patch('mediainator.item_actions_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):controller.trash()
                self.assertEqual(len(store.load()),1);self.assertEqual(len(store.load(True)),2)
                controller.trash_view.setChecked(True);panel.checked_ids.update(ids[:2]);controller.update()
                self.assertTrue(controller.actions['restore'].isEnabled());self.assertFalse(controller.actions['attach'].isEnabled())
                with patch('mediainator.item_actions_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):controller.trash(True)
                self.assertEqual(len(store.load()),3);self.assertFalse(store.load(True))
                panel.shutdown();panel.deleteLater();APP.processEvents()

    def test_book_logical_trash_preserves_calibre_files_and_selection_scope(self):
        import sqlite3
        from mediainator.window import Hub
        from mediainator.settings import SettingsStore
        from mediainator.catalog import Book
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);library=root/'Calibre';library.mkdir()
            with sqlite3.connect(library/'metadata.db') as db:
                db.execute('CREATE TABLE library_id(uuid TEXT)');db.execute('INSERT INTO library_id VALUES(?)',(str(uuid4()),))
            original=(library/'metadata.db').read_bytes()
            source=library/'book.epub';source.write_bytes(b'original')
            state=defaults();state['bookinator_open']=False
            hub=Hub(SettingsStore(root/'settings.json'),state,host_module='bookinator');hub.open_books()
            panel=hub.bookinator;panel.library=library
            panel.books=tuple(Book(str(library)+':'+str(i),f'Book {i}','Author',(),(),uuid=str(uuid4())) for i in range(3))
            panel.render();panel.bulk_selection.update(b.uuid for b in panel.books[:2]);panel.item_actions.update()
            controller=panel.item_actions
            with patch('mediainator.item_actions_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):controller.trash()
            self.assertEqual(len(panel.visible),1)
            self.assertEqual((library/'metadata.db').read_bytes(),original);self.assertEqual(source.read_bytes(),b'original')
            controller.trash_view.setChecked(True);self.assertEqual(len(panel.visible),2)
            panel.select_all_bulk();self.assertTrue(controller.actions['restore'].isEnabled())
            with patch('mediainator.item_actions_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):controller.trash(True)
            controller.trash_view.setChecked(False);self.assertEqual(len(panel.visible),3)
            hub.workspaces.timer.stop();panel.reader_timer.stop();hub.deleteLater();APP.processEvents()
