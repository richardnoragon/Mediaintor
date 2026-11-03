"""Shared database identity display; inspecting settings never creates a database."""
from datetime import datetime
from pathlib import Path
from .collection_specs import catalog_filename

COLLECTION_MENU_MODULES = frozenset((
    'coininator', 'documentinator', 'gameinator', 'pictureinator',
    'recipeinator', 'stampinator', 'videoinator', 'currencyinator', 'organizeinator',
))
DATABASE_MODULES = COLLECTION_MENU_MODULES | {'movieinator', 'musicinator', 'paperinator'}
REPORT_MENU_MODULES = DATABASE_MODULES | {'bookinator'}
NO_DATABASE = 'No database selected. Please select a database to continue'


def database_path(hub, module):
    panel = getattr(hub, module, None)
    if panel is not None:
        store = getattr(panel, 'store', None)
        return Path(store.path) if store is not None else None
    options = getattr(getattr(hub, 'processes', None), 'options', {})
    def option(key):
        return getattr(hub, key, options.get(key))
    if module in ('movieinator', 'musicinator'):
        explicit = option('movie_catalog' if module == 'movieinator' else 'music_catalog')
        if explicit:
            return Path(explicit)
        if hub.live:
            return hub.app_data / ('Movies' if module == 'movieinator' else 'Music') / 'catalog.sqlite'
    if module == 'paperinator':
        root = option('paper_library')
        if root or hub.live:
            root = Path(root) if root else hub.app_data / 'Paper'
            return root / 'profiles' / hub.state['profile_id'] / 'library.sqlite'
    if module in COLLECTION_MENU_MODULES:
        root = option('collection_library')
        if root or hub.live:
            root = Path(root) if root else hub.app_data / 'Collections'
            return root / module / 'profiles' / hub.state['profile_id'] / ('DocumentJobs.sqlite' if module=='documentinator' else catalog_filename(module))
    return None


def database_name(path):
    return Path(path).name if path is not None else NO_DATABASE


def database_details(path, profile):
    if path is None:
        return NO_DATABASE
    path = Path(path).absolute()
    lines = [f'Database: {path.name}', f'Path: {path}', 'Format: SQLite', f'Profile: {profile}']
    try:
        stat = path.stat()
        lines.extend((f'Size: {stat.st_size:,} bytes',
                      'Last modified: ' + datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec='seconds')))
    except FileNotFoundError:
        lines.append('File has not been created yet.')
    except OSError as exc:
        lines.append('File details unavailable: ' + str(exc))
    if path.name=='DocumentJobs.sqlite' and path.with_name('catalog.sqlite').exists():
        lines.append('Previous document catalog preserved separately: '+str(path.with_name('catalog.sqlite')))
    if path.name == 'banknotes.sqlite' and path.with_name('catalog.sqlite').exists():
        lines.append('Previous financial database preserved separately: ' + str(path.with_name('catalog.sqlite')))
    return '\n'.join(lines)
