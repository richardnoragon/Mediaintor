"""Read-only, bounded connection probes. Never include server errors or secrets in results."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener
from .online_metadata import origin
from .source_metadata import NoRedirect, parse_page

CREDENTIALS = {'google': 'Google Books API key (optional)', 'movie': 'TMDb API read access token',
               'coin': 'Numista API key', 'banknote': 'Numista API key'}


def checked(get, field):
    def request(url):
        value=get(url)
        if not isinstance(value,dict) or field not in value or value.get('error'):
            raise ValueError('Unexpected API response')
        return value
    return request


def probe(module, provider, credential='', url=''):
    try:
        if url:
            origin(url)
            with build_opener(NoRedirect()).open(Request(url, headers={
                    'User-Agent': 'Media-inator metadata connection test/1.0', 'Accept': 'text/html'}), timeout=15) as response:
                data = response.read(3_000_001)
            if len(data) > 3_000_000:
                return 'Website responded, but its page exceeds the 3 MB test limit.'
            if provider == 'structured':
                records = parse_page(module, data.decode('utf-8', errors='replace'), url)
                return f'Website reachable; {len(records)} compatible metadata record(s) found. No credentials sent.'
            return 'Website reachable. No credentials sent; this does not verify an automatic metadata connector.'
        if provider in CREDENTIALS:
            if not credential and provider != 'google':
                return 'Enter the required API credential before testing.'
            if credential and (not credential.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in credential)):
                return 'The API credential contains invalid characters.'
        if provider in ('openlibrary', 'google'):
            from .book_metadata_download import search, fetch
            search('Google Books' if provider == 'google' else 'Open Library', 'history', get=checked(fetch,'totalItems' if provider=='google' else 'docs'), api_key=credential)
        elif provider in ('coin', 'banknote'):
            from .coin_metadata import Numista, search
            from .source_metadata import banknote_search
            client = Numista(credential)
            try:
                (banknote_search if provider == 'banknote' else search)('France', checked(client.get,'types'))
            finally:
                client.key = ''
        elif provider in ('movie', 'music', 'paper', 'stamp'):
            from .download_metadata import Client
            from .metadata_sources import search
            client = Client(credential)
            try:
                search(provider, 'history', checked(client.get,{'movie':'results','music':'releases','paper':'message','stamp':'search'}[provider]))
            finally:
                client.token = ''
        else:
            return 'Enter a source-page URL in Additional websites, then test that line.'
        return 'Metadata API responded successfully.' + (' The supplied credential was accepted for this request.' if credential else ' No credential required for this request.') + ' Artwork and other API operations are not tested.'
    except HTTPError as exc:
        code = exc.code; exc.close()
        return {401: 'Authentication failed. Check the credential.', 403: 'Access denied. Check credentials and API permissions.',
                429: 'Rate limit or quota reached. Try later.'}.get(code, f'Connection test failed (HTTP {code}).')
    except (TimeoutError, URLError):
        return 'Connection failed or timed out. Check the address, network and TLS certificate.'
    except Exception:
        # Provider exceptions can contain query-string keys, server bodies or URLs.
        return 'Test failed. Check the address, credentials, API permissions and quota. The response may be invalid or require a redirect; use the final HTTPS address.'
