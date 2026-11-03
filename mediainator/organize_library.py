"""Reference-only intake index. No method here moves, edits or deletes a source file."""
from pathlib import Path
from contextlib import closing
import sqlite3,uuid,fnmatch,time
from .organize_core import digest,AUDIO
from .collection_specs import DOCUMENTS,VIDEOS,IMAGES


def classification(path):
    ext=Path(path).suffix.lower()
    if ext in DOCUMENTS:return 'Document'
    if ext in set(VIDEOS)|{'.wmv'}:return 'Video'
    if ext in AUDIO:return 'Music'
    if ext in IMAGES:return 'Image'
    if ext in {'.epub','.mobi','.azw3'}:return 'Ebook'
    if ext in {'.zip','.7z','.rar','.gz','.tar'}:return 'Archive'
    return 'Other'


def require_unmanaged(path,protected=()):
    path=Path(path).expanduser().resolve()
    for root in protected:
        root=Path(root).resolve()
        if path==root or path.is_relative_to(root) or root.is_relative_to(path):
            raise ValueError('Managed library or application storage is outside Organize-inator scope: '+str(root))
    # Also refuse unregistered library folders recognizable on disk.
    markers={'metadata.db','catalog.sqlite','library.sqlite','Bookinator.db','banknotes.sqlite','DocumentJobs.sqlite'}
    parents=[path if path.is_dir() else path.parent,*path.parents]
    for parent in parents:
        if any((parent/name).is_file() for name in markers):raise ValueError('Managed database detected; use a staging folder instead: '+str(parent))
    if path.is_dir():
        for entry in path.rglob('*'):
            if entry.name in markers and entry.is_file():raise ValueError('This folder contains a managed library: '+str(entry.parent))
    return path


class IntakeIndex:
    def __init__(self,path):self.path=Path(path)
    def connect(self):
        db=sqlite3.connect(self.path,timeout=5);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON')
        db.executescript('''CREATE TABLE IF NOT EXISTS intake_files(id TEXT PRIMARY KEY,path TEXT UNIQUE NOT NULL,sha256 TEXT,size INTEGER,category TEXT,tags TEXT,notes TEXT);
        CREATE TABLE IF NOT EXISTS intake_groups(id TEXT PRIMARY KEY,kind TEXT,name TEXT,UNIQUE(kind,name));
        CREATE TABLE IF NOT EXISTS intake_members(file TEXT REFERENCES intake_files(id) ON DELETE CASCADE,group_id TEXT REFERENCES intake_groups(id) ON DELETE CASCADE,PRIMARY KEY(file,group_id));
        CREATE TABLE IF NOT EXISTS intake_rules(id TEXT PRIMARY KEY,priority INTEGER,pattern TEXT,folder TEXT,age_days INTEGER,enabled INTEGER);''');return db
    def scan(self,folder,protected=()):
        root=require_unmanaged(folder,protected)
        if not root.is_dir():raise ValueError('Choose a staging folder.')
        records=[]
        for path in sorted(root.rglob('*')):
            if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents):continue
            before=path.stat();sha=digest(path);after=path.stat()
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('A file changed during scanning; scan again.')
            records.append((str(uuid.uuid4()),str(path.resolve()),sha,after.st_size,classification(path),'',''))
        with closing(self.connect()) as db,db:
            db.executemany('INSERT INTO intake_files VALUES(?,?,?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET sha256=excluded.sha256,size=excluded.size,category=excluded.category',records)
        return len(records)
    def files(self,query='',group=None):
        with closing(self.connect()) as db:
            records=[dict(r) for r in db.execute('SELECT * FROM intake_files ORDER BY path')]
            for row in records:row['groups']=[dict(r) for r in db.execute('SELECT g.* FROM intake_groups g JOIN intake_members m ON m.group_id=g.id WHERE m.file=?',(row['id'],))]
        return [r for r in records if (not query or query.casefold() in (r['path']+' '+r['category']+' '+r['tags']+' '+r['notes']+' '+str(r['groups'])).casefold()) and (not group or any(g['id']==group for g in r['groups']))]
    def group(self,kind,name):
        if kind not in ('Collection','Project','Topic') or not name.strip():raise ValueError('Choose a group type and name.')
        with closing(self.connect()) as db,db:
            db.execute('INSERT OR IGNORE INTO intake_groups VALUES(?,?,?)',(str(uuid.uuid4()),kind,name.strip()))
            return db.execute('SELECT id FROM intake_groups WHERE kind=? AND name=?',(kind,name.strip())).fetchone()[0]
    def groups(self):
        with closing(self.connect()) as db:return [dict(r) for r in db.execute('SELECT * FROM intake_groups ORDER BY kind,name')]
    def assign(self,ids,group,remove=False):
        with closing(self.connect()) as db,db:
            for ident in ids:
                if remove:db.execute('DELETE FROM intake_members WHERE file=? AND group_id=?',(ident,group))
                else:db.execute('INSERT OR IGNORE INTO intake_members VALUES(?,?)',(ident,group))
    def annotate(self,ids,tags,notes):
        with closing(self.connect()) as db,db:db.executemany('UPDATE intake_files SET tags=?,notes=? WHERE id=?',[(tags,notes,i) for i in ids])
    def forget(self,ids):
        with closing(self.connect()) as db,db:db.executemany('DELETE FROM intake_files WHERE id=?',[(i,) for i in ids])
    def duplicates(self,protected=()):
        groups={}
        for row in self.files():
            path=Path(row['path'])
            if not path.is_file():continue
            require_unmanaged(path,protected)
            if path.is_symlink():continue
            before=path.stat();sha=digest(path);after=path.stat()
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('File changed while checking duplicates.')
            groups.setdefault((after.st_size,sha),[]).append(row['path'])
        return [paths for paths in groups.values() if len(paths)>1]
    def rules(self):
        with closing(self.connect()) as db:return [dict(r) for r in db.execute('SELECT * FROM intake_rules ORDER BY priority DESC,id')]
    def rule(self,pattern,folder,priority=0,age_days=0,ident=None,enabled=True):
        validate_folder(folder)
        if not pattern.strip() or len(pattern)>300 or age_days<0:raise ValueError('Provide a glob pattern and a nonnegative age in days.')
        ident=ident or str(uuid.uuid4())
        with closing(self.connect()) as db,db:db.execute('INSERT OR REPLACE INTO intake_rules VALUES(?,?,?,?,?,?)',(ident,int(priority),pattern.strip(),folder,int(age_days),int(enabled)))
        return ident
    def delete_rule(self,ident):
        with closing(self.connect()) as db,db:db.execute('DELETE FROM intake_rules WHERE id=?',(ident,))
    def relocate(self,old,new):
        # Only reference locations change; organization journal owns physical changes.
        with closing(self.connect()) as db,db:
            if db.execute('SELECT 1 FROM intake_files WHERE path=?',(str(new),)).fetchone():return
            db.execute('UPDATE intake_files SET path=? WHERE path=?',(str(new),str(old)))


