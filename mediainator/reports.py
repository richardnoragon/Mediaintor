"""Report snapshots, escaped standalone HTML, and central per-user preferences."""
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import sqlite3
from .modules import MODULES

MODULE_IDS={m.id for m in MODULES}
DEFAULTS={'fields':['title'], 'sort':'title', 'paths':False, 'scope':'selected'}


def options(value):
    if not isinstance(value,dict) or set(value)-set(DEFAULTS): raise ValueError('Invalid report preferences.')
    result=dict(DEFAULTS,**value)
    if not isinstance(result['fields'],list) or not result['fields'] or len(result['fields'])>500 or any(not isinstance(f,str) or not f or len(f)>200 for f in result['fields']):
        raise ValueError('Select at least one report field (up to 500).')
    if result['sort'] not in ('title','current') or result['scope'] not in ('selected','view','all','collection','notes'):raise ValueError('Invalid report scope or sort.')
    if type(result['paths']) is not bool:raise ValueError('Invalid attachment path preference.')
    result['fields']=list(dict.fromkeys(result['fields']))
    return result


class ReportPreferences:
    """Five numbered slots, including the default, shared across a user's devices."""
    def __init__(self,folder,user,kind='report'):
        if kind not in ('report','export'):raise ValueError('Unknown configuration type.')
        self.path=Path(folder)/('CatalogExports.sqlite' if kind=='export' else 'Reports.sqlite');self.user=str(user)
    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path,timeout=.2)
        db.execute('''CREATE TABLE IF NOT EXISTS report_preferences(
            user_id TEXT NOT NULL,module_id TEXT NOT NULL,slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND 5),
            name TEXT NOT NULL,options TEXT NOT NULL,is_default INTEGER NOT NULL CHECK(is_default IN (0,1)),
            PRIMARY KEY(user_id,module_id,slot))''')
        db.execute('CREATE UNIQUE INDEX IF NOT EXISTS report_default ON report_preferences(user_id,module_id) WHERE is_default=1')
        db.commit();return db
    def check(self,module,slot=None):
        if module not in MODULE_IDS:raise ValueError('Unknown report module.')
        if slot is not None and (type(slot)is not int or not 1<=slot<=5):raise ValueError('Choose one of the five report preference slots.')
    def load(self,module):
        self.check(module)
        with closing(self.connect()) as db:
            return {r[0]:{'name':r[1],'options':options(json.loads(r[2])),'default':bool(r[3])} for r in db.execute(
                'SELECT slot,name,options,is_default FROM report_preferences WHERE user_id=? AND module_id=? ORDER BY slot',(self.user,module))}
    def save(self,module,slot,name,value,default=False):
        self.check(module,slot);value=options(value);name=name.strip()
        if not name or len(name)>80:raise ValueError('Enter a preference name of 1–80 characters.')
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            if default:db.execute('UPDATE report_preferences SET is_default=0 WHERE user_id=? AND module_id=?',(self.user,module))
            db.execute('INSERT INTO report_preferences VALUES(?,?,?,?,?,?) ON CONFLICT(user_id,module_id,slot) DO UPDATE SET name=excluded.name,options=excluded.options,is_default=excluded.is_default',
                (self.user,module,slot,name,json.dumps(value),int(default)))
    def delete(self,module,slot):
        self.check(module,slot)
        with closing(self.connect()) as db,db:db.execute('DELETE FROM report_preferences WHERE user_id=? AND module_id=? AND slot=?',(self.user,module,slot))


def owner_id(hub):
    path=hub.store.path
    if path.suffix.lower()=='.db':
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
            row=db.execute('SELECT user_id FROM profiles WHERE id=?',(hub.state['profile_id'],)).fetchone()
            if not row:raise ValueError('The active profile has no registered user.')
            return row[0]
    # Legacy/test installations only have a profile identity.
    return hub.state['profile_id']


def plain(value):
    if is_dataclass(value):return asdict(value)
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [plain(v) for v in value]
    return deepcopy(value)


