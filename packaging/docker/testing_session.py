"""Seed synthetic Paperinator sources and set up Writer once in the test profile."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
sys.path.insert(0, '/opt/mediainator')


def prepare():
    from mediainator.hub_store import HubStore
    from mediainator.paper_store import PaperStore
    from mediainator.citation_ui import build_extension
    home = Path.home(); shared = Path('/data')
    cfg = Path(os.environ['XDG_CONFIG_HOME'])/'Media-inator/Media-inator'
    data = Path(os.environ['XDG_DATA_HOME'])/'Media-inator/Media-inator'
    hub = HubStore(cfg/'Hub.db'); hub.initialize(); state = hub.load()
    store = PaperStore(data/'Paper/profiles'/state['profile_id'], state['profile_id']); store.initialize()
    marker = home/'.paperinator-testing-seeded-v1'
    if not marker.exists():
        records = [dict(type='Research paper', title='Synthetic bibliography example: methods', authors=['Doe, Jane'], year=2024, venue='Example Research Journal', catalog_metadata={'volume': '12', 'issue': '2', 'pages': '15–27'}),
                   dict(type='Technical report', title='Synthetic bibliography example: results', authors=['Smith, Alex'], year=2025, venue='Example Institute')]
        keys = [store.add_item(record) for record in records]
        project = store.add_container('project', 'Bibliography testing examples'); store.add_members(project, [('item', key) for key in keys])
        marker.write_text('Synthetic sources created once. User edits are retained.\n')
    (shared/'paperinator-connection.json').write_text(json.dumps(dict(version=1, root=str(store.root), profile_id=state['profile_id'], library_uuid=store.library_uuid(), selected_ids=['paper:'+i.id for i in store.load().items]), indent=2))
    extension = shared/'paperinator.oxt'; build_extension(extension)
    # Refresh extension registration for this image before any Writer windows are open.
    subprocess.run(['unopkg', 'add', '--suppress-license', '--force', str(extension)], check=True, timeout=45)
    (shared/'TESTING.txt').write_text('Paperinator testing\n\nOpen Paper-inator from the Hub. Two clearly labeled synthetic references and a project are provided.\nTools -> Bibliographies and LibreOffice opens import/export and bibliography controls.\nIn Writer: Paperinator -> Connect library -> /data/paperinator-connection.json.\nSave working documents in /data as ODT. The extension is already installed.\nThe host shared/ directory is /data inside this container.\n')
    menu = home/'.config/openbox'; menu.mkdir(parents=True, exist_ok=True)
    (menu/'menu.xml').write_text('''<openbox_menu xmlns="http://openbox.org/3.4/menu"><menu id="root-menu" label="Media-inator testing">
<item label="Media-inator Hub"><action name="Execute"><command>/opt/runtime/bin/python /opt/launch_testing_app.py</command></action></item>
<item label="LibreOffice Writer"><action name="Execute"><command>libreoffice --writer</command></action></item>
<item label="Testing instructions"><action name="Execute"><command>xterm -hold -e cat /data/TESTING.txt</command></action></item>
</menu></openbox_menu>''')


def main():
    prepare()
    window_manager = subprocess.Popen(['openbox'])
    subprocess.Popen(['libreoffice', '--writer', '--norestore', '--nofirststartwizard'])
    app = subprocess.Popen([sys.executable, '/opt/launch_testing_app.py'])
    time.sleep(2)
    if app.poll() is not None or window_manager.poll() is not None:
        raise RuntimeError('The application or window manager exited during startup.')
    (Path(os.environ['XDG_RUNTIME_DIR'])/'session-ready').write_text('ready\n')
    # Keep Writer and the desktop available after the Hub closes; right-click to reopen.
    try: return window_manager.wait()
    finally:
        if app.poll() is None: app.terminate()


if __name__ == '__main__': raise SystemExit(main())
