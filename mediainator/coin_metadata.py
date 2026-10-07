"""Numista read-only catalog adapter; never imports private collection data."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

from .collection_specs import SPECS, validate_fields

PERSONAL = {'status', 'notes', 'tags', 'rating', 'acquired', 'acquisition_source', 'price', 'price_currency', 'grade', 'grading_service', 'certificate', 'quantity', 'location'}
ALLOWED = {'title'} | {f.key for f in SPECS['coininator'].fields} - PERSONAL


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Numista redirected the request; no credentials were forwarded.')


class Numista:
    def __init__(self, key):
        self.key = key.strip()

    def get(self, path):
        if not self.key: raise ValueError('Enter your Numista API key. It is used only in this dialog.')
        if not self.key.isascii() or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in self.key):
            raise ValueError('The API key contains invalid characters.')
        if not re.fullmatch(r'/types(?:/\d+(?:/issues)?)?(?:\?[^\r\n]*)?', path):
            raise ValueError('Invalid catalog request.')
        request = Request('https://api.numista.com/v3' + path,
                          headers={'Numista-API-Key': self.key, 'Accept': 'application/json', 'User-Agent': 'Coin-inator/1.0'})
        try:
            with build_opener(NoRedirect()).open(request, timeout=15) as response:
                data = response.read(2_000_001)
            if len(data) > 2_000_000: raise ValueError('Numista response is too large.')
            result = json.loads(data)
            if isinstance(result, dict) and result.get('error_message'):
                raise ValueError('Numista could not complete the request. Check your access and quota.')
            return result
        except HTTPError as exc:
            exc.close()
            messages = {401: 'Numista API key is missing or invalid.', 403: 'Numista access is not permitted for this API key.',
                        404: 'Coin type was not found.', 429: 'Numista quota or rate limit reached. Try again later.'}
            raise ValueError(messages.get(exc.code, f'Numista request failed (HTTP {exc.code}).')) from None


def text(value):
    if isinstance(value, dict): return text(value.get('text') or value.get('name'))
    if isinstance(value, list): return '; '.join(filter(None, (text(v) for v in value)))
    return str(value).strip() if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ''


def search(query, get):
    query = query.strip()
    if not query: raise ValueError('Enter a country, denomination, coin name or N# type ID.')
    if len(query) > 500: raise ValueError('Use a search query of at most 500 characters.')
    match = re.fullmatch(r'(?:N#\s*)?(\d+)', query, re.I)
    if match:
        values = [get('/types/' + match[1] + '?lang=en')]
    else:
        result = get('/types?' + urlencode(dict(q=query, category='coin', count=30, lang='en')))
        values = result.get('types', [])
    return [v for v in values if isinstance(v, dict) and str(v.get('id', '')).isdigit() and v.get('category', 'coin') == 'coin']


def normalize(value):
    if value.get('category', 'coin') != 'coin': raise ValueError('This catalog entry is not a coin.')
    identity = str(value.get('id', ''))
    if not identity.isdigit(): raise ValueError('Missing Numista type identity.')
    fields = {key: text(value.get(key)) for key in ('title', 'composition', 'weight', 'diameter', 'thickness', 'shape', 'mints')}
    fields['country'] = text(value.get('issuer'))
    denomination = value.get('value') or {}
    fields['denomination'] = text(denomination)
    fields['currency'] = text(denomination.get('currency')) if isinstance(denomination, dict) else ''
    fields['years'] = ' – '.join(dict.fromkeys(text(value.get(k)) for k in ('min_year', 'max_year') if value.get(k) is not None))
    fields['catalogue'] = '; '.join(filter(None, ((' '.join(filter(None, (text(r.get('catalogue')), text(r.get('number')))))) for r in value.get('references', []) if isinstance(r, dict))))
    designers = []
    for side in ('obverse', 'reverse', 'edge'):
        data = value.get(side) or {}
        if isinstance(data, dict):
            fields[side] = '\n'.join(filter(None, (text(data.get('description')), text(data.get('lettering')))))
            designers.extend(filter(None, (text(data.get('engravers')), text(data.get('designers')))))
            if side != 'edge': fields[side + '_url'] = text(data.get('picture'))
    fields['designer'] = '; '.join(dict.fromkeys(designers))
    fields.update(numista_id=identity, source_url='https://en.numista.com/catalogue/pieces' + identity + '.html',
                  metadata_source='Numista', metadata_downloaded=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    fields = {k: v for k, v in fields.items() if v != ''}
    # Validate provider data before presenting it; reject, never silently truncate.
    validate_fields(SPECS['coininator'], dict(fields, title=fields.get('title') or 'Coin'))
    return fields


def details(identity, get):
    identity = str(identity)
    if not identity.isdigit(): raise ValueError('Invalid Numista type ID.')
    return normalize(get('/types/' + identity + '?lang=en'))


def combine(existing, incoming, mode, choices=None):
    if mode not in ('keep', 'overwrite', 'merge'): raise ValueError('Unknown metadata choice.')
    if set(incoming) - ALLOWED: raise ValueError('Downloaded metadata cannot change personal collection fields.')
    result = deepcopy(existing); conflicts = []; choices = choices or {}
    if mode == 'keep': return result, conflicts
    for key, value in incoming.items():
        if value is None or value == '': continue
        old = existing.get(key, '')
        if mode == 'overwrite' or old in ('', None) or str(old) == str(value) or choices.get(key) == 'incoming': result[key] = value
        elif choices.get(key) != 'existing': conflicts.append(key)
    return result, conflicts


def issues(identity, get):
    identity = str(identity)
    if not identity.isdigit(): raise ValueError('Invalid Numista type ID.')
    result = get('/types/' + identity + '/issues?lang=en')
    values = result if isinstance(result, list) else result.get('issues', [])
    return [v for v in values if isinstance(v, dict) and str(v.get('id', '')).isdigit()]


def issue_fields(issue):
    return {k: v for k, v in dict(issue_id=text(issue.get('id')), year=text(issue.get('year')),
        mint_mark=text(issue.get('mint_letter') or issue.get('mint_mark')), mintage=text(issue.get('mintage')),
        issue_comments=text(issue.get('comment') or issue.get('comments'))).items() if v != ''}
