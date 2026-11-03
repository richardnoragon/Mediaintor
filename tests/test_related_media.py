"""Cross-catalog identity, relationships, availability, and real Qt navigation."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog, QInputDialog
from mediainator.related_core import (MediaItem, MediaFile, LinkStore, read_books,
    read_movies, read_music, suggest, readonly)
from mediainator.related_ui import RelatedDialog, perform_navigation, receive_navigation, loading
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.item_actions_store import ItemActionsStore
from mediainator.settings import defaults
from mediainator.process_settings import ProcessSettingsStore
from mediainator.window import Hub

APP = QApplication.instance() or QApplication([])


def pump_until(check):
    deadline = time.monotonic() + 6
    while not check() and time.monotonic() < deadline:
        APP.processEvents(); time.sleep(.005)
    if not check():
        raise AssertionError('Timed out waiting for catalog lookup.')


class RelatedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.state = defaults()
        self.movie = MovieStore(self.root / 'movies.sqlite', self.state['profile_id'])
        self.music = MusicStore(self.root / 'music.sqlite', self.state['profile_id'])
        self.video = self.root / 'Dune.mkv'; self.video.write_bytes(b'video')
        self.audio = self.root / 'Dune.flac'; self.audio.write_bytes(b'audio')
        self.second = self.root / 'Second.flac'; self.second.write_bytes(b'audio2')
        self.mid = self.movie.add_movie(dict(title='Dune', year=2021), [dict(label='Digital', format='Digital', copies=[dict(kind='file', path=str(self.video))])])
        self.aid = self.music.add_album(dict(title='Dune Original Motion Picture Soundtrack', artists=['Hans Zimmer']), [dict(label='Album', format='Digital', tracks=[dict(title='Dune', number=1), dict(title='Second', number=2)], copies=[dict(kind='digital', files=[dict(path=str(self.audio), number=1, title='Dune'), dict(path=str(self.second), number=2, title='Second')])])])
        self.links = LinkStore(self.root / 'MediaLinks.sqlite', self.state['profile_id'])
        self.bookroot = self.root / 'Calibre'; self.bookroot.mkdir()
        with closing(sqlite3.connect(self.bookroot / 'metadata.db')) as db, db:
            db.executescript('CREATE TABLE library_id(uuid TEXT); CREATE TABLE books(id INTEGER,uuid TEXT,title TEXT,path TEXT); CREATE TABLE data(book INTEGER,format TEXT,name TEXT); CREATE TABLE series(id INTEGER,name TEXT); CREATE TABLE books_series_link(book INTEGER,series INTEGER);')
            db.execute('INSERT INTO library_id VALUES(?)', ('calibre-one',))
            db.execute("INSERT INTO series VALUES(1,'Dune saga')")
            for n in (1, 2):
                folder = self.bookroot / str(n); folder.mkdir()
                db.execute('INSERT INTO books VALUES(?,?,?,?)', (n, 'book-' + str(n), 'Dune' if n == 1 else 'Dune Messiah', str(n)))
                db.execute('INSERT INTO books_series_link VALUES(?,1)', (n,))
                db.execute('INSERT INTO data VALUES(?,?,?)', (n, 'EPUB', 'book'))
            (self.bookroot / '1' / 'book.epub').write_text('ebook')

    def test_reciprocal_persistence_and_profile_isolation(self):
        m, a = read_movies(self.movie.path)[0], read_music(self.music.path)[0]
        key = self.links.save(m, a, 'Score')
        self.assertEqual(self.links.links(a)[0]['item']['id'], m.id)
        self.assertEqual(LinkStore(self.links.path, self.state['profile_id']).links(m)[0]['id'], key)
        self.assertEqual(LinkStore(self.links.path, 'other-profile').links(a), [])
        self.assertEqual(self.links.save(a, m, 'Score'), key)
        self.links.remove(key); self.assertFalse(self.links.links(m))

    def test_multiple_movies_and_soundtracks(self):
        m = read_movies(self.movie.path)[0]; a = read_music(self.music.path)[0]
        m2 = MediaItem('movieinator', m.catalog, 'second', 'Second movie', 'movie')
        a2 = MediaItem('musicinator', a.catalog, 'second', 'Second score', 'album')
        self.links.save(m, a, 'Score'); self.links.save(m, a2, 'Soundtrack'); self.links.save(m2, a, 'Song')
        self.assertEqual(len(self.links.links(m)), 2); self.assertEqual(len(self.links.links(a)), 2)

    def test_series_links_inherited_without_film(self):
        books = read_books(self.bookroot); book, other, series = books
        a = read_music(self.music.path)[0]
        self.assertTrue(series.available); self.assertFalse(other.available)
        self.links.save(series, a, 'Inspired by')
        for member in (book, other):
            link = self.links.links(member)[0]
            self.assertTrue(link['inherited']); self.assertEqual(link['item']['id'], a.id)
        self.assertEqual(self.links.links(a)[0]['item']['kind'], 'series')

    def test_catalog_replacement_cannot_inherit_links(self):
        m, a = read_movies(self.movie.path)[0], read_music(self.music.path)[0]
        self.links.save(m, a, 'Score')
        replaced = MediaItem(m.module, 'different-uuid', m.id, m.title, m.kind)
        self.assertFalse(self.links.links(replaced))

    def test_partial_album_qualifies_track_identity_and_disconnect(self):
        self.second.unlink()
        album, first, second = read_music(self.music.path)
        self.assertEqual(album.status, 'Incomplete'); self.assertTrue(first.available); self.assertFalse(second.available)
        self.assertNotEqual(first.id, second.id); self.assertEqual(first.parent, album.id)
        movie = read_movies(self.movie.path)[0]; self.links.save(movie, album, 'Soundtrack')
        self.audio.unlink()
        self.assertEqual(read_music(self.music.path)[0].status, 'Unavailable')
        self.assertEqual(self.links.links(movie)[0]['item']['id'], album.id)
        self.assertFalse(suggest(movie, read_music(self.music.path)))
        self.audio.write_bytes(b'reconnected')
        self.assertEqual(read_music(self.music.path)[0].status, 'Incomplete')

    def test_suggestions_require_no_write_and_exclude_physical(self):
        self.music.add_album(dict(title='Dune physical'))
        suggestions = suggest(read_movies(self.movie.path)[0], read_music(self.music.path))
        self.assertTrue(suggestions); self.assertTrue(all(i.available for i, _ in suggestions))
        self.assertFalse(self.links.path.exists())
        unrelated = MediaItem('bookinator', 'books', 'x', 'A Completely Different Work', 'book')
        self.assertFalse(suggest(unrelated, read_music(self.music.path)))

    def test_readonly_catalogs_unchanged_and_trash_excluded(self):
        before = self.music.path.read_bytes(); read_music(self.music.path)
        self.assertEqual(before, self.music.path.read_bytes())
        with closing(readonly(self.music.path)) as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("UPDATE albums SET title='changed'")
        ItemActionsStore(self.music.path).trash([self.aid]); self.assertEqual(read_music(self.music.path), [])

    def test_audio_only_book_and_path_safety(self):
        with closing(sqlite3.connect(self.bookroot / 'metadata.db')) as db, db:
            db.execute("UPDATE data SET format='M4B' WHERE book=1")
        (self.bookroot / '1' / 'book.m4b').write_bytes(b'audio')
        self.assertTrue(read_books(self.bookroot)[0].available)
        with closing(sqlite3.connect(self.bookroot / 'metadata.db')) as db, db:
            db.execute("UPDATE books SET path='../escape' WHERE id=1")
        self.assertFalse(read_books(self.bookroot)[0].available)

    def test_edit_direction_and_remove_from_either_side(self):
        m, a = read_movies(self.movie.path)[0], read_music(self.music.path)[0]
        lid = self.links.save(m, a, 'Score'); self.links.save(a, m, 'Inspired by', lid)
        row = self.links.links(m)[0]
        self.assertEqual(row['source']['module'], 'musicinator'); self.assertEqual(row['type'], 'Inspired by')
        LinkStore(self.links.path, 'other').remove(lid); self.assertTrue(self.links.links(a))
        self.links.remove(lid); self.assertFalse(self.links.links(a))

    def hub(self):
        store = ProcessSettingsStore(self.root / 'settings.json'); state = store.load(); store.save(state)
        hub = Hub(store, state, movie_catalog=self.movie.path, music_catalog=self.music.path, library=self.bookroot)
        self.addCleanup(lambda: (hub.deleteLater(), APP.processEvents()))
        return hub

    def test_shared_button_and_on_demand_loading(self):
        hub = self.hub(); hub.open_movies(); hub.open_music()
        self.assertEqual(hub.movieinator.related_button.text(), 'Related books/movies/music')
        self.assertEqual(hub.musicinator.related_dialogs, [])
        dialog = RelatedDialog(hub, 'movieinator', self.mid)
        pump_until(lambda: dialog.worker is None)
        self.assertTrue(dialog.source()); self.assertTrue(dialog.tree.topLevelItemCount())
        self.assertFalse((hub.app_data / 'MediaLinks.sqlite').exists())
        dialog.close()

    def test_navigation_clears_filters_and_partial_playback(self):
        hub = self.hub(); hub.open_music()
        panel = hub.musicinator; panel.search.setText('Hidden by filter')
        self.second.unlink(); items = read_music(self.music.path); album = items[0]
        with patch('mediainator.music_player.launch_album') as play:
            perform_navigation(hub, album, items, 'play')
        self.assertEqual(panel.current().id, album.id)
        self.assertEqual([f.path for f in play.call_args.args[1]], [str(self.audio)])

    def test_multiple_copies_are_explicitly_chosen(self):
        hub = self.hub(); items = read_music(self.music.path); album = items[0]
        album.copies['Other copy'] = (MediaFile(str(self.second)),)
        with patch.object(QInputDialog, 'getItem', return_value=('Other copy', True)) as choose, patch('mediainator.music_player.launch_album') as play:
            perform_navigation(hub, album, items, 'play')
        choose.assert_called_once(); self.assertEqual(play.call_args.args[1][0].path, str(self.second))

    def test_series_chooser_identifies_unavailable_members(self):
        hub = self.hub(); books = read_books(self.bookroot); series = books[-1]
        with patch.object(QInputDialog, 'getItem', return_value=('', False)) as choose:
            perform_navigation(hub, series, books, 'display')
        self.assertIn('Unavailable', ' '.join(choose.call_args.args[3]))

    def test_song_display_highlights_exact_track(self):
        hub = self.hub(); items = read_music(self.music.path); track = items[2]
        with patch('mediainator.related_ui.track_display') as display:
            perform_navigation(hub, track, items, 'display')
        self.assertEqual(display.call_args.args[1].id, track.id)
        self.assertEqual(hub.musicinator.current().id, self.aid)

    def test_navigation_refuses_wrong_profile_before_reading(self):
        hub = self.hub(); item = read_movies(self.movie.path)[0]
        with self.assertRaises(ValueError):
            receive_navigation(hub, item.snapshot(), 'play', 'other-profile')
        self.assertFalse(loading(hub))

    def test_cancelled_editor_prevents_selection_and_playback(self):
        hub = self.hub(); hub.open_music(); album = read_music(self.music.path)[0]
        with patch.object(hub.musicinator, 'editor_review', return_value=False), patch('mediainator.music_player.launch_album') as play:
            perform_navigation(hub, album, [album], 'play')
        play.assert_not_called()

    def test_link_confirmation_saves_explicit_reverse_direction(self):
        hub = self.hub(); dialog = RelatedDialog(hub, 'movieinator', self.mid)
        pump_until(lambda: dialog.worker is None)
        source = dialog.source(); target = next(i for i in dialog.items.values() if i.kind == 'album')
        reverse = 'From related item: ' + target.title + ' → ' + source.title
        with patch.object(QInputDialog, 'getItem', side_effect=[('Score', True), (reverse, True)]), patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
            dialog.save_link(source, target)
        saved = dialog.store.links(source)[0]
        self.assertEqual(saved['source']['module'], 'musicinator')
        self.assertEqual(saved['target']['module'], 'movieinator')
        dialog.close()

    def test_confirm_cancel_does_not_save_suggestion(self):
        hub = self.hub(); dialog = RelatedDialog(hub, 'movieinator', self.mid)
        pump_until(lambda: dialog.worker is None)
        source = dialog.source(); target = next(i for i in dialog.items.values() if i.kind == 'album')
        with patch.object(QInputDialog, 'getItem', side_effect=[('Score', True), (source.title + ' → ' + target.title, True)]), patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Cancel):
            dialog.save_link(source, target)
        self.assertFalse(dialog.store.links(source)); dialog.close()

class ExtendedRelatedTests(unittest.TestCase):
    setUp = RelatedTests.setUp
    hub = RelatedTests.hub
    # Additional integration coverage shares the real disposable catalogs above.
    def book_panel(self, hub):
        from mediainator.catalog import Book
        hub.open_books(); panel = hub.bookinator
        panel.books = tuple(Book('view-' + i.id, i.title, 'Author', tuple(i.copies), (),
            paths=tuple((label, files[0].path) for label, files in i.copies.items()),
            uuid=i.id, series=i.series) for i in read_books(self.bookroot) if i.kind == 'book')
        panel.loader = None; panel.render()
        return panel

    def test_book_read_and_series_member_selection(self):
        hub = self.hub(); panel = self.book_panel(hub); items = read_books(self.bookroot)
        with patch.object(QInputDialog, 'getItem', return_value=('Dune · Available', True)), patch.object(panel, 'open_format') as read:
            perform_navigation(hub, items[-1], items, 'play')
        self.assertEqual(panel.state['selected_book'], 'view-book-1')
        read.assert_called_once_with(str(self.bookroot / '1' / 'book.epub'))

    def test_audio_only_book_plays_without_creating_catalog_record(self):
        with closing(sqlite3.connect(self.bookroot / 'metadata.db')) as db, db:
            db.execute("UPDATE data SET format='M4B' WHERE book=1")
        audio = self.bookroot / '1' / 'book.m4b'; audio.write_bytes(b'audiobook')
        hub = self.hub(); self.book_panel(hub); books = read_books(self.bookroot)
        with patch('mediainator.music_player.launch_album') as play:
            perform_navigation(hub, books[0], books, 'play')
        self.assertEqual(play.call_args.args[1][0].path, str(audio))
        with closing(readonly(self.bookroot / 'metadata.db')) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM books').fetchone()[0], 2)

    def test_individual_song_plays_only_that_track(self):
        hub = self.hub(); items = read_music(self.music.path)
        with patch('mediainator.music_player.launch_album') as play:
            perform_navigation(hub, items[2], items, 'play')
        self.assertEqual([f.path for f in play.call_args.args[1]], [str(self.second)])

    def test_display_never_launches_external_player(self):
        hub = self.hub(); movies = read_movies(self.movie.path)
        with patch('mediainator.movie_player.launch') as play:
            perform_navigation(hub, movies[0], movies, 'display')
        play.assert_not_called()
        self.assertEqual(hub.movieinator.current().id, self.mid)

    def test_unknown_and_missing_catalogs_do_not_get_initialized(self):
        from mediainator.related_ui import load_catalogs
        missing = self.root / 'missing.sqlite'
        items, errors = load_catalogs({'musicinator': missing}, self.root / 'Bookinator.db')
        self.assertEqual(items, []); self.assertTrue(errors); self.assertFalse(missing.exists())
        with closing(sqlite3.connect(self.root / 'foreign.sqlite')) as db, db:
            db.execute('CREATE TABLE foreign_data(value TEXT)')
        path = self.root / 'foreign.sqlite'; before = path.read_bytes()
        with self.assertRaises(ValueError):
            LinkStore(path, 'profile').save(read_movies(self.movie.path)[0], read_music(self.music.path)[0], 'Score')
        self.assertEqual(before, path.read_bytes())

    def test_hub_routes_closed_destination_navigation(self):
        from mediainator.process_hub import ProcessHub
        from unittest.mock import Mock
        process = Mock(); window = SimpleNamespace(state=self.state, shutdown_pending=False, processes=process)
        item = read_music(self.music.path)[0].snapshot()
        ProcessHub.module_message(window, 'movieinator', dict(event='related_navigate', item=item, action='display', profile=self.state['profile_id']))
        process.launch.assert_called_once_with('musicinator')
        process.command.assert_called_once_with('musicinator', 'related_navigate', item=item, action='display', profile=self.state['profile_id'])
        process.reset_mock()
        ProcessHub.module_message(window, 'movieinator', dict(event='related_navigate', item=item, action='play', profile='other'))
        process.launch.assert_not_called()

    def test_host_receives_navigation_over_actual_local_socket(self):
        from PyQt6.QtNetwork import QLocalServer, QLocalSocket
        from mediainator.module_host import ModuleService
        from mediainator.module_processes import send
        hub = self.hub(); hub.host_module = 'movieinator'
        server = QLocalServer(); name = 'media-links-test-' + str(uuid4()); self.assertTrue(server.listen(name))
        service = ModuleService(server, hub); client = QLocalSocket(); client.connectToServer(name)
        pump_until(lambda: bool(service.clients))
        item = read_movies(self.movie.path)[0]
        with patch('mediainator.related_ui.receive_navigation') as receive:
            self.assertTrue(send(client, dict(command='related_navigate', item=item.snapshot(), action='display', profile=self.state['profile_id'])))
            pump_until(lambda: receive.called)
            receive.assert_called_once_with(hub, item.snapshot(), 'display', self.state['profile_id'])
        client.abort(); service.timer.stop(); server.close(); APP.processEvents()

    def test_close_guard_covers_worker_lifetime(self):
        hub = self.hub(); dialog = RelatedDialog(hub, 'movieinator', self.mid)
        hub.open_movies(); hub.movieinator.related_dialogs.append(dialog)
        self.assertTrue(loading(hub)); self.assertFalse(hub.close())
        pump_until(lambda: dialog.worker is None)
        self.assertFalse(loading(hub)); dialog.close()


class RelatedValidationTests(unittest.TestCase):
    setUp = RelatedTests.setUp

    def test_book_author_disambiguation_and_series_order(self):
        with closing(sqlite3.connect(self.bookroot / 'metadata.db')) as db, db:
            db.executescript('ALTER TABLE books ADD COLUMN series_index REAL; CREATE TABLE authors(id INTEGER,name TEXT); CREATE TABLE books_authors_link(book INTEGER,author INTEGER);')
            db.execute("INSERT INTO authors VALUES(1,'Frank Herbert')")
            db.execute('INSERT INTO books_authors_link VALUES(1,1)')
            db.execute('UPDATE books SET series_index=3-id')
        items = read_books(self.bookroot)
        self.assertEqual(items[0].id, 'book-2')
        self.assertEqual(items[1].subtitle, 'Frank Herbert')
        self.assertEqual(items[-1].members, tuple(i.key for i in items[:2]))

    def test_invalid_navigation_snapshots_are_rejected(self):
        from mediainator.related_core import item_from_snapshot
        for value in (None, [], {}, {'module': 'bookinator'}, dict(module='bookinator', catalog='a', id='b', title='C', kind='movie')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                item_from_snapshot(value)



if __name__ == '__main__':
    unittest.main()
