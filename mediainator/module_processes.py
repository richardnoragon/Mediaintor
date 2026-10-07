"""Asynchronous module lifecycle; no waits on a module's UI thread."""
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import sys
import time
from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal
from PyQt6.QtNetwork import QLocalSocket
from .modules import MODULES

MAX_MESSAGE = 1024 * 1024


def server_name(settings_path, module_id):
    key = str(Path(settings_path).resolve()) + ':' + module_id
    return 'mediainator-' + hashlib.sha256(key.encode()).hexdigest()[:32]


def send(socket, message):
    if socket.state() == QLocalSocket.LocalSocketState.ConnectedState and socket.bytesToWrite() < MAX_MESSAGE:
        socket.write(json.dumps(message).encode() + b'\n')
        socket.flush()
        return True
    return False


@dataclass
class Session:
    module_id: str
    socket: object
    status: str = 'Starting'
    process: object = None
    buffer: bytes = b''
    started: float = field(default_factory=time.monotonic)
    seen: float = 0
    pid: int = 0
    pidfd: object = None
    ready: bool = False
    closing: bool = False
    restart: bool = False
    graceful: bool = False
    pending: list = field(default_factory=list)
    snapshot: dict = field(default_factory=dict)
    detail: str = ''


class ModuleProcesses(QObject):
    changed = pyqtSignal(str, str, str)
    message = pyqtSignal(str, dict)

    def __init__(self, settings_path, options, parent=None, heartbeat_timeout=6, startup_timeout=45):
        super().__init__(parent)
        self.settings_path = Path(settings_path)
        self.options = options
        self.sessions = {}
        self.heartbeat_timeout = heartbeat_timeout
        self.startup_timeout = startup_timeout
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def status(self, module_id):
        session = self.sessions.get(module_id)
        return session.status if session else ('Installed' if next(m for m in MODULES if m.id == module_id).available else 'Not Installed')

    def mark(self, session, status, detail=''):
        if (session.status, session.detail) != (status, detail):
            session.status, session.detail = status, detail
            self.changed.emit(session.module_id, status, detail)

    def launch(self, module_id):
        module = next((m for m in MODULES if m.id == module_id), None)
        if not module or not module.available:
            return False
        session = self.sessions.get(module_id)
        if session and session.status not in ('Installed', 'Error'):
            self.command(module_id, 'focus')
            return True
        if session:
            self.dispose(session)
        socket = QLocalSocket(self)
        session = Session(module_id, socket)
        self.sessions[module_id] = session
        socket.connected.connect(lambda: send(socket, {'command': 'hello'}))
        socket.readyRead.connect(lambda: self.read(session))
        self.changed.emit(module_id, 'Starting', '')
        # Connect before spawning, so a surviving window is adopted after Hub restart.
        socket.connectToServer(server_name(self.settings_path, module_id))
        QTimer.singleShot(200, lambda: self.start_if_needed(session))
        return True

    def start_if_needed(self, session):
        if (self.sessions.get(session.module_id) is not session or session.ready or session.graceful
                or session.process is not None or session.status in ('Installed', 'Error')
                or session.socket.state() == QLocalSocket.LocalSocketState.ConnectedState):
            return
        folder = self.settings_path.parent / 'module-runtime' / session.module_id
        try:
            folder.mkdir(parents=True, exist_ok=True)
            config = folder / 'launch.json'
            from .import_store import atomic_json
            atomic_json(config, dict(settings_path=str(self.settings_path), module_id=session.module_id, options=self.options))
            config.chmod(0o600)
        except OSError as exc:
            self.mark(session, 'Error', str(exc)); return
        process = session.process = QProcess(self)
        process.setProgram(sys.executable)
        process.setArguments(['-m', 'mediainator.module_host', str(config)])
        process.setWorkingDirectory(str(Path(__file__).resolve().parent.parent))
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        from PyQt6.QtCore import QIODevice
        process.setStandardOutputFile(str(folder / 'module.log'), QIODevice.OpenModeFlag.Append)
        process.finished.connect(lambda code, status: self.finished(session, code))
        process.errorOccurred.connect(lambda error: self.failed(session, error))
        process.start()

    def failed(self, session, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.mark(session, 'Error', session.process.errorString())

    def read(self, session):
        session.buffer += bytes(session.socket.readAll())
        if len(session.buffer) > MAX_MESSAGE:
            session.socket.abort(); self.mark(session, 'Unresponsive', 'Invalid module response.'); return
        while b'\n' in session.buffer:
            line, session.buffer = session.buffer.split(b'\n', 1)
            try:
                value = json.loads(line)
                if not isinstance(value, dict): raise ValueError()
                event = value.get('event')
                if event == 'heartbeat':
                    session.seen = time.monotonic()
                    if not session.ready:
                        session.pid = int(value['pid'])
                        if hasattr(os, 'pidfd_open'):
                            session.pidfd = os.pidfd_open(session.pid)
                        session.ready = True
                    session.snapshot = value.get('snapshot') or session.snapshot
                    self.mark(session, 'Running')
                    pending, session.pending = session.pending, []
                    for command in pending: send(session.socket, command)
                elif event == 'closing':
                    session.graceful = True
                elif event == 'close_cancelled':
                    session.closing = session.restart = False
                self.message.emit(session.module_id, value)
            except (ValueError, KeyError, TypeError, OSError):
                self.mark(session, 'Unresponsive', 'Invalid module response.')

    def command(self, module_id, command, **values):
        session = self.sessions.get(module_id)
        if not session or session.status in ('Installed', 'Error'):
            return False
        payload = dict(command=command, **values)
        if session.ready:
            return send(session.socket, payload)
        # Bound repeated clicks while a module starts.
        if payload not in session.pending: session.pending.append(payload)
        return True

    def close(self, module_id, restart=False):
        session = self.sessions.get(module_id)
        if not session or session.status in ('Installed', 'Error'): return
        session.closing = True
        session.restart = restart
        self.command(module_id, 'close')

    def force_stop(self, module_id, restart=False):
        """Caller must obtain explicit approval before abandoning unsaved work."""
        session = self.sessions.get(module_id)
        if not session: return False
        session.restart = restart
        session.graceful = True
        if (session.process and session.process.state() != QProcess.ProcessState.NotRunning
                and (not session.pid or session.process.processId() == session.pid)):
            session.process.kill()
            return True
        if session.pidfd is not None:
            try:
                signal.pidfd_send_signal(session.pidfd, signal.SIGKILL)
            except ProcessLookupError:
                self.finished(session, 0)
            except OSError as exc:
                self.mark(session, session.status, str(exc)); return False
            return True
        self.mark(session, session.status, 'Cannot safely identify the process to stop.')
        return False

    def tick(self):
        now = time.monotonic()
        for session in list(self.sessions.values()):
            if session.status in ('Installed', 'Error'): continue
            if session.process is None and session.pidfd is not None and select.select([session.pidfd], [], [], 0)[0]:
                self.finished(session, 0 if session.graceful else 1)
                continue
            connected = session.socket.state() == QLocalSocket.LocalSocketState.ConnectedState
            if not connected:
                session.socket.abort()
                session.socket.connectToServer(server_name(self.settings_path, session.module_id))
            age = now - (session.seen or session.started)
            if age > (self.heartbeat_timeout if session.ready else self.startup_timeout):
                self.mark(session, 'Unresponsive', 'No response from the module window. You can wait, close, or restart it.')

    def finished(self, session, code):
        if self.sessions.get(session.module_id) is not session or session.status in ('Installed', 'Error'): return
        if code == 2 and session.process is not None:
            # A concurrent/recovering Hub may have reached the ownership lock
            # first. Adopt that host rather than reporting its window as dead.
            process, session.process = session.process, None
            process.deleteLater()
            return
        restart = session.restart
        session.restart = False
        session.socket.abort()
        if session.pidfd is not None:
            os.close(session.pidfd); session.pidfd = None
        self.mark(session, 'Installed' if session.graceful or code == 0 else 'Error', '' if session.graceful or code == 0 else 'The module exited unexpectedly. Launch it again to recover.')
        if restart: QTimer.singleShot(0, lambda: self.launch(session.module_id))

    def dispose(self, session):
        session.socket.abort(); session.socket.deleteLater()
        if session.pidfd is not None: os.close(session.pidfd)
        if session.process: session.process.deleteLater()

    def active(self):
        return [m for m, s in self.sessions.items() if s.status not in ('Installed', 'Error')]
