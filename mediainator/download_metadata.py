"""Shared bounded transport and field-level review rules for catalog downloads."""
from copy import deepcopy
import json
import math
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

HOSTS = {'api.themoviedb.org', 'image.tmdb.org', 'musicbrainz.org', 'coverartarchive.org',
         'archive.org', 'api.crossref.org', 'www.wikidata.org', 'query.wikidata.org',
         'commons.wikimedia.org', 'upload.wikimedia.org'}
_lock = threading.Lock()
_last = {}


def allowed(url):
    p = urlsplit(url)
    host = p.hostname or ''
    return p.scheme == 'https' and not p.username and not p.password and p.port in (None, 443) and (host in HOSTS or host.endswith('.archive.org'))


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.has_header('Authorization') or not allowed(newurl):
            raise ValueError('Provider redirected to an unsupported address.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Client:
    def __init__(self, token='', cancelled=lambda: False):
        self.token, self.cancelled = token.strip(), cancelled

    def get(self, url, image=False):
        if not allowed(url): raise ValueError('Unsupported provider address.')
        if self.cancelled(): raise InterruptedError('Cancelled')
        host = urlsplit(url).hostname
        # Serialize request starts across dialogs in this module process.
        with _lock:
            delay = max(0, 1.05 - (time.monotonic() - _last.get(host, 0)))
            if delay: time.sleep(delay)
            if self.cancelled(): raise InterruptedError('Cancelled')
            _last[host] = time.monotonic()
        headers = {'User-Agent': 'Media-inator/0.1 (desktop catalog metadata)', 'Accept': 'application/json'}
        if host == 'api.themoviedb.org':
            if not self.token: raise ValueError('Enter a TMDb API read access token.')
            if not self.token.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in self.token): raise ValueError('Invalid API token characters.')
            headers['Authorization'] = 'Bearer ' + self.token
        limit = 8_000_000 if image else 3_000_000
        try:
            with build_opener(Redirects()).open(Request(url, headers=headers), timeout=15) as response:
                data = response.read(limit + 1)
            if len(data) > limit: raise ValueError('Provider response exceeds the download limit.')
            if self.cancelled(): raise InterruptedError('Cancelled')
            if image: return data
            result = json.loads(data)
            if not isinstance(result, dict): raise ValueError('Invalid provider response.')
            if result.get('error') or result.get('success') is False: raise ValueError('Provider rejected the request.')
            return result
        except HTTPError as exc:
            exc.close()
            messages = {401: 'API credentials were rejected.', 403: 'Provider access was denied.', 404: 'No matching record or artwork.', 429: 'Provider rate limit or quota reached. Try later.'}
            raise ValueError(messages.get(exc.code, f'Provider error (HTTP {exc.code}).')) from None


def validate_catalog_metadata(value):
    if not isinstance(value, dict): raise ValueError('Catalog details must be an object.')
    def check(obj, depth=0):
        if depth > 8: raise ValueError('Catalog details are too deeply nested.')
        if isinstance(obj, dict):
            if any(not isinstance(k, str) or len(k) > 100 for k in obj): raise ValueError('Invalid catalog detail key.')
            for v in obj.values(): check(v, depth + 1)
        elif isinstance(obj, list):
            for v in obj: check(v, depth + 1)
        elif isinstance(obj, str):
            if any(ord(c) < 32 and c not in '\n\t' for c in obj): raise ValueError('Invalid catalog detail text.')
        elif obj is not None and type(obj) not in (int, float, bool): raise ValueError('Invalid catalog detail value.')
        elif isinstance(obj, float) and not math.isfinite(obj): raise ValueError('Invalid catalog detail number.')
    check(value)
    if len(json.dumps(value, ensure_ascii=False)) > 150000: raise ValueError('Catalog details exceed the size limit.')
    return deepcopy(value)


ALLOWED = {
    'movie': {'title','original_title','year','runtime','directors','cast','genres','synopsis','cover','catalog_metadata'},
    'music': {'title','artists','additional_artists','year','genres','cover','catalog_metadata'},
    'paper': {'title','authors','year','venue','abstract','keywords','doi','identifiers','url','catalog_metadata'},
    'stamp': {'title','country','year','series','catalogue','denomination','currency','perforation','watermark','issue_date','theme','designer','printing','image_url','image_path','source_url','source_id','metadata_downloaded','metadata_source'},
}

from .source_metadata import ALLOWED as SOURCE_FIELDS, BANKNOTE_FIELDS
ALLOWED.update(SOURCE_FIELDS)
ALLOWED['currencyinator']=BANKNOTE_FIELDS


def flatten(record):
    result = {k: deepcopy(v) for k,v in record.items() if k != 'catalog_metadata'}
    result.update({'catalog_metadata.' + k: deepcopy(v) for k,v in record.get('catalog_metadata', {}).items()})
    return result


def expand(record):
    result = {}; extra = {}
    for k,v in record.items():
        if k.startswith('catalog_metadata.'): extra[k.split('.',1)[1]] = deepcopy(v)
        else: result[k] = deepcopy(v)
    if extra: result['catalog_metadata'] = extra
    return result


def combine(domain, existing, incoming, mode, choices=None):
    if mode not in ('keep','overwrite','merge'): raise ValueError('Unknown metadata policy.')
    if set(incoming) - ALLOWED[domain]: raise ValueError('Incoming metadata contains protected or unsupported fields.')
    if mode == 'keep': return deepcopy(existing), []
    old, new = flatten(existing), flatten(incoming); result = deepcopy(old); conflicts = []; choices = choices or {}
    for key,value in new.items():
        if value in (None, '', [], {}): continue
        previous = old.get(key)
        if mode == 'overwrite' or previous in (None, '', [], {}) or previous == value or choices.get(key) == 'incoming': result[key] = deepcopy(value)
        elif key in ('genres', 'keywords'):
            result[key] = list(dict.fromkeys([*previous, *value]))
        elif choices.get(key) != 'existing': conflicts.append(key)
    result = expand(result)
    if 'catalog_metadata' in existing: result.setdefault('catalog_metadata', {})
    return result, conflicts


def display(value):
    if isinstance(value, dict): return '\n'.join(k.replace('_',' ').title() + ': ' + display(v) for k,v in value.items())
    if isinstance(value, (list,tuple)): return '\n'.join(display(v) for v in value)
    return '' if value is None else str(value)
