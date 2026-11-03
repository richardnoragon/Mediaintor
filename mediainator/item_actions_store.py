"""Logical Trash and supporting attachments in each module's own database.

Extension tables preserve existing catalog schemas and never delete media records.
"""
from contextlib import closing
from pathlib import Path
import sqlite3,shutil
from uuid import uuid4
from .file_import import digest,finish_move

DDL='''CREATE TABLE IF NOT EXISTS item_trash(scope TEXT NOT NULL,item TEXT NOT NULL,PRIMARY KEY(scope,item));
CREATE TABLE IF NOT EXISTS item_attachments(id TEXT PRIMARY KEY,scope TEXT NOT NULL,item TEXT NOT NULL,
 name TEXT NOT NULL,path TEXT NOT NULL,sha256 TEXT NOT NULL,mode TEXT NOT NULL,
 UNIQUE(scope,item,sha256));'''

class ItemActionsStore:
    def __init__(self,path,scope=''):
        self.path=Path(path);self.scope=scope

    def connect(self):
        if not self.path.is_file():raise ValueError('Choose and initialize the module database first.')
        return sqlite3.connect(self.path,timeout=5)

    def initialize(self,db):
        for statement in DDL.split(';'):
            if statement.strip():db.execute(statement)

    def trash_ids(self):
        if not self.path.is_file():return set()
        with closing(self.connect()) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='item_trash'").fetchone():return set()
            return {r[0] for r in db.execute('SELECT item FROM item_trash WHERE scope=?',(self.scope,))}

    def trash(self,ids,restore=False):
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE');self.initialize(db)
            sql='DELETE FROM item_trash WHERE scope=? AND item=?' if restore else 'INSERT OR IGNORE INTO item_trash VALUES(?,?)'
            db.executemany(sql,[(self.scope,str(key)) for key in ids])

    def attachments(self,ids):
        with closing(self.connect()) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='item_attachments'").fetchone():return []
            wanted=set(ids)
            return [dict(id=r[0],item=r[1],name=r[2],path=r[3],sha256=r[4],mode=r[5]) for r in db.execute(
                'SELECT id,item,name,path,sha256,mode FROM item_attachments WHERE scope=?',(self.scope,)) if r[1] in wanted]

    def attach(self,ids,paths,mode):
        if mode not in ('copy','move','link'):raise ValueError('Choose Copy, Move or Link.')
        ids=list(dict.fromkeys(ids))
        if not ids:raise ValueError('Select at least one item.')
        added=0;messages=[]
        for value in dict.fromkeys(paths):
            target=None;committed=False
            try:
                source=Path(value).resolve(strict=True)
                if not source.is_file():raise ValueError('Not a file: '+str(source))
                sha=digest(source)
                existing={(r['item'],r['sha256']) for r in self.attachments(ids)}
                remaining=[key for key in ids if (key,sha) not in existing]
                if not remaining:
                    messages.append(source.name+': already attached; source retained.');continue
                if mode=='link':target=source
                else:
                    folder=self.path.parent/'supporting-files'/str(uuid4());folder.mkdir(parents=True)
                    target=folder/source.name;shutil.copy2(source,target)
                    if digest(target)!=sha or digest(source)!=sha:raise ValueError('File changed during attachment; source retained.')
                with closing(self.connect()) as db,db:
                    db.execute('BEGIN IMMEDIATE');self.initialize(db)
                    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    catalog='movies' if 'movies' in tables else 'albums' if 'albums' in tables else None
                    for key in remaining:
                        if catalog and not db.execute('SELECT 1 FROM '+catalog+' WHERE id=?',(key,)).fetchone():raise ValueError('An item no longer exists; source retained.')
                        if db.execute('SELECT 1 FROM item_trash WHERE scope=? AND item=?',(self.scope,key)).fetchone():
                            raise ValueError('An item was moved to Trash. Restore it before attaching files.')
                    db.executemany('INSERT OR IGNORE INTO item_attachments VALUES(?,?,?,?,?,?,?)',
                        [(str(uuid4()),self.scope,key,source.name,str(target),sha,mode) for key in remaining])
                committed=True;added+=len(remaining)
                if mode=='move':finish_move(source,target,sha)
            except (OSError,ValueError,sqlite3.Error) as exc:
                if target and mode!='link' and not committed:
                    target.unlink(missing_ok=True)
                    try:target.parent.rmdir()
                    except OSError:pass
                messages.append(str(value)+': '+('Attachments saved; ' if committed else '')+str(exc))
        return added,messages