def split_fields(record):
    """Expose downloaded metadata as individually selectable fields."""
    record=dict(record);extra=record.pop('catalog_metadata',{})
    for k,v in extra.items():record['catalog_metadata.'+k]=v
    return record


def snapshot(panel,module):
    if module=='bookinator':all_items=list(panel.books)
    elif module=='movieinator':all_items=list(panel.movies)
    elif module=='musicinator':all_items=list(panel.albums)
    elif module=='paperinator':all_items=list(panel.library.items)
    else:all_items=list(panel.items)
    visible=list(panel.visible)
    visible_ids={v.id for v in visible}
    selected=set()
    if module=='paperinator':selected=set(panel.selected_ids())
    elif module=='bookinator':
        selected={b.id for b in all_items if b.uuid in panel.bulk_selection}
        if not selected and panel.state.get('selected_book'):selected={panel.state['selected_book']}
    elif getattr(panel,'checked_ids',None):selected=set(panel.checked_ids)
    else:
        # Honour the active view's selected rows; fall back to its current item.
        view=panel.grid if getattr(panel,'pages',None) and panel.pages.currentIndex()==0 else panel.table
        if hasattr(panel,'view'):view=panel.grid if panel.view.currentText()=='Grid' else panel.table
        rows={i.row() for i in view.selectionModel().selectedRows()}
        if not rows:rows={i.row() for i in view.selectionModel().selectedIndexes()}
        selected={visible[r].id for r in rows if 0<=r<len(visible)}
        if not selected and panel.current():selected={panel.current().id}
    records={}
    for item in all_items:
        record=plain(item)
        if 'fields' in record:record={'id':item.id,**record['fields'],'attachments':record['files']}
        if module=='bookinator':
            record['attachments']=[{'format':fmt,'path':path} for fmt,path in record.pop('paths',[])]
            record['rating']=panel.book_ratings.get(item.uuid)
            record['reading_progress']=plain(panel.book_progress.get(item.uuid,{}))
        if module=='paperinator':
            record['notes']=[plain(n) for n in panel.library.notes if n.item_id==item.id]
            record['attachments']=[plain(f) for version in item.versions for f in version.files if not f.trashed]
            record['collections']=[c.name for c in panel.library.containers if ('item',item.id) in c.members]
        if module in ('movieinator','musicinator'):
            record['attachments']=[plain(f) for f in item.files] if module=='movieinator' else [plain(f) for edition in item.editions for copy in edition.copies for f in copy.files]
        if hasattr(panel,'item_actions'):
            try:
                record.setdefault('attachments',[]).extend(panel.item_actions.store().attachments([panel.item_actions.key(item)]))
            except (OSError,ValueError,sqlite3.Error):pass
        records[item.id]=split_fields(record)
    scopes={'selected':[i.id for i in visible if i.id in selected]+[i.id for i in all_items if i.id in selected and i.id not in visible_ids],
            'view':[i.id for i in visible],'all':[i.id for i in all_items]}
    if module=='paperinator':
        container=panel.library.container(panel.current_container_id()) if panel.current_container_id() else None
        scopes['collection']=[i.id for i in visible if container and ('item',i.id) in container.members]
        if container:scopes['collection'] += [i.id for i in all_items if ('item',i.id) in container.members and i.id not in scopes['collection']]
        scopes['notes']=[]
        selected_notes=set(panel.selected_note_ids())
        for n in panel.library.notes:
            key='note:'+n.id;records[key]=plain(n)
            if n.id in selected_notes:scopes['notes'].append(key)
            if container and ('note',n.id) in container.members and n.item_id not in scopes['collection']:scopes['collection'].append(key)
    return records,scopes


PATH_KEYS={'path','original_path','source','cover','image_path','source_path','inputs','outputs'}
NOTE_KEYS={'notes'}