def validate_folder(folder):
    path=Path(folder)
    if not folder.strip() or path.is_absolute() or '..' in path.parts or '\\' in folder:raise ValueError('Use a relative destination folder with no parent traversal.')
    return path


def apply_rules(rows,source,destination,rules=(),overrides=None):
    """Rules and manual overrides apply to whole companion groups, never isolated assets."""
    source=Path(source).resolve();destination=Path(destination).resolve();overrides=overrides or {}
    grouped={}
    for row in rows:grouped.setdefault(row['group'] or row['source'],[]).append(dict(row))
    output=[]
    for group,members in grouped.items():
        manual={overrides[r['source']] for r in members if r['source'] in overrides}
        chosen=set(manual);reason='Manual override'
        if not manual:
            matches=[]
            for row in members:
                path=Path(row['source']);relative=path.relative_to(source).as_posix()
                for rule in rules:
                    if rule['enabled'] and (fnmatch.fnmatchcase(relative.casefold(),rule['pattern'].casefold()) or fnmatch.fnmatchcase(path.name.casefold(),rule['pattern'].casefold())) and (time.time()-path.stat().st_mtime)>=rule['age_days']*86400:
                        matches.append(rule)
            if matches:
                priority=max(r['priority'] for r in matches);chosen={r['folder'] for r in matches if r['priority']==priority};reason='Custom rule'
        for row in members:
            if row.get('ambiguous'):row['problem']='Ambiguous companion — left in place'
            elif len(chosen)>1:row['problem']='Conflicting rules/overrides for related files; revise rules.'
            elif chosen:
                folder=validate_folder(next(iter(chosen)));target=destination/folder/Path(row['source']).name
                if not target.resolve().is_relative_to(destination):raise ValueError('Destination escapes the selected folder.')
                row.update(target=str(target),group=group,problem='',rule=reason)
            output.append(row)
    targets={}
    for row in output:
        if row['target']:targets.setdefault(row['target'].casefold(),[]).append(row)
    for row in output:
        if row['target'] and not row['problem']:
            if Path(row['target']).exists() or Path(row['target']).is_symlink():row['problem']='Destination already exists'
            elif len(targets[row['target'].casefold()])>1:row['problem']='Multiple files share a destination'
    blocked={r['group'] for r in output if r['problem'] and r['group']}
    for row in output:
        if row['group'] in blocked and not row['problem']:row['problem']='Related file has a conflict'
    return output
