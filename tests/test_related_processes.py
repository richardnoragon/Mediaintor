"""Real closed-module navigation through Hub routing and local module sockets."""
from pathlib import Path
import tempfile
import unittest
import time
from mediainator.process_hub import ProcessHub
from mediainator.process_settings import ProcessSettingsStore
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.related_core import read_movies, read_music
from tests.test_module_processes import APP, wait_for


class RelatedProcessTests(unittest.TestCase):
    def test_reciprocal_navigation_starts_closed_modules_and_reuses_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); store = ProcessSettingsStore(root / 'Hub.db')
            state = store.load(); state['bookinator_open'] = False; store.save(state)
            movie = MovieStore(root / 'movies.sqlite', state['profile_id'])
            music = MusicStore(root / 'music.sqlite', state['profile_id'])
            video = root / 'movie.mkv'; video.write_bytes(b'video')
            audio = root / 'music.flac'; audio.write_bytes(b'audio')
            movie.add_movie(dict(title='Related Film'), [dict(label='Digital', format='Digital', copies=[dict(kind='file', path=str(video))])])
            music.add_album(dict(title='Related Music'), [dict(label='Digital', format='Digital', copies=[dict(kind='digital', files=[dict(path=str(audio))])])])
            hub = ProcessHub(store, state, movie_catalog=movie.path, music_catalog=music.path)
            hub.show(); APP.processEvents()
            def route(source, item):
                hub.module_message(source, dict(event='related_navigate', item=item.snapshot(), action='display', profile=state['profile_id']))
            try:
                album = read_music(music.path)[0]; film = read_movies(movie.path)[0]
                route('movieinator', album)
                wait_for(lambda: hub.processes.status('musicinator') == 'Running')
                session = hub.processes.sessions['musicinator']
                wait_for(lambda: session.snapshot.get('music_selection', {}).get('album_id') == album.id)
                pid = session.pid
                route('musicinator', film)
                wait_for(lambda: hub.processes.status('movieinator') == 'Running')
                wait_for(lambda: hub.processes.sessions['movieinator'].snapshot.get('movie_selection', {}).get('movie_id') == film.id)
                again = time.monotonic()
                route('movieinator', album)
                wait_for(lambda: session.seen > again + 1)
                self.assertEqual(hub.processes.sessions['musicinator'].pid, pid)
            finally:
                for mid in list(hub.processes.active()):
                    hub.processes.close(mid)
                try:
                    wait_for(lambda: not hub.processes.active())
                except AssertionError:
                    for mid in list(hub.processes.active()):
                        hub.processes.force_stop(mid)
                    wait_for(lambda: not hub.processes.active())
                    raise
                hub.workspaces.transaction = None; hub.workspaces.disabled = False
                hub.close(); hub.deleteLater(); APP.processEvents()
