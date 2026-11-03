"""Local, profile-scoped discovery across owned collectible catalogs."""
from dataclasses import dataclass
import re
import unicodedata

MODULES = ('coininator', 'currencyinator', 'stampinator')
LABELS = dict(zip(MODULES, ('Coins', 'Currency', 'Stamps')))


def country_key(value):
    key = ' '.join(unicodedata.normalize('NFKC', str(value)).casefold().strip().split())
    compact = re.sub(r'[.\s]', '', key)
    aliases = {'us': 'united states', 'usa': 'united states',
               'united states of america': 'united states',
               'uk': 'united kingdom',
               'united kingdom of great britain and northern ireland': 'united kingdom'}
    return aliases.get(compact, aliases.get(key, key))


def date_range(fields):
    # A known specimen year takes precedence over the broader type range.
    for value in (fields.get('year', ''), fields.get('years', '')):
        value = str(value).strip()
        match = re.fullmatch(r'(\d{1,4})(?:\s*[-–—/]\s*(\d{1,4}))?', value)
        if match:
            lo, hi = int(match[1]), int(match[2] or match[1])
            if 1 <= lo <= hi <= 9999:
                return lo, hi
    return None


@dataclass(frozen=True)
class Record:
    module: str
    item: object

    @property
    def key(self):
        return self.module, self.item.id


def matching(records, categories=(), country='', start=None, end=None):
    return tuple(r for r in records if r.item.fields.get('status') == 'Owned'
                 and not r.item.trashed and (not categories or r.module in categories)
                 and (not country or country_key(r.item.fields.get('country', '')) == country_key(country))
                 and (start is None and end is None or
                      date_range(r.item.fields) is not None
                      and date_range(r.item.fields)[1] >= (start or 1)
                      and date_range(r.item.fields)[0] <= (end or 9999)))


def load_catalogs(hub):
    from .database_info import database_path
    from .collection_store import CollectionStore, CollectionError
    records, errors = [], []
    for module in MODULES:
        path = database_path(hub, module)
        if path is None or not path.exists():
            continue
        try:
            store = CollectionStore(path.parent, module, hub.state['profile_id'])
            records.extend(Record(module, i) for i in store.load() if i.fields.get('status') == 'Owned')
        except (CollectionError, OSError) as exc:
            errors.append(LABELS[module] + ': ' + str(exc))
    return tuple(records), errors


def validate_navigation(hub, module, ids, profile):
    if (profile != hub.state['profile_id'] or module not in MODULES
            or not isinstance(ids, list) or not ids or len(ids) > 10000
            or any(not isinstance(i, str) for i in ids)):
        raise ValueError('Invalid collectible navigation request.')


def receive_navigation(hub, module, ids, profile):
    validate_navigation(hub, module, ids, profile)
    if getattr(hub, 'closing', False):
        return
    if getattr(hub, 'host_module', None) not in (None, module):
        raise ValueError('Collectible destination does not match this module.')
    panel = getattr(hub, module, None) or hub.open_collection(module)
    if panel.busy() or not panel.review_editor():
        return
    if panel.store is None:
        raise ValueError('No collection catalog is configured for this module.')
    # Re-read outside Trash before resolving identities.
    panel.trash_view.setChecked(False)
    panel.reload()
    if panel.load_error:
        raise ValueError('The collection catalog is unavailable: ' + panel.load_error)
    available = {i.id for i in panel.items if i.fields.get('status') == 'Owned' and not i.trashed}
    chosen = available.intersection(ids)
    if not chosen:
        raise ValueError('The selected owned items are no longer available.')
    if panel.state.get('selected_' + module) not in chosen:
        panel.state['selected_' + module] = next(i.id for i in panel.items if i.id in chosen)
    panel.discovery_ids = chosen
    panel.clear_filters(preserve_discovery=True)
    panel.filter.setCurrentText('Owned')
    panel.discovery_note.setText(f'Showing {len(chosen)} selected collection items. Use Clear filters to show all items.')
    panel.discovery_note.show()
    panel.checked_ids = set(chosen)
    panel.render()
    hub.tabs.setCurrentWidget(panel)


def navigate(hub, module, ids):
    profile = hub.state['profile_id']
    validate_navigation(hub, module, ids, profile)
    if getattr(hub, 'host_module', None) and hub.host_module != module:
        service = getattr(hub, 'service', None)
        if not service or not service.clients:
            raise ValueError('Reopen the Hub to view items in another module.')
        service.broadcast(dict(event='collectible_navigate', module=module, ids=ids, profile=profile))
    else:
        receive_navigation(hub, module, ids, profile)
