"""Assistance state and live control bindings, independent of catalog writes."""
import json
import math
import time
from pathlib import Path
from .modules import MODULES
from .import_store import atomic_json

NAMES = {'hub': 'Media-inator Hub', **{m.id: m.name for m in MODULES}}
DESCRIPTIONS = {'hub': 'Launch collection modules, adjust shared preferences and restore workspaces.',
                **{m.id: m.description for m in MODULES}}
CONTROL_TEXT = {
    'search': ('Search your collection', 'Type part of a title or another supported field. Search narrows the current view; Clear filters restores all items.'),
    'items': ('Collection results', 'Choose a result to inspect its details. Checked items can supply reports and batch actions; a highlighted item and checked items are different selections.'),
    'add': ('Add an item', 'Open the normal editor, fill required fields and save explicitly. The catalog must be configured and writable. Opening the editor does not save anything.'),
    'import': ('Review a file import', 'Choose supported files and inspect the preview, duplicates and Copy/Move/Link handling. Apply only after review. Move can remove a verified source.'),
    'attach': ('Attach files', 'Choose the intended record or checked records and review supported files. Existing attachments and metadata are retained unless the module explicitly asks for a replacement.'),
    'files': ('Research versions and files', 'Review the selected research item’s versions and document files. Check the target version and file-handling mode before attaching a document.'),
    'edit': ('Edit selected metadata', 'Select the appropriate item and use its metadata editor. Save, Discard and Cancel retain their normal meaning.'),
    'export': ('Export collection data', 'Choose scope, fields and format. Review content before saving or sharing; an export is not a complete catalog backup.'),
    'report': ('Generate a report', 'Choose all, filtered or checked items and inspect the report. Confirm the correct scope before exporting personal details.'),
    'references': ('Review file references', 'Review indexed files and collection assignments. Indexing and organization previews are separate from moving files.'),
    'organize': ('Preview file organization', 'Select input folders and inspect proposed destinations, duplicates and conflicts before applying. Guidance never confirms a move for you.'),
    'operation': ('Choose a document operation', 'Choose the processing operation and its relevant options. Originals are preserved; select a writable output folder.'),
    'inputs': ('Document workspace inputs', 'Add input files and inspect their order. The chosen operation processes the listed inputs, not merely a highlighted job-history row.'),
    'process': ('Process document inputs', 'Check input files, operation and output folder first. Inspect job history and error details after processing.'),
    'discovery': ('Explore coins, currency and stamps', 'Explore Owned items by country, exact year or inclusive time frame. Empty options are disabled; viewing selected results requires confirmation.'),
    'relationships': ('Related books, movies and music', 'Select an item and review suggested or saved relationships. Confirm links explicitly; digital availability controls viewing and playback.'),
    'bibliography': ('Bibliographies and LibreOffice', 'Select papers, choose a project or style and preview citations. Writer connections and document changes require explicit choices.'),
    'settings': ('Configure your application', 'Review the selected profile, catalog, appearance and module preferences. Library and catalog settings can affect which data you see.'),
    'help': ('Help is always available', 'Press F1 for context, Ctrl+Shift+H for help search or Ctrl+Shift+P for commands. Replay onboarding or tours at any time.'),
}


class Preferences:
    def __init__(self, root, profile, module):
        if module not in NAMES: raise ValueError('Unknown assistance module.')
        from uuid import UUID
        self.path = Path(root) / 'Assistance' / str(UUID(profile)) / (module + '.json')

    def read(self):
        if not self.path.exists(): return {}
        try: value = json.loads(self.path.read_text())
        except (OSError, ValueError) as exc: raise ValueError('Assistance preferences could not be read; help remains available.') from exc
        if not isinstance(value, dict): raise ValueError('Invalid assistance preferences.')
        for key in ('onboarding_dismissed', 'onboarding_completed', 'tips_enabled'):
            if key in value and type(value[key]) is not bool: raise ValueError('Invalid assistance preference: ' + key)
        if 'last_tip' in value and (type(value['last_tip']) not in (int, float) or not math.isfinite(value['last_tip']) or value['last_tip'] < 0):
            raise ValueError('Invalid assistance tip time.')
        if 'tip_index' in value and (type(value['tip_index']) is not int or value['tip_index'] < 0): raise ValueError('Invalid assistance tip selection.')
        return value

    def update(self, **changes):
        value = self.read(); value.update(changes); atomic_json(self.path, value)
        return value

    def tip_due(self, now=None):
        value = self.read(); now = time.time() if now is None else now
        return bool(value.get('onboarding_dismissed')) and value.get('tips_enabled', True) and now - value.get('last_tip', 0) >= 7 * 86400


def active_module(hub):
    hosted = getattr(hub, 'host_module', None)
    if hosted: return hosted
    tabs = getattr(hub, 'tabs', None)
    if tabs:
        current = tabs.currentWidget()
        for mid in NAMES:
            if mid != 'hub' and getattr(hub, mid, None) is current: return mid
    return 'hub'


