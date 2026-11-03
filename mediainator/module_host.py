"""One module, one Qt application, one independently locked process."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from PyQt6.QtCore import QLockFile, QTimer
from PyQt6.QtNetwork import QLocalServer
from PyQt6.QtWidgets import QApplication
from .modules import MODULES
from .module_processes import MAX_MESSAGE, send, server_name
from .process_settings import ProcessSettingsStore
from .settings import SettingsError
from .window import Hub


class ModuleHost(Hub):
    def closeEvent(self, event):
        super().closeEvent(event)
        service = getattr(self, 'service', None)
        if service:
            service.broadcast({'event': 'closing' if event.isAccepted() else 'close_cancelled'})
            if event.isAccepted():
                service.timer.stop()
                if self.appearance_dialog: self.appearance_dialog.close()
                QTimer.singleShot(0, QApplication.instance().quit)

    def close_tab(self, index):
        if index > 0: self.close()


class ModuleService:
    def __init__(self, server, window):
        self.server, self.window = server, window
        self.clients = {}
        self.last_snapshot = {}
        self.restore_request = None
        server.newConnection.connect(self.accept)
        self.timer = QTimer(window)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.heartbeat)
        self.timer.start()

    def accept(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            self.clients[socket] = b''
            socket.readyRead.connect(lambda socket=socket: self.read(socket))
            socket.disconnected.connect(lambda socket=socket: self.disconnected(socket))

    def disconnected(self, socket):
        self.clients.pop(socket, None)
        socket.deleteLater()
        # A lost Hub never discards edits. A replacement Hub can reconnect to
        # this server; the per-module lock continues to prevent duplicates.

    def broadcast(self, message):
        for socket in list(self.clients): send(socket, message)

    def heartbeat(self):
        if self.restore_request and self.window.workspaces.transaction is None:
            error = self.window.workspaces.last_error
            self.broadcast(dict(event='restore_failed' if error else 'restored', request=self.restore_request, detail=error))
            self.restore_request = None
        from .workspace_ui import capture
        try:
            self.last_snapshot = capture(self.window, allow_busy=True)
        except (OSError, ValueError):
            pass
        self.broadcast(dict(event='heartbeat', pid=os.getpid(), snapshot=self.last_snapshot,
                            active=self.window.isActiveWindow()))
        try:
            changed = self.window.store.refresh(self.window.state)
            from .hub_settings import HubSettingsDialog
            for key, value in changed.items():
                if key == 'appearance':
                    self.window.appearance.saved = dict(value)
                    self.window.appearance.apply(value)
                else:
                    HubSettingsDialog.apply_to_open_modules(SimpleNamespace(hub=self.window), key, value)
            if changed and self.window.appearance_dialog:
                self.window.appearance_dialog.refresh()
        except (SettingsError, OSError) as exc:
            self.window.statusBar().showMessage(str(exc))

    def focus(self):
        window = self.window
        if window.isMinimized(): window.showNormal()
        else: window.show()
        window.raise_(); window.activateWindow()
        if window.windowHandle(): window.windowHandle().requestActivate()

    def read(self, socket):
        data = self.clients.get(socket, b'') + bytes(socket.readAll())
        if len(data) > MAX_MESSAGE:
            socket.abort(); return
        while b'\n' in data:
            line, data = data.split(b'\n', 1)
            message = {}
            try:
                message = json.loads(line)
                if not isinstance(message, dict): raise ValueError('Invalid module command.')
                command = message.get('command')
                if command == 'hello': self.heartbeat()
                elif command == 'focus':
                    self.focus(); send(socket, {'event': 'focused', 'pid': os.getpid()})
                elif command == 'close':
                    self.focus(); self.window.close()
                elif command == 'collectible_navigate':
                    from .collectible_discovery import receive_navigation
                    self.focus()
                    receive_navigation(self.window, message['module'], message['ids'], message['profile'])
                elif command == 'related_navigate':
                    from .related_ui import receive_navigation
                    if not isinstance(message['item'], dict) or message['item'].get('module') != self.window.host_module:
                        raise ValueError('Related-media destination does not match this module.')
                    self.focus()
                    receive_navigation(self.window, message['item'], message['action'], message['profile'])
                elif command == 'choose_library':
                    self.focus(); self.window.choose_library()
                elif command == 'activity':
                    self.focus(); self.window.activity_panel.toggle.setChecked(True)
                elif command == 'settings':
                    self.focus(); self.window.show_appearance()
                elif command == 'restore':
                    from .workspaces import snapshot, MODULE_SELECTIONS
                    value = snapshot(message['snapshot'])
                    mid = self.window.host_module
                    value['modules'] = ['hub', mid]
                    value['active'] = mid
                    if mid != 'bookinator': value['selection'] = None
                    for key, (owner, _) in MODULE_SELECTIONS.items():
                        if owner != mid: value.pop(key, None)
                    # Preserve each module's own window geometry.
                    value['geometry'] = self.last_snapshot.get('geometry', value['geometry'])
                    self.restore_request = message.get('request')
                    if not self.window.workspaces.restore(value):
                        send(socket, dict(event='restore_failed', request=self.restore_request, detail='Module restore cancelled.'))
                        self.restore_request = None
                else:
                    send(socket, {'event': 'error', 'detail': 'Unknown module command.'})
            except (ValueError, TypeError, KeyError) as exc:
                message = message if isinstance(message, dict) else {}
                send(socket, {'event': 'restore_failed' if message.get('command') == 'restore' else 'error',
                              'request': message.get('request'), 'detail': str(exc)})
                self.restore_request = None
        if socket in self.clients: self.clients[socket] = data


def main():
    config = json.loads(Path(sys.argv[1]).read_text())
    module_id = config['module_id']
    module = next(m for m in MODULES if m.id == module_id)
    path = Path(config['settings_path'])
    release = Path(__file__).resolve().parent.parent
    install_lock = None
    if (release / 'manifest.json').exists():
        import fcntl
        install_lock = (release.parent.parent / 'install.lock').open('a')
        fcntl.flock(install_lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        if (release.parent.parent / 'transaction.json').exists():
            print('An installation action needs repair before modules can start.', file=sys.stderr)
            return 4
    app = QApplication([sys.argv[0]])
    app.setApplicationName('Media-inator'); app.setOrganizationName('Media-inator')
    lab_usage=None
    if os.environ.get('MEDIAINATOR_SAMPLE_LAB'):
        from .sample_lab import available,usage_lock
        root=available(path)
        if root is None:
            print('Sample Lab registration is unavailable.',file=sys.stderr);return 2
        try:lab_usage=usage_lock(root)
        except ValueError as exc:
            print(str(exc),file=sys.stderr);return 2
    runtime = path.parent / 'module-runtime' / module_id
    runtime.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(runtime / 'instance.lock'))
    if not lock.tryLock(0):
        print('This module is already running.', file=sys.stderr)
        return 2
    name = server_name(path, module_id)
    # Removal is safe only after acquiring the ownership lock.
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(name):
        print(server.errorString(), file=sys.stderr); return 3
    store = ProcessSettingsStore(path, module_id)
    state = store.load()
    options = config['options']
    kwargs = {key: Path(value) if value is not None else None for key, value in options.items() if key != 'live'}
    window = ModuleHost(store, state, live=options['live'], host_module=module_id, **kwargs)
    window.setWindowTitle(module.name)
    window.service = ModuleService(server, window)
    app.commitDataRequest.connect(window.commit_shutdown)
    window.show()
    QTimer.singleShot(0, window.service.focus)
    result = app.exec()
    server.close(); lock.unlock()
    return result


if __name__ == '__main__':
    sys.exit(main())
