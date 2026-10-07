"""Public book metadata adapters. Downloads never write to a library."""
import base64
import html
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

HOSTS = {'www.googleapis.com', 'books.google.com', 'openlibrary.org', 'covers.openlibrary.org'}


def fetch(url, image=False):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in HOSTS:
        raise ValueError('Provider returned an unsupported download address.')
    limit = 5_000_000 if image else 2_000_000
    with urlopen(Request(url, headers={'User-Agent': 'Book-inator/1.0 (desktop metadata lookup)'}), timeout=15) as response:
        final = urlsplit(response.url)
        if final.scheme != 'https' or final.hostname not in HOSTS:
            raise ValueError('Provider redirected to an unsupported address.')
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Provider response exceeds the download limit.')
    return data if image else json.loads(data)


def strings(values):
    return [v.strip() for v in values if isinstance(v, str) and v.strip()] if isinstance(values, list) else []


def google_record(item):
    v = item.get('volumeInfo', {})
    ids = {str(i['type']).lower(): i['identifier'] for i in v.get('industryIdentifiers', []) if i.get('identifier') and i.get('type')}
    ids['google'] = item['id']
    return dict(title=v.get('title', ''), subtitle=v.get('subtitle', ''), authors=strings(v.get('authors')),
                tags=strings(v.get('categories')), description=v.get('description', ''), publisher=v.get('publisher', ''),
                date=v.get('publishedDate', ''), language=v.get('language', ''), pages=v.get('pageCount'),
                identifiers=ids, cover=v.get('imageLinks', {}).get('thumbnail', '').replace('http://', 'https://', 1),
                source='Google Books', url='https://books.google.com/books?id=' + item['id'])


def search(provider, query, get=fetch, api_key=''):
    query = query.strip()
    if not query:
        raise ValueError('Enter an ISBN, title or author.')
    if provider == 'Google Books':
        parameters = {'q': query, 'maxResults': 20}
        isbn = re.sub(r'[\s-]', '', query)
        if re.fullmatch(r'(?:\d{9}[\dXx]|\d{13})', isbn): parameters['q'] = 'isbn:' + isbn
        if api_key.strip(): parameters['key'] = api_key.strip()
        value = get('https://www.googleapis.com/books/v1/volumes?' + urlencode(parameters))
        return [google_record(item) for item in value.get('items', []) if item.get('id')]
    if provider != 'Open Library':
        raise ValueError('Unknown metadata provider.')
    isbn = re.sub(r'[\s-]', '', query)
    if re.fullmatch(r'(?:\d{9}[\dXx]|\d{13})', isbn):
        edition = get('https://openlibrary.org/isbn/' + isbn + '.json')
        return [dict(title=edition.get('title', ''), authors=[], edition=edition['key'].rsplit('/', 1)[-1], source=provider, date=edition.get('publish_date', ''))]
    value = get('https://openlibrary.org/search.json?' + urlencode({'q': query, 'limit': 20, 'fields': 'key,title,author_name,edition_key,first_publish_year'}))
    return [dict(title=d.get('title', ''), authors=strings(d.get('author_name')), edition=edition,
                 source=provider, date=str(d.get('first_publish_year', ''))) for d in value.get('docs', []) for edition in d.get('edition_key', [])[:5]][:60]


def details(record, get=fetch):
    record = dict(record)
    if record['source'] == 'Open Library':
        edition = record['edition']
        if not re.fullmatch(r'OL\d+M', edition):
            raise ValueError('Invalid Open Library edition identifier.')
        v = get('https://openlibrary.org/books/' + edition + '.json')
        names = []
        for author in v.get('authors', [])[:8]:
            key = author.get('key', '')
            if re.fullmatch(r'/authors/OL\d+A', key):
                name = get('https://openlibrary.org' + key + '.json').get('name')
                if isinstance(name, str) and name.strip(): names.append(name.strip())
        if names: record['authors'] = names
        description = v.get('description', '')
        if isinstance(description, dict): description = description.get('value', '')
        work = {}
        if not description or not v.get('subjects'):
            works = v.get('works', [])
            key = works[0].get('key', '') if works else ''
            if re.fullmatch(r'/works/OL\d+W', key):
                work = get('https://openlibrary.org' + key + '.json')
        if not description:
            description = work.get('description', '')
            if isinstance(description, dict): description = description.get('value', '')
        record.update(title=v.get('title') or record['title'], subtitle=v.get('subtitle', ''),
                      publisher=', '.join(strings(v.get('publishers'))), date=v.get('publish_date', ''),
                      pages=v.get('number_of_pages'), description=description,
                      tags=strings(v.get('subjects') or work.get('subjects')), language=', '.join(i.get('key', '').rsplit('/', 1)[-1] for i in v.get('languages', [])),
                      identifiers={'openlibrary': edition}, url='https://openlibrary.org/books/' + edition)
        for key in ('isbn_10', 'isbn_13'):
            if strings(v.get(key)): record['identifiers'][key] = v[key][0]
        covers = v.get('covers', [])
        record['cover'] = 'https://covers.openlibrary.org/b/id/' + str(covers[0]) + '-L.jpg?default=false' if covers and isinstance(covers[0], int) and covers[0] > 0 else ''
        series = strings(v.get('series'))
        if series: record['series'] = series[0]
    record['retrieved'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    record['cover_data'] = None
    if record.get('cover'):
        try:
            data = get(record['cover'], image=True)
            from PyQt6.QtGui import QImage
            if QImage.fromData(data).isNull(): raise ValueError('Invalid cover image')
            record['cover_data'] = base64.b64encode(data).decode('ascii')
        except Exception as exc:
            record['warning'] = 'Cover unavailable; existing cover will be retained. ' + str(exc)
    return record


def incoming(record, include_details=True):
    """Map to supported Calibre fields, preserving edition facts in readable comments.

    Calibre has no standard subtitle/page-count fields. The explicit optional
    bibliographic block keeps these values and provenance without custom columns.
    """
    result = {}
    if record.get('title'):
        result['title'] = record['title'] + (': ' + record['subtitle'] if record.get('subtitle') else '')
    if record.get('authors'): result['authors'] = record['authors']
    if record.get('tags'):
        result['tags'] = list(dict.fromkeys(t.replace(',', ';') for t in record['tags']))
    if record.get('series'):
        result.update(series=record['series'], series_index=1.0)  # Explicitly reviewed in the editor.
    # Treat remote descriptions as text, never active HTML/images.
    description = html.escape(str(record.get('description') or '')).replace('\n', '<br>')
    if description: description = '<p>' + description + '</p>'
    if include_details:
        facts = [('Publisher', record.get('publisher')), ('Publication date', record.get('date')),
                 ('Language', record.get('language')), ('Page count', record.get('pages'))]
        facts += list(record.get('identifiers', {}).items())
        facts += [('Metadata source', record.get('source')), ('Source URL', record.get('url')), ('Downloaded (UTC)', record.get('retrieved'))]
        description += '<dl>' + ''.join('<dt>' + html.escape(str(k)) + '</dt><dd>' + html.escape(str(v)) + '</dd>' for k, v in facts if v not in (None, '')) + '</dl>'
    if description: result['comments'] = description
    if record.get('cover_data'): result['cover'] = record['cover_data']
    return result
