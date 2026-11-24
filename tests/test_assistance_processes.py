"""The independent-process Hub exposes assistance and runs isolated practice catalogs."""
from pathlib import Path
import tempfile
import unittest
from mediainator.assistance_practice import prepare
from mediainator.process_settings import ProcessSettingsStore
from mediainator.process_hub import ProcessHub
from mediainator.assistance_ui import HelpCenter
from tests.test_module_processes import APP, wait_for


class AssistanceProcessTests(unittest.TestCase):
    def test_practice_catalog_opens_in_separate_module_host(self):
        with tempfile.TemporaryDirectory() as folder:
            root, _, _ = prepare(Path(folder) / 'practice', 'currencyinator')
            store = ProcessSettingsStore(root / 'config/Media-inator/Media-inator/Hub.db'); state = store.load()
            hub = ProcessHub(store, state, app_data=root / 'data/Media-inator/Media-inator',
                             collection_library=root / 'collections', movie_catalog=root / 'movies.sqlite',
                             music_catalog=root / 'music.sqlite', paper_library=root / 'papers')
            hub.show(); APP.processEvents()
            try:
                hub.show_help(); self.assertIsInstance(hub.help_dialog, HelpCenter)
                self.assertIn('Command palette', hub.assistance.actions)
                wait_for(lambda: hub.processes.status('currencyinator') == 'Running')
                session = hub.processes.sessions['currencyinator']
                wait_for(lambda: bool(session.snapshot.get('currencyinator_selection')))
                from mediainator.collection_store import CollectionStore
                catalog = CollectionStore(root / 'collections/currencyinator/profiles' / state['profile_id'], 'currencyinator', state['profile_id'])
                self.assertEqual(session.snapshot['currencyinator_selection']['catalog_uuid'], catalog.catalog_uuid())
                self.assertIn(session.snapshot['currencyinator_selection']['item_id'], {i.id for i in catalog.load()})
            finally:
                for module in list(hub.processes.active()): hub.processes.close(module)
                try: wait_for(lambda: not hub.processes.active())
                except AssertionError:
                    for module in list(hub.processes.active()): hub.processes.force_stop(module)
                    wait_for(lambda: not hub.processes.active()); raise
                hub.workspaces.transaction = None; hub.workspaces.disabled = False
                hub.close(); hub.deleteLater(); APP.processEvents()
