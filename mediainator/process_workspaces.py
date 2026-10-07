"""Named workspace coordination using cached module snapshots, never UI calls."""
import time
from uuid import uuid4
from PyQt6.QtCore import QObject, QTimer
from .workspaces import WorkspaceStore, WorkspaceError, snapshot
from .workspace_restore import WorkspaceController


class ProcessWorkspaces(QObject):
    def __init__(self, hub):
        super().__init__(hub)
        self.hub = hub
        self.store = WorkspaceStore(hub.store.path.parent / 'workspaces.json', hub.state['profile_id'], hub.state['device_id'], hub.capture_workspace())
        self.disabled = False
        self.transaction = None
        self.timer = QTimer(self); self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick); self.timer.start()

    def startup(self):
        try:
            if self.store.path.exists():
                data = self.store.load()
                entry = data['last_session'] if data['startup'] == 'last_session' else data['named'][data['startup']]
                self.restore(entry['snapshot'])
            else:
                from .modules import MODULES
                for module in MODULES:
                    if self.hub.state.get(module.id + '_open'): self.hub.launch_module(module.id)
        except (WorkspaceError, OSError) as exc:
            self.disabled = True; self.hub.notice.setText(str(exc))

    def restore_key(self, key):
        data = self.store.load()
        self.restore((data['last_session'] if key == 'last_session' else data['named'][key])['snapshot'])

    def restore(self, value):
        value = snapshot(value)
        self.disabled = False
        if self.transaction: raise WorkspaceError('A workspace restore is already running.')
        extras = set(self.hub.processes.active()) - set(value['modules'])
        self.transaction = dict(value=value, extras=extras, started=time.monotonic(), sent=False,
                                request=str(uuid4()), awaiting=set(value['modules'][1:]))
        for mid in extras: self.hub.processes.close(mid)
        self.tick()

    def abort(self, message):
        if self.transaction:
            self.transaction = None
            self.disabled = True
            self.hub.notice.setText(message + ' Workspace autosave is paused; restore again or reload the workspace list to resume.')

    def tick(self):
        if self.hub.shutdown_pending or self.hub.closing: return
        if self.transaction:
            job = self.transaction
            if time.monotonic() - job['started'] > 50:
                self.abort('Workspace restore stopped: a module did not respond. Other modules remain available.'); return
            if job['extras'] & set(self.hub.processes.active()): return
            value = job['value']
            if not job['sent']:
                job['sent'] = True
                for mid in value['modules'][1:]:
                    self.hub.processes.launch(mid)
                    self.hub.processes.command(mid, 'restore', snapshot=value, request=job['request'])
            if job['awaiting']: return
            if any(self.hub.processes.status(mid) != 'Running' for mid in value['modules'][1:]): return
            WorkspaceController.apply_geometry(self, value['geometry'])
            if value['active'] != 'hub': self.hub.processes.command(value['active'], 'focus')
            else: self.hub.raise_(); self.hub.activateWindow()
            self.transaction = None
        self.flush()

    def receive(self, module_id, message):
        job = self.transaction
        if not job or message.get('request') != job['request']: return
        if message.get('event') == 'restored': job['awaiting'].discard(module_id)
        elif message.get('event') == 'restore_failed':
            self.abort('Workspace restore stopped: ' + message.get('detail', 'Module restore cancelled.'))

    def flush(self, closing=False):
        if self.disabled: return True
        if self.transaction or self.hub.shutdown_pending: return True
        if any(self.hub.processes.status(mid) == 'Starting' for mid in self.hub.processes.active()): return True
        try:
            value = self.hub.capture_workspace(); data = self.store.load()
            if not self.store.path.exists() or data['last_session']['snapshot'] != value:
                self.store.save_last_session(data['revision'], value)
            return True
        except (WorkspaceError, OSError) as exc:
            self.hub.notice.setText(str(exc)); return False
