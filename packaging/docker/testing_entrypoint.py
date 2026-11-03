"""Local browser desktop supervisor. No host desktop sockets or root privileges."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time


def wait_port(port, process):
    for _ in range(150):
        if process.poll() is not None: raise RuntimeError('Desktop server exited before becoming ready.')
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=.2): return
        except OSError: time.sleep(.1)
    raise RuntimeError('Desktop server startup timed out.')


def main():
    if os.getuid() == 0: raise SystemExit('Run as your normal numeric UID:GID, not root.')
    if len(sys.argv) > 1 and sys.argv[1] == 'verify':
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['DISPLAY'] = ':2'
        sys.path.insert(0, '/opt/mediainator')
        display = subprocess.Popen(['Xtigervnc', ':2', '-localhost', 'yes', '-rfbport', '5902',
            '-geometry', '1280x800', '-SecurityTypes', 'None', '-nolisten', 'tcp'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            wait_port(5902, display)
            from mediainator.compatibility import require_compatible
            from mediainator.citations import render
            require_compatible()
            import pypdf, bibtexparser
            assert render([dict(id='a', type='book', title='Container smoke test')], uncited=['a'])['bibliography']
            subprocess.run([sys.executable, '/opt/mediainator/run.py', '--package-smoke'], check=True)
            print('Container runtime, Calibre, bibliography engine and GUI imports verified.', flush=True)
            return 0
        finally:
            display.terminate(); display.wait(timeout=10)
    if len(sys.argv) > 1 and sys.argv[1] != 'run': raise SystemExit('Expected run or verify.')
    Path('/tmp/.X11-unix').mkdir(mode=0o1777, exist_ok=True)
    runtime = Path(os.environ['XDG_RUNTIME_DIR']); runtime.mkdir(parents=True, exist_ok=True); runtime.chmod(0o700)
    password = os.environ.pop('VNC_PASSWORD', '')
    if len(password) != 8 or not password.isascii() or not password.isalnum():
        raise SystemExit('Set VNC_PASSWORD to exactly eight ASCII letters/digits (the launcher generates it).')
    password_file = runtime/'vnc-password'
    password_file.write_bytes(subprocess.run(['tigervncpasswd', '-f'], input=(password+'\n').encode(), capture_output=True, check=True).stdout)
    password_file.chmod(0o600)
    children = []
    def stop(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    try:
        server = subprocess.Popen(['Xtigervnc', ':1', '-localhost', 'yes', '-rfbport', '5901',
            '-geometry', '1440x1000', '-depth', '24', '-SecurityTypes', 'VncAuth',
            '-PasswordFile', str(password_file), '-AlwaysShared', '-nolisten', 'tcp'])
        children.append(server); wait_port(5901, server)
        session = subprocess.Popen(['dbus-run-session', '--', sys.executable, '/opt/testing_session.py'])
        children.append(session)
        web = subprocess.Popen(['websockify', '--web', '/usr/share/novnc', '6080', '127.0.0.1:5901'])
        children.append(web); wait_port(6080, web)
        for _ in range(150):
            if session.poll() is not None: raise RuntimeError('Application desktop setup failed. Inspect the container logs.')
            if (runtime/'session-ready').exists(): break
            time.sleep(.2)
        else: raise RuntimeError('Application desktop setup timed out.')
        print('Desktop ready. Open the localhost URL printed by the host launcher.', flush=True)
        while all(p.poll() is None for p in children): time.sleep(.5)
        if any(p.returncode not in (None, 0) for p in children): return 1
        return 0
    except KeyboardInterrupt: return 0
    finally:
        for process in reversed(children):
            if process.poll() is None: process.terminate()
        for process in children:
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        password_file.unlink(missing_ok=True)


if __name__ == '__main__': raise SystemExit(main())