def bindings(hub, module):
    result = {}
    panel = getattr(hub, module, None) if module != 'hub' else None
    if panel is None and module != 'hub': return result
    service = getattr(hub, 'assistance', None)
    if service:
        result['help'] = service.actions['Search Help']
        if service.settings_control is not None: result['settings'] = service.settings_control
    for top in hub.menuBar().actions():
        if top.menu() and top.text() == 'Settings':
            setting = next((a for a in top.menu().actions() if a.text() in ('Preferences…', 'Settings…')), None)
            if setting: result['settings'] = setting
    if module == 'hub':
        result.update({'launch:' + mid: button for mid, button in getattr(hub, 'module_tiles', {}).items()})
        return result
    for key, attr in (('search', 'search'), ('items', 'grid'), ('items', 'table'),
                      ('inputs', 'inputs'), ('operation', 'operation'), ('process', 'run_action'),
                      ('references', 'reference_action'), ('organize', 'organize_action'),
                      ('report', 'report_action'), ('export', 'export_action'),
                      ('import', 'import_action'), ('add', 'add_button'),
                      ('bibliography', 'bibliography_action'), ('discovery', 'discovery_button'),
                      ('relationships', 'related_button')):
        obj = getattr(panel, attr, None)
        if obj is not None and hasattr(obj, 'isEnabled') and key not in result: result[key] = obj
    for name in ('grid', 'table'):
        view = getattr(panel, name, None)
        if view is not None and view.isVisible(): result['items'] = view; break
    actions = getattr(getattr(panel, 'item_actions', None), 'actions', {}) or getattr(panel, 'actions', {})
    if not isinstance(actions, dict): actions = {}
    if module == 'paperinator':
        for key, source in (('edit', 'edit'), ('files', 'versions')):
            obj = getattr(panel, 'item_buttons', {}).get(source)
            if obj: result[key] = obj
    for key in ('add', 'edit', 'attach', 'import', 'export'):
        if key in actions and actions[key].isVisible(): result[key] = actions[key]
    if module == 'organizeinator':
        for key in ('add', 'edit', 'attach', 'import'): result.pop(key, None)
    return result


def tasks(module):
    if module == 'hub':
        return (('Launch a module', ('launch:coininator',), 'Choose a module tile. Its normal launch and prerequisites remain in effect.'),)
    if module == 'documentinator':
        return (('Prepare a document operation', ('add', 'inputs', 'operation'), 'Add synthetic input files, inspect their order and choose an operation. Verify the output folder and run Process files yourself when ready.'),
                ('Inspect processing and exports', ('process', 'export'), 'Review the resulting job status and errors; export only after inspecting which jobs succeeded.'))
    if module == 'organizeinator':
        return (('Review file references', ('references',), 'Review the isolated practice files or explicitly selected real folders; do not apply moves until the preview is understood.'),
                ('Preview organization', ('organize',), 'Choose input folders and verify every proposed destination and conflict. Applying a batch is a separate explicit action.'),
                ('Find a record', ('search', 'items'), 'Search for a known record, inspect it, then clear filters.'))
    common = (('Add an item', ('add',), 'Fill required fields in the editor and save explicitly. Verify that the saved item appears in the collection; canceling an editor does not complete the task.'),
            ('Find an item', ('search', 'items'), 'Type part of a known title, select a result and inspect the details. Clear filters afterward.'),
            ('Review an import', ('import',), 'Choose supported files and review preview, duplicates and Copy/Move/Link handling. Cancel if you only want to inspect; do not claim an import succeeded until its summary confirms it.'),
            ('Create a report or export', ('report', 'export'), 'Choose scope and fields, inspect the preview and save only the intended data. Verify the output; a report is not a backup.'))

    if module in ('coininator', 'currencyinator', 'stampinator'):
        extra = (('Explore related collections', ('discovery',), 'Select country, exact year or inclusive From/To dates. Choose categories and items; unavailable options remain greyed out. Confirm viewing only the intended Owned items, then verify destination filters.'),)
    elif module in ('bookinator', 'movieinator', 'musicinator'):
        extra = (('Review media relationships', ('items', 'relationships'), 'Select a record, review suggestions or saved links and confirm changes explicitly. Check digital availability before reading or playing; direct book/music links need no movie.'),)
    elif module == 'paperinator':
        extra = (('Preview citations and a bibliography', ('items', 'bibliography'), 'Check the intended research items, select project and style, and preview the bibliography. Writer connections and document insertions remain explicit. Verify the resulting references and save the document yourself.'),
                 ('Manage document versions', ('items', 'files'), 'Select a research item and inspect its versions and files. Verify the target version and retained originals before attaching a document.'))
    else:
        extra = ()
    edit = (('Edit an item', ('items', 'edit'), 'Select the intended record, edit metadata and save explicitly. Verify the displayed result. Discard or Cancel must retain their normal behavior.'),)
    attachments = () if module == 'paperinator' else (('Attach files', ('items', 'attach'), 'Select the intended item or checked items, review supported files and verify which records received attachments. Keep source-file handling explicit.'),)
    return common + edit + attachments + extra
