"""Local file organization with reviewable plans and durable per-file recovery."""
from contextlib import contextmanager
import hashlib
import os
import re
import shutil
import sqlite3
from pathlib import Path
from uuid import uuid4
from .collection_specs import DOCUMENTS, VIDEOS

AUDIO = {'.mp3', '.flac', '.aac', '.ogg', '.opus', '.wav', '.m4a', '.wma'}
COMPANIONS = {'.srt', '.ass', '.ssa', '.sub', '.idx', '.vtt', '.nfo', '.jpg', '.jpeg', '.png', '.webp'}
EPISODE = re.compile(r'^(.*?)\W*[sS](\d{1,2})[eE]\d{1,3}')


def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def analyze(source, destination, documents='By type', subtitles='Language suffixes', videos='Movies', music='Preserve folders', rules=(), protected=()):
    if documents not in ('By type', 'Flat', 'By name') or subtitles not in ('Language suffixes', 'Exact name') or videos not in ('Movies', 'Home Videos', 'Uncategorized') or music not in ('Preserve folders', 'Album'):
        raise ValueError('Invalid organization preferences.')
    if not str(source).strip() or not str(destination).strip(): raise ValueError('Choose both source and destination folders.')
    from .organize_library import require_unmanaged
    require_unmanaged(source,protected);require_unmanaged(destination,protected)
    source, destination = Path(source).resolve(strict=True), Path(destination).resolve()
    if not source.is_dir() or source == destination or destination.is_relative_to(source) or source.is_relative_to(destination):
        raise ValueError('Choose separate, non-overlapping source and destination folders.')
    paths = sorted(p for p in source.rglob('*') if p.is_file() and not p.is_symlink() and not any(q.is_symlink() for q in p.parents))
    targets = {}; groups = {}
    for p in paths:
        ext = p.suffix.lower(); stem = p.stem
        if ext in set(VIDEOS) | {'.wmv'}:
            match = EPISODE.match(stem)
            folder = (Path('Videos/TV Shows') / (match[1].strip(' ._-') or 'Unknown show') / ('Season ' + str(int(match[2]))) if match else Path('Videos') / videos / stem)
        elif ext in AUDIO:
            folder = Path('Music') / ((p.parent.relative_to(source) if music == 'Preserve folders' else Path(p.parent.name)) if p.parent != source else Path('Unsorted album'))
        elif ext in DOCUMENTS:
            kind = 'PDFs' if ext == '.pdf' else 'Spreadsheets' if ext in {'.xls','.xlsx','.ods'} else 'Presentations' if ext in {'.ppt','.pptx','.odp'} else 'Text' if ext in {'.txt','.md','.rtf'} else 'Office'
            folder = Path('Documents') / (kind if documents == 'By type' else stem if documents == 'By name' else '')
        else:
            continue
        targets[p] = destination / folder / p.name; groups[p] = str(p.parent / ('__album__' if ext in AUDIO else p.stem))
    ambiguous=set()
    for p in paths:
        if p in targets or p.suffix.lower() not in COMPANIONS: continue
        candidates = []
        for main, target in list(targets.items()):
            if main.parent != p.parent or main.suffix.lower() not in set(VIDEOS) | {'.wmv'} | AUDIO: continue
            name, stem = p.stem.casefold(), main.stem.casefold()
            match = name == stem or name in {stem+'-poster', stem+'-fanart', stem+'-cover'}
            if subtitles == 'Language suffixes': match = match or name.startswith(stem+'.')
            if main.suffix.lower() in AUDIO and name in {'cover','folder','front','back'}: match = True
            if match: candidates.append((target.parent / p.name, groups[main]))
        candidates = set(candidates)
        if len(candidates) == 1: targets[p], groups[p] = candidates.pop()
        elif len(candidates)>1:ambiguous.add(p)
    from .collection_specs import IMAGES
    for p in paths:
        if p in targets or p in ambiguous:continue
        category='Images' if p.suffix.lower() in IMAGES else 'Archives' if p.suffix.lower() in {'.zip','.7z','.rar','.tar','.gz'} else 'Documents/Ebooks' if p.suffix.lower() in {'.epub','.mobi','.azw3'} else None
        if category:targets[p]=destination/category/p.name;groups[p]=str(Path(category)/p.name)
    counts = {}
    for target in targets.values(): counts[str(target).casefold()] = counts.get(str(target).casefold(), 0) + 1
    rows = []
    for p in paths:
        target = targets.get(p)
        problem = 'Unclassified or ambiguous companion — left in place' if target is None else 'Destination already exists' if target.exists() else 'Multiple files share a destination' if counts[str(target).casefold()] > 1 else ''
        rows.append(dict(source=str(p), target=str(target) if target else '', group=groups.get(p,''), sha256=digest(p), problem=problem, ambiguous=p in ambiguous))
    # A conflict blocks all companions in the same group.
    blocked = {r['group'] for r in rows if r['problem'] and r['group']}
    for row in rows:
        if row['group'] in blocked and not row['problem']: row['problem'] = 'Related file has a destination conflict'
    if rules:
        from .organize_library import apply_rules
        rows=apply_rules(rows,source,destination,rules)
    return rows