def scrub(value,paths,notes=True,key=''):
    if isinstance(value,dict):
        return {k:scrub(v,paths,notes,k) for k,v in value.items() if notes or k not in NOTE_KEYS}
    if isinstance(value,(list,tuple)):return [scrub(v,paths,notes,key) for v in value]
    if not paths and key in PATH_KEYS and isinstance(value,str):return Path(value).name if value else ''
    return value


def text(value):
    if value is None:return ''
    if isinstance(value,bool):return 'Yes' if value else 'No'
    return str(value)


def value_html(value):
    if isinstance(value,dict):return '<dl>'+''.join('<dt>'+escape(label(k))+'</dt><dd>'+value_html(v)+'</dd>' for k,v in value.items() if v not in (None,'',[],{}))+'</dl>'
    if isinstance(value,(list,tuple)):return '<ul>'+''.join('<li>'+value_html(v)+'</li>' for v in value)+'</ul>'
    return escape(text(value)).replace('\n','<br>')


def label(key):
    prefix='Catalog details / ' if key.startswith('catalog_metadata.') else ''
    return prefix+key.removeprefix('catalog_metadata.').replace('_',' ').replace('.',' / ').title()


def render(module,records,prefs):
    prefs=options(prefs);items=deepcopy(list(records))
    if prefs['sort']=='title':items.sort(key=lambda r:str(r.get('title','')).casefold())
    title=next(m.name for m in MODULES if m.id==module)+' Report'
    blocks=[]
    for number,record in enumerate(items,1):
        rows=[]
        for field in prefs['fields']:
            value=record.get(field)
            if value in (None,'',[],{}):continue
            value=scrub(value,prefs['paths'],'notes' in prefs['fields'],field)
            rows.append('<dt>'+escape(label(field))+'</dt><dd>'+value_html(value)+'</dd>')
        heading=escape(str(record.get('title','Untitled'))) if 'title' in prefs['fields'] else 'Item '+str(number)
        blocks.append('<article><h2>'+heading+'</h2><dl>'+''.join(rows)+'</dl></article>')
    return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(title)+'''</title>
<style>body{font:16px sans-serif;max-width:960px;margin:2em auto;padding:0 1em;line-height:1.5}article{border-top:1px solid #aaa;margin-top:1.5em}dt{font-weight:bold}dd{margin:0 0 .7em 1em;overflow-wrap:anywhere}h2{break-after:avoid}li{margin-bottom:.3em}@media print{body{max-width:none;margin:0;font-size:11pt}article{break-inside:auto}}</style></head><body>'''+f'<h1>{escape(title)}</h1><p>{len(items)} item(s) · {escape(datetime.now(timezone.utc).isoformat(timespec="seconds"))}</p>'+''.join(blocks)+'</body></html>'


def enrich_books(records,library):
    if not library:return records
    path=Path(library)/'metadata.db'
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
        db.execute('BEGIN')
        for record in records:
            identity=str(record.get('id','')).rsplit(':',1)[-1]
            if not identity.isdigit():continue
            row=db.execute('SELECT uuid,pubdate,series_index FROM books WHERE id=?',(int(identity),)).fetchone()
            if not row or row[0]!=record.get('uuid'):raise ValueError('Book identity changed. Refresh the library and reopen the report.')
            record['publication_date']=row[1];record['series_index']=row[2] if record.get('series') else None
            description=db.execute('SELECT text FROM comments WHERE book=?',(int(identity),)).fetchone()
            if description:
                from .metadata_sources import clean
                record['description']=clean(description[0])
            record['identifiers']={k:v for k,v in db.execute('SELECT type,val FROM identifiers WHERE book=?',(int(identity),))}
            record['publishers']=[r[0] for r in db.execute('SELECT p.name FROM publishers p JOIN books_publishers_link l ON l.publisher=p.id WHERE l.book=?',(int(identity),))]
            record['languages']=[r[0] for r in db.execute('SELECT p.lang_code FROM languages p JOIN books_languages_link l ON l.lang_code=p.id WHERE l.book=?',(int(identity),))]
    return records
