"""Central user/profile administration; module content stays in module stores."""
from contextlib import closing
import getpass
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4
from PyQt6.QtCore import QLockFile
from .settings import SettingsStore, SettingsError, defaults, validate
from .modules import MODULES

MODULE_KEYS = {setting.key: module.id for module in MODULES for setting in module.settings}
SCHEMA = (
    'CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT NOT NULL)',
    'CREATE TABLE profiles (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL)',
    'CREATE TABLE devices (id TEXT PRIMARY KEY, name TEXT NOT NULL)',
    'CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)',
    'CREATE TABLE modules (id TEXT PRIMARY KEY, name TEXT NOT NULL, installed INTEGER NOT NULL CHECK(installed IN (0,1)))',
    '''CREATE TABLE preferences (profile_id TEXT NOT NULL REFERENCES profiles(id), device_id TEXT NOT NULL REFERENCES devices(id),
       key TEXT NOT NULL, value_json TEXT NOT NULL, PRIMARY KEY(profile_id,device_id,key))''',
    '''CREATE TABLE module_settings (profile_id TEXT NOT NULL REFERENCES profiles(id), device_id TEXT NOT NULL REFERENCES devices(id),
       module_id TEXT NOT NULL REFERENCES modules(id), key TEXT NOT NULL, value_json TEXT NOT NULL,
       PRIMARY KEY(profile_id,device_id,module_id,key))''',
    '''CREATE TABLE library_connections (profile_id TEXT NOT NULL REFERENCES profiles(id), module_id TEXT NOT NULL REFERENCES modules(id),
       kind TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY(profile_id,module_id,kind))''',
)


