"""Exercise collectible navigation through actual module processes and sockets."""
from pathlib import Path
import tempfile
import unittest
from mediainator.process_hub import ProcessHub
from mediainator.process_settings import ProcessSettingsStore
from mediainator.collection_store import CollectionStore
from mediainator.collection_specs import SPECS
from tests.test_module_processes import APP, wait_for


class CollectibleProcessTests(unittest.TestCase):
    def test_closed_modules_launch_and_existing_process_is_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); store = ProcessSettingsStore(root / 'Hub.db')
            state = store.load(); state['bookinator_open'] = False; store.save(state)
            ids = {}
            for module in ('coininator', 'currencyinator', 'stampinator'):
                catalog = CollectionStore(root / 'collections' / module / 'profiles' / state['profile_id'], module, state['profile_id'])
                catalog.initialize(); ids[module] = catalog.save(SPECS[module].sample)
            hub = ProcessHub(store, state, collection_library=root / 'collections')
            hub.show(); APP.processEvents()
            def route(module):
                hub.module_message('coininator', dict(event='collectible_navigate', module=module, ids=[ids[module]], profile=state['profile_id']))
            try:
                for module in ('currencyinator', 'stampinator'):
                    route(module)
                    wait_for(lambda: hub.processes.status(module) == 'Running')
                    session = hub.processes.sessions[module]
                    wait_for(lambda: session.snapshot.get(module + '_selection', {}).get('item_id') == ids[module])
                pid = hub.processes.sessions['stampinator'].pid
                route('stampinator'); APP.processEvents()
                self.assertEqual(hub.processes.sessions['stampinator'].pid, pid)
                hub.module_message('coininator', dict(event='collectible_navigate', module='coininator', ids=[ids['coininator']], profile='wrong'))
                self.assertNotIn('coininator', hub.processes.active())
            finally:
                for module in list(hub.processes.active()): hub.processes.close(module)
                try: wait_for(lambda: not hub.processes.active())
                except AssertionError:
                    for module in list(hub.processes.active()): hub.processes.force_stop(module)
                    wait_for(lambda: not hub.processes.active())
                    raise
                hub.workspaces.transaction = None; hub.workspaces.disabled = False
                hub.close(); hub.deleteLater(); APP.processEvents()
