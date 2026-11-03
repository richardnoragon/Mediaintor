"""Read-only catalog discovery and profile-scoped, reciprocal media relationships.

Catalogs are never initialized or migrated here. Only MediaLinks.sqlite is written.
"""
from contextlib import closing
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

MODULES = ('bookinator', 'movieinator', 'musicinator')
AUDIO = frozenset('mp3 m4a m4b aac flac ogg oga opus wav aiff aif wma ape alac wv mka'.split())
VIDEO = frozenset('mkv mp4 avi mov m4v webm mpg mpeg wmv ts m2ts'.split())
EBOOK = frozenset('epub pdf mobi azw azw3 kfx txt rtf doc docx odt html htm cbz cbr djvu fb2 lit lrf pdb'.split())
TYPES = ('Soundtrack', 'Score', 'Song', 'Film adaptation', 'Novelization', 'Inspired by',
         'Music mentioned in book', 'Reading playlist', 'Related')


def readonly(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    return db


def accessible(path):
    try:
        return Path(path).is_file() and os.access(path, os.R_OK)
    except OSError:
        return False


@dataclass(frozen=True)
class MediaFile:
    path: str
    title: str = ''
    duration: float | None = None


@dataclass
class MediaItem:
    module: str
    catalog: str
    id: str
    title: str
    kind: str
    parent: str = ''
    series: str = ''
    series_id: str = ''
    subtitle: str = ''
    copies: dict = field(default_factory=dict)  # label -> ordered MediaFile tuples
    expected: dict = field(default_factory=dict)
    members: tuple = ()
    availability_cache: dict | None = field(default=None, repr=False)

    @property
    def key(self):
        return json.dumps([self.module, self.catalog, self.kind, self.id], ensure_ascii=False)

    @property
    def playable(self):
        if self.availability_cache is not None:
            return self.availability_cache
        return {k: tuple(f for f in v if accessible(f.path)) for k, v in self.copies.items()
                if any(accessible(f.path) for f in v)}

    @property
    def available(self):
        return bool(self.playable)

    @property
    def incomplete(self):
        return self.kind == 'album' and self.available and any(
            len(files) < self.expected.get(label, len(self.copies[label]))
            for label, files in self.playable.items())

    @property
    def status(self):
        return 'Unavailable' if not self.available else 'Incomplete' if self.incomplete else 'Available'

    def snapshot(self):
        return dict(module=self.module, catalog=self.catalog, id=self.id, title=self.title,
                    kind=self.kind, parent=self.parent, series=self.series, series_id=self.series_id, subtitle=self.subtitle)


def item_from_snapshot(value):
    if not isinstance(value, dict):
        raise ValueError('Invalid related-media record.')
    fields = {'module', 'catalog', 'id', 'title', 'kind', 'parent', 'series', 'series_id', 'subtitle'}
    if set(value) - fields or any(not isinstance(v, str) or len(v) > 20000 for v in value.values()):
        raise ValueError('Invalid related-media record fields.')
    if not all(value.get(k) for k in ('module', 'catalog', 'id', 'title', 'kind')):
        raise ValueError('Incomplete related-media record.')
    allowed = {'bookinator': ('book', 'series'), 'movieinator': ('movie',), 'musicinator': ('album', 'track')}
    if value['kind'] not in allowed.get(value['module'], ()):
        raise ValueError('Invalid related-media record type.')
    return MediaItem(**value)


def _tables(db):
    return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _hidden(db, scope=''):
    return {r[0] for r in db.execute('SELECT item FROM item_trash WHERE scope=?', (scope,))} if 'item_trash' in _tables(db) else set()


def _attachments(db, item, extensions, scope=''):
    if 'item_attachments' not in _tables(db):
        return ()
    return tuple(MediaFile(r[0], Path(r[0]).stem) for r in db.execute(
        'SELECT path FROM item_attachments WHERE scope=? AND item=? ORDER BY name', (scope, item))
        if Path(r[0]).suffix.lower().lstrip('.') in extensions)


def read_movies(path):
    with closing(readonly(path)) as db:
        meta = dict(db.execute('SELECT key,value FROM meta'))
        if meta.get('schema') != '3' or 'movies' not in _tables(db):
            raise ValueError('Unsupported Movie catalog; open it in Movie-inator first.')
        uid = meta['catalog_uuid']; hidden = _hidden(db); items = []
        for row in db.execute('SELECT * FROM movies'):
            if row['id'] in hidden:
                continue
            item = MediaItem('movieinator', uid, row['id'], row['title'], 'movie',
                             subtitle=str(row['year'] or '') + ' ' + row['original_title'])
            for c in db.execute('SELECT c.*,e.label FROM copies c JOIN editions e ON e.id=c.edition_id WHERE e.movie_id=? ORDER BY c.id', (row['id'],)):
                if c['kind'] == 'file' and c['path']:
                    item.copies[c['label'] + ' · ' + c['id']] = (MediaFile(c['path'], item.title),)
            for f in _attachments(db, item.id, VIDEO):
                item.copies['Attachment · ' + f.path] = (f,)
            items.append(item)
        return items


def _track_files(track, files):
    # Position is authoritative when tagged; title is a fallback for unnumbered files.
    def matches(f):
        if f['number'] is not None and track['number'] is not None:
            return (f['disc'] or 1) == track['disc'] and f['number'] == track['number']
        return normalize(f['title']) == normalize(track['title']) and bool(normalize(track['title']))
    return tuple(MediaFile(f['path'], track['title'], f['duration']) for f in files if matches(f))


def read_music(path):
    with closing(readonly(path)) as db:
        meta = dict(db.execute('SELECT key,value FROM meta'))
        if meta.get('schema') != '3' or meta.get('kind') != 'music':
            raise ValueError('Unsupported Music catalog; open it in Music-inator first.')
        uid = meta['catalog_uuid']; hidden = _hidden(db); items = []
        for row in db.execute('SELECT * FROM albums'):
            if row['id'] in hidden:
                continue
            album = MediaItem('musicinator', uid, row['id'], row['title'], 'album',
                              subtitle=', '.join(json.loads(row['artists'])) + ' ' + str(row['year'] or ''))
            tracks = []
            for edition in db.execute('SELECT * FROM editions WHERE album_id=? ORDER BY position,id', (album.id,)):
                edition_tracks = list(db.execute('SELECT * FROM tracks WHERE edition_id=? ORDER BY disc,position,number,id', (edition['id'],)))
                copies = []
                for c in db.execute("SELECT * FROM copies WHERE edition_id=? AND kind='digital' ORDER BY id", (edition['id'],)):
                    files = list(db.execute('SELECT * FROM files WHERE copy_id=? ORDER BY disc,position,number,path', (c['id'],)))
                    label = edition['label'] + ' · ' + (c['quality'] or 'Digital') + ' · ' + c['id']
                    album.copies[label] = tuple(MediaFile(f['path'], f['title'], f['duration']) for f in files)
                    album.expected[label] = max(len(edition_tracks), len(files))
                    copies.append((label, files))
                if not edition_tracks:
                    for label, files in copies:
                        for f in files:
                            item = MediaItem('musicinator', uid, 'file:' + f['id'], f['title'] or Path(f['path']).stem,
                                             'track', parent=album.id, subtitle=album.title + ' · ' + edition['label'])
                            item.copies[label] = (MediaFile(f['path'], item.title, f['duration']),)
                            tracks.append(item)
                for t in edition_tracks:
                    item = MediaItem('musicinator', uid, t['id'], t['title'], 'track', parent=album.id,
                                     subtitle=album.title + ' · ' + edition['label'] + f" · {t['disc']}-{t['number'] or '?'}")
                    item.copies = {label: _track_files(t, files) for label, files in copies}
                    tracks.append(item)
            for f in _attachments(db, album.id, AUDIO):
                album.copies['Attachment · ' + f.path] = (f,)
            items.extend([album, *tracks])
        return items


def read_books(root, book_database=None):
    root = Path(root)
    with closing(readonly(root / 'metadata.db')) as db:
        uid = str(db.execute('SELECT uuid FROM library_id LIMIT 1').fetchone()[0])
        hidden = set(); scope = json.dumps([str(root.resolve()), uid])
        if book_database and Path(book_database).is_file():
            with closing(readonly(book_database)) as personal:
                hidden = _hidden(personal, scope)
        items = []; series = {}
        tables = _tables(db)
        columns = {r[1] for r in db.execute('PRAGMA table_info(books)')}
        order = ' ORDER BY series_index,title,id' if 'series_index' in columns else ' ORDER BY id'
        for r in db.execute('SELECT id,uuid,title,path FROM books' + order):
            if r['uuid'] in hidden:
                continue
            names = list(db.execute('SELECT s.name,s.id FROM series s JOIN books_series_link l ON l.series=s.id WHERE l.book=?', (r['id'],)))
            item = MediaItem('bookinator', uid, r['uuid'], r['title'], 'book',
                             parent=str(r['id']), series=names[0][0] if names else '',
                             series_id=str(names[0][1]) if names else '')
            if {'authors', 'books_authors_link'} <= tables:
                item.subtitle = ', '.join(x[0] for x in db.execute(
                    'SELECT a.name FROM authors a JOIN books_authors_link l ON l.author=a.id WHERE l.book=?', (r['id'],)))
            for data in db.execute('SELECT format,name FROM data WHERE book=? ORDER BY format', (r['id'],)):

                ext = data['format'].lower()
                if ext in EBOOK | AUDIO:
                    file = root / r['path'] / (data['name'] + '.' + ext)
                    # Calibre-managed paths must remain within this library (registered links may resolve out).
                    if '..' not in Path(r['path']).parts and Path(data['name']).name == data['name']:
                        item.copies[data['format']] = (MediaFile(str(file), item.title),)
            if book_database and Path(book_database).is_file():
                with closing(readonly(book_database)) as personal:
                    for f in _attachments(personal, item.id, EBOOK | AUDIO, scope):
                        item.copies['Attachment · ' + f.path] = (f,)
            items.append(item)
            if item.series:
                series.setdefault((item.series_id, item.series), []).append(item)
        for (series_id, name), members in series.items():
            item = MediaItem('bookinator', uid, series_id, name, 'series', members=tuple(x.key for x in members))
            item.copies = {m.title + ' · ' + label: files for m in members for label, files in m.copies.items()}
            items.append(item)
        return items


def normalize(text):
    import unicodedata
    text = ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))
    text = re.sub(r'\b(original|motion|picture|soundtrack|score|music|from|the|film|album)\b', ' ', text)
    return ' '.join(re.findall(r'\w+', text))


