"""Atomic delta merges with bounded lock acquisition for independently running module windows."""
from copy import deepcopy
from PyQt6.QtCore import QLockFile
from .settings import SettingsStore, SettingsError
from .modules import MODULES


SELECTION_OWNERS = {
    'selected_book': 'bookinator', 'selected_movie': 'movieinator',
    'selected_album': 'musicinator', 'selected_paper': 'paperinator',
    'selected_paper_note': 'paperinator', 'selected_paper_project': 'paperinator',
    **{'selected_' + m.id: m.id for m in MODULES},
}


class ProcessSettingsStore:
    def __init__(self, path, module_id=None):
        from pathlib import Path
        self.path = Path(path)
        if self.path.suffix.lower() == '.db':
            from .hub_store import HubStore
            self.disk = HubStore(self.path)
        else:
            self.disk = SettingsStore(self.path)
        self.module_id = module_id
        self.baseline = {}

    def project(self, data):
        data = deepcopy(data)
        if self.module_id:
            if self.module_id != 'bookinator': data.pop('reader', None)
            data['geometry'] = data.get('module_geometry', {}).get(self.module_id, '')
            for module in MODULES:
                data[module.id + '_open'] = module.id == self.module_id
        return data

    def load(self):
        self.baseline = self.project(self.disk.load())
        return deepcopy(self.baseline)

    def save(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(self.path) + '.write-lock')
        if not lock.tryLock(100):
            raise SettingsError('Another window is saving preferences. Please retry.')
        try:
            latest = self.disk.load() if self.path.exists() else deepcopy(state)
            for key, value in state.items():
                if key in self.baseline and value == self.baseline[key]:
                    continue
                if self.module_id and key in SELECTION_OWNERS and SELECTION_OWNERS[key] != self.module_id:
                    continue
                if self.module_id and (key.endswith('_open') or (key == 'reader' and self.module_id != 'bookinator')):
                    continue
                if self.module_id and key == 'geometry':
                    latest.setdefault('module_geometry', {})[self.module_id] = value
                elif key != 'module_geometry':
                    latest[key] = deepcopy(value)
            self.disk.save(latest)
            # Keep the caller's snapshot as the comparison base: external changes
            # must not appear to be local edits at its next save.
            self.baseline = deepcopy(state)
        finally:
            lock.unlock()

    def refresh(self, state):
        latest = self.project(self.disk.load())
        changed = {}
        for key, value in latest.items():
            if state.get(key) == self.baseline.get(key) and state.get(key) != value:
                state[key] = deepcopy(value)
                changed[key] = value
            if key not in state:
                state[key] = deepcopy(value)
                changed[key] = value
        self.baseline = {key: deepcopy(latest.get(key, value)) for key, value in self.baseline.items()}
        self.baseline.update({key: deepcopy(value) for key, value in latest.items() if key not in self.baseline})
        return changed
