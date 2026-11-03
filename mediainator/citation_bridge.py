"""Writer's data-only subprocess boundary. stdin JSON -> stdout JSON; no network."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys
from .citations import item_record, render, missing_fields
from .paper_store import PaperStore


class CitationStore(PaperStore):
    """Writer can read current libraries but cannot migrate or modify their databases."""
    def _read(self):
        if not self.path.is_file(): return None
        db = sqlite3.connect(self.path.resolve().as_uri() + '?mode=ro', uri=True, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            self._check_meta(db)
            db.execute('PRAGMA query_only=ON')
            return db
        except Exception:
            db.close(); raise


def book_records(root):
    """Consistent read-only Calibre snapshot. Never opens Calibre against the source."""
    path = Path(root).resolve(strict=True) / 'metadata.db'
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=5)) as source:
        with closing(sqlite3.connect(':memory:')) as db:
            source.backup(db)
            result = []
            for key, uuid, title, date in db.execute('SELECT id, uuid, title, pubdate FROM books'):
                r = {'id': str(uuid), 'type': 'book', 'title': title}
                authors = db.execute('SELECT a.name FROM authors a JOIN books_authors_link l ON l.author=a.id WHERE l.book=? ORDER BY l.id', (key,)).fetchall()
                from .citations import person
                r['author'] = [person(a[0].replace('|', ',')) for a in authors]
                if date and date[:4].isdigit() and int(date[:4]) > 101:
                    r['issued'] = {'date-parts': [[int(date[:4])]]}
                publisher = db.execute('SELECT p.name FROM publishers p JOIN books_publishers_link l ON l.publisher=p.id WHERE l.book=?', (key,)).fetchone()
                if publisher: r['publisher'] = publisher[0]
                for scheme, value in db.execute('SELECT type,val FROM identifiers WHERE book=?', (key,)):
                    field = {'isbn': 'ISBN', 'doi': 'DOI', 'url': 'URL'}.get(scheme.lower())
                    if field: r[field] = value
                result.append(r)
            return result


def library_records(connection):
    store = CitationStore(connection['root'], connection['profile_id'])
    if not connection.get('library_uuid') or store.library_uuid() != connection['library_uuid']:
        raise ValueError('The connected library is missing or has a different identity. Reconnect it in Paperinator.')
    library = store.load()
    books, records = {}, []
    for item in library.items:
        link = item.catalog_metadata.get('bookinator_link')
        if link:
            root = link['root']
            if root not in books: books[root] = {r['id']: r for r in book_records(root)}
            if link['uuid'] not in books[root]:
                raise ValueError(f'Linked Bookinator source is unavailable: {item.title}')
            record = deepcopy(books[root][link['uuid']]); record['id'] = 'paper:' + item.id
        else:
            record = item_record(item)
        records.append(record)
    projects = [{'id': p.id, 'name': p.name, 'ids': ['paper:' + i for i in p.item_ids]}
                for p in library.projects]
    return records, projects


def execute(request):
    connection = request.get('connection')
    records = deepcopy(request.get('records', []))
    warnings = []
    projects = []
    if connection:
        latest, projects = library_records(connection)
        by_id = {r['id']: r for r in latest}
        for old in records:
            if old['id'] not in by_id:
                warnings.append('Source removed from library; retained embedded reference: ' + old['title'])
                by_id[old['id']] = old
        records = list(by_id.values())
    if request.get('action') == 'catalog':
        return dict(records=records, projects=projects)
    uncited = request.get('uncited', [])
    scope = request.get('bibliography_scope', {})
    if connection and scope.get('kind') == 'project':
        project = next((p for p in projects if p['id'] == scope.get('id')), None)
        if project is None: raise ValueError('The bibliography project is unavailable. Choose its sources again in Writer.')
        uncited = project['ids']
    result = render(records, request.get('clusters', []), request.get('style', 'apa'), uncited)
    used = {str(i['id']) for c in request.get('clusters', []) for i in c['citationItems']} | set(uncited)
    records = [r for r in records if r['id'] in used]
    for record in records:
        missing = missing_fields(record)
        if missing: warnings.append(record['title'] + ': missing ' + ', '.join(missing))
    result.update(records=records, warnings=warnings, uncited=uncited)
    return result


def main():
    try:
        request = json.loads(sys.stdin.read(20_000_001))
        print(json.dumps(execute(request), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'error': str(exc)})); return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