def suggest(source, candidates):
    """Conservative title evidence, never an automatic saved relationship."""
    if not source.available:
        return []
    title = normalize(source.title)
    result = []
    for item in candidates:
        if item.module == source.module or not item.available:
            continue
        other = normalize(item.title)
        if not title or not other:
            continue
        score = SequenceMatcher(None, title, other).ratio()
        if title == other or score >= .82 or (min(len(title), len(other)) >= 6 and (title in other or other in title)):
            result.append((item, 'Similar title; verify year, edition and relationship.'))
    return result


class LinkStore:
    def __init__(self, path, profile):
        self.path, self.profile = Path(path), str(profile)

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=5)
        db.execute('PRAGMA busy_timeout=5000')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        tables = _tables(db)
        if version not in (0, 1) or (tables and 'media_links' not in tables):
            db.close()
            raise ValueError('Unsupported relationship database; it was not changed.')
        db.execute('CREATE TABLE IF NOT EXISTS media_links(id TEXT PRIMARY KEY,profile TEXT NOT NULL,source TEXT NOT NULL,target TEXT NOT NULL,type TEXT NOT NULL,source_snapshot TEXT NOT NULL,target_snapshot TEXT NOT NULL,UNIQUE(profile,source,target,type))')
        db.execute('PRAGMA user_version=1')
        db.execute('CREATE INDEX IF NOT EXISTS media_links_profile ON media_links(profile)')
        db.commit()
        return db

    def save(self, source, target, relation, link_id=None):
        if source.module == target.module or source.module not in MODULES or target.module not in MODULES:
            raise ValueError('Choose records from different media modules.')
        if relation not in TYPES:
            raise ValueError('Choose a relationship type.')
        with closing(self.connect()) as db, db:
            if link_id:
                changed = db.execute('UPDATE media_links SET source=?,target=?,type=?,source_snapshot=?,target_snapshot=? WHERE id=? AND profile=?',
                    (source.key, target.key, relation, json.dumps(source.snapshot()), json.dumps(target.snapshot()), link_id, self.profile)).rowcount
                if not changed:
                    raise ValueError('The relationship was removed elsewhere; refresh the list.')
            else:
                # A reciprocal UI must not create the same relationship twice.
                found = db.execute('SELECT id FROM media_links WHERE profile=? AND type=? AND ((source=? AND target=?) OR (source=? AND target=?))',
                    (self.profile, relation, source.key, target.key, target.key, source.key)).fetchone()
                if found:
                    return found[0]
                link_id = str(uuid4())
                db.execute('INSERT INTO media_links VALUES(?,?,?,?,?,?,?)',
                    (link_id, self.profile, source.key, target.key, relation, json.dumps(source.snapshot()), json.dumps(target.snapshot())))
        return link_id

    def links(self, source):
        if not self.path.exists():
            return []
        keys = {source.key}
        if source.kind == 'book' and source.series:
            keys.add(MediaItem('bookinator', source.catalog, source.series_id or source.series, source.series, 'series').key)
        with closing(self.connect()) as db:
            rows = db.execute('SELECT id,source,target,type,source_snapshot,target_snapshot FROM media_links WHERE profile=?', (self.profile,)).fetchall()
        result = []
        for lid, a, b, relation, sa, sb in rows:
            if a in keys or b in keys:
                target = json.loads(sb if a in keys else sa)
                result.append(dict(id=lid, source=json.loads(sa), target=json.loads(sb), item=target, type=relation,
                                   inherited=source.key not in (a, b)))
        return result

    def remove(self, link_id):
        with closing(self.connect()) as db, db:
            db.execute('DELETE FROM media_links WHERE id=? AND profile=?', (link_id, self.profile))