class Organizer:
    def __init__(self, path):
        self.path = Path(path)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS organization_moves(batch TEXT,source TEXT,target TEXT,sha256 TEXT,mode TEXT,state TEXT, PRIMARY KEY(batch,source))')

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path)
        try:
            with db: yield db
        finally: db.close()

    def rows(self, batch):
        with self.connect() as db:
            return db.execute('SELECT source,target,sha256,mode,state FROM organization_moves WHERE batch=? ORDER BY rowid DESC', (batch,)).fetchall()

    def batches(self):
        with self.connect() as db:
            return [r[0] for r in db.execute('SELECT batch FROM organization_moves GROUP BY batch ORDER BY max(rowid) DESC')]

    def mark(self, batch, source, state):
        with self.connect() as db:
            db.execute('UPDATE organization_moves SET state=? WHERE batch=? AND source=?', (state,batch,str(source)))

    def execute(self, rows, mode='move', protected=()):
        if mode not in ('copy','move','link'): raise ValueError('Unknown file handling mode.')
        ready = [r for r in rows if not r['problem']]
        if not ready: raise ValueError('No files are ready to organize.')
        from .organize_library import require_unmanaged
        for r in ready:
            require_unmanaged(r['source'],protected);require_unmanaged(r['target'],protected)
            if Path(r['source']).is_symlink() or digest(r['source']) != r['sha256'] or os.path.lexists(r['target']):
                raise ValueError('Files changed after preview. Analyze again.')
        batch = str(uuid4())
        with self.connect() as db:
            db.executemany('INSERT INTO organization_moves VALUES(?,?,?,?,?,?)', [(batch,r['source'],r['target'],r['sha256'],mode,'planned') for r in ready])
        for r in ready:
            src, dst = Path(r['source']), Path(r['target'])
            dst.parent.mkdir(parents=True, exist_ok=True)
            if any(p.is_symlink() for p in dst.parents): raise ValueError('Destination contains a symbolic-link folder.')
            if src.is_symlink() or digest(src) != r['sha256']: raise ValueError('Source changed during execution.')
            if mode == 'link': dst.symlink_to(src)
            else:
                with src.open('rb') as incoming, dst.open('xb') as outgoing:
                    shutil.copyfileobj(incoming, outgoing); outgoing.flush(); os.fsync(outgoing.fileno())
                if digest(dst) != r['sha256']: raise ValueError('Copy verification failed; source retained.')
            self.mark(batch,src,'copied')
            if mode == 'move':
                if digest(src) != r['sha256']: raise ValueError('Source changed; both copies retained.')
                src.unlink()
            self.mark(batch,src,'done')
        return batch

    def undo(self, batch, protected=()):
        from .organize_library import require_unmanaged
        for source,target,*_ in self.rows(batch):
            require_unmanaged(source,protected);require_unmanaged(target,protected)
        for source,target,sha,mode,state in self.rows(batch):
            if state == 'undone': continue
            if state == 'planned': raise ValueError('Incomplete copy requires manual review; no files removed.')
            src,dst = Path(source),Path(target)
            if not os.path.lexists(dst):
                if src.is_file() and digest(src)==sha: self.mark(batch,src,'undone'); continue
                raise ValueError('A recorded file is missing; no replacement was made.')
            if mode == 'link':
                if not dst.is_symlink() or dst.readlink()!=src: raise ValueError('Link changed; undo stopped.')
            else:
                if dst.is_symlink() or digest(dst)!=sha: raise ValueError('Destination changed; undo stopped.')
                if mode == 'move' and not os.path.lexists(src):
                    src.parent.mkdir(parents=True,exist_ok=True)
                    if any(p.is_symlink() for p in src.parents): raise ValueError('Original folder contains a symbolic link.')
                    with dst.open('rb') as incoming, src.open('xb') as outgoing:
                        shutil.copyfileobj(incoming,outgoing);outgoing.flush();os.fsync(outgoing.fileno())
                if not src.is_file() or src.is_symlink() or digest(src)!=sha: raise ValueError('Original file changed; undo stopped.')
            dst.unlink();self.mark(batch,src,'undone')