class HubStore:
    def __init__(self, path):
        self.path = Path(path)
        self.legacy_path = self.path.with_name('settings.json')

    def connect(self, path=None):
        db = sqlite3.connect(path or self.path, timeout=.1)
        db.execute('PRAGMA foreign_keys=ON')
        return db

    def initialize(self, initial=None):
        if self.path.exists(): return
        # A former host still using JSON must finish before database migration.
        held = []
        try:
            for module in MODULES:
                folder = self.path.parent / 'module-runtime' / module.id
                if not folder.exists(): continue
                lock = QLockFile(str(folder / 'instance.lock'))
                if not lock.tryLock(0):
                    raise SettingsError('Close all module windows before migrating settings to Hub.db. Existing data has not been changed.')
                held.append(lock)
            seed = SettingsStore(self.legacy_path).load() if self.legacy_path.exists() else (initial if initial is not None else defaults())
            validate(seed)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # A dedicated lock protects the first migration across processes.
            migration = QLockFile(str(self.path) + '.migration-lock')
            if not migration.tryLock(100):
                raise SettingsError('Hub database initialization is in progress; retry shortly.')
            staging = self.path.with_name(self.path.name + '.' + str(uuid4()) + '.tmp')
            try:
                if self.path.exists(): return
                with closing(self.connect(staging)) as db:
                    with db:
                        db.execute('BEGIN IMMEDIATE')
                        for statement in SCHEMA: db.execute(statement)
                        db.execute('PRAGMA user_version=1')
                        user_id = str(uuid4())
                        db.execute('INSERT INTO users VALUES (?,?)', (user_id, getpass.getuser()))
                        db.execute('INSERT INTO profiles VALUES (?,?,?)', (seed['profile_id'], user_id, seed['profile_name']))
                        db.execute('INSERT INTO devices VALUES (?,?)', (seed['device_id'], 'Local device'))
                        db.executemany('INSERT INTO metadata VALUES (?,?)', [('profile_id', seed['profile_id']), ('device_id', seed['device_id']),
                            ('legacy_settings', str(self.legacy_path) if self.legacy_path.exists() else '')])
                        self.write(db, seed)
                os.replace(staging, self.path)
            finally:
                staging.unlink(missing_ok=True)
                migration.unlock()
        finally:
            for lock in held: lock.unlock()

    def check(self, db):
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise SettingsError('Unsupported Hub database schema; existing database was preserved.')

    def sync_modules(self, db):
        """Register newly installed modules before inserting foreign-key references."""
        for module in MODULES:
            db.execute('INSERT INTO modules VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name, installed=excluded.installed',
                       (module.id, module.name, int(module.available)))
    def write(self, db, data):
        self.sync_modules(db)
        profile, device = data['profile_id'], data['device_id']
        db.execute('UPDATE profiles SET name=? WHERE id=?', (data['profile_name'], profile))
        db.execute('DELETE FROM preferences WHERE profile_id=? AND device_id=?', (profile, device))
        db.execute('DELETE FROM module_settings WHERE profile_id=? AND device_id=?', (profile, device))
        for key, value in data.items():
            if key in ('profile_id', 'profile_name', 'device_id'): continue
            payload = json.dumps(value, ensure_ascii=False)
            owner = MODULE_KEYS.get(key)
            if owner:
                db.execute('INSERT INTO module_settings VALUES (?,?,?,?,?)', (profile, device, owner, key, payload))
            else:
                db.execute('INSERT INTO preferences VALUES (?,?,?,?)', (profile, device, key, payload))
        if data.get('library'):
            db.execute('INSERT INTO library_connections VALUES (?,?,?,?) ON CONFLICT(profile_id,module_id,kind) DO UPDATE SET path=excluded.path',
                       (profile, 'bookinator', 'calibre', data['library']))
        else:
            db.execute("DELETE FROM library_connections WHERE profile_id=? AND module_id='bookinator' AND kind='calibre'", (profile,))
        self.check_connections(db)

    def load(self):
        try:
            self.initialize()
            with closing(self.connect()) as db:
                db.execute('BEGIN')
                self.check(db)
                identity = dict(db.execute('SELECT key,value FROM metadata'))
                params = (identity['profile_id'], identity['device_id'])
                rows = list(db.execute('SELECT key,value_json FROM preferences WHERE profile_id=? AND device_id=?', params))
                rows += list(db.execute('SELECT key,value_json FROM module_settings WHERE profile_id=? AND device_id=?', params))
                state = {key: json.loads(value) for key, value in rows}
                profile = db.execute('SELECT name FROM profiles WHERE id=?', (params[0],)).fetchone()
                if profile is None or db.execute('SELECT 1 FROM devices WHERE id=?', (params[1],)).fetchone() is None:
                    raise SettingsError('Hub user/profile identity is incomplete; database preserved.')
                state.update(profile_id=params[0], device_id=params[1], profile_name=profile[0])
                return validate(state)
        except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
            raise SettingsError('Cannot read Hub database: ' + str(exc)) from exc

    def save(self, data):
        validate(data)
        try:
            self.initialize(data)
            with closing(self.connect()) as db:
                self.check(db)
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    identity = dict(db.execute('SELECT key,value FROM metadata'))
                    if any(data[key] != identity[key] for key in ('profile_id', 'device_id')):
                        raise SettingsError('Profile switching must be performed by the Hub; identity was preserved.')
                    self.write(db, data)
        except (sqlite3.Error, OSError, ValueError, KeyError, TypeError) as exc:
            raise SettingsError('Cannot save Hub database: ' + str(exc)) from exc

    def register_connections(self, connections):
        """Register locations only; never open, rename or merge module catalogs."""
        try:
            self.initialize()
            with closing(self.connect()) as db:
                self.check(db)
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    profile = db.execute("SELECT value FROM metadata WHERE key='profile_id'").fetchone()[0]
                    self.sync_modules(db)
                    for module_id, kind, path in connections:
                        db.execute('INSERT INTO library_connections VALUES (?,?,?,?) ON CONFLICT(profile_id,module_id,kind) DO UPDATE SET path=excluded.path',
                                   (profile, module_id, kind, str(Path(path).resolve())))
                    self.check_connections(db)
        except (sqlite3.Error, OSError, KeyError, TypeError) as exc:
            raise SettingsError('Cannot register module databases: ' + str(exc)) from exc

    def check_connections(self, db):
        owners = {str(self.path.resolve()): 'hub'}
        inodes = {}
        if self.path.exists():
            stat = self.path.stat(); inodes[(stat.st_dev, stat.st_ino)] = 'hub'
        for owner, kind, path in db.execute('SELECT module_id,kind,path FROM library_connections'):
            if kind not in ('catalog', 'app_data', 'calibre'): continue
            target = Path(path) / 'metadata.db' if kind == 'calibre' else Path(path)
            target = target.resolve()
            key = str(target)
            if key in owners and owners[key] != owner:
                raise SettingsError('Each module must use its own database; two modules reference ' + key)
            owners[key] = owner
            if target.exists():
                stat = target.stat(); inode = (stat.st_dev, stat.st_ino)
                if inode in inodes and inodes[inode] != owner:
                    raise SettingsError('Module database files must not be hard links to another module database.')
                inodes[inode] = owner
