"""Per-profile/module online lookup consent and provider configuration."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
from urllib.parse import urlsplit
from PyQt6.QtCore import QStandardPaths

EXCLUDED={'organizeinator','documentinator'}
BUILTINS={
 'bookinator': [('openlibrary','Open Library','https://openlibrary.org'),('google','Google Books','https://www.googleapis.com')],
 'movieinator': [('movie','TMDb','https://api.themoviedb.org')],
 'musicinator': [('music','MusicBrainz','https://musicbrainz.org')],
 'paperinator': [('paper','Crossref','https://api.crossref.org')],
 'coininator': [('coin','Numista','https://api.numista.com')],
 'stampinator': [('stamp','Wikidata','https://www.wikidata.org')],
}
STRUCTURED={'gameinator','pictureinator','recipeinator','videoinator'}
BUILTINS['currencyinator']=[('banknote','Numista banknotes','https://api.numista.com')]
for module in STRUCTURED:BUILTINS[module]=[('structured','Approved source page (JSON-LD)','')]
SESSION_KEYS={}


def origin(url):
    p=urlsplit(url.strip())
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
        raise ValueError('Enter a complete HTTPS website address without credentials or a custom port.')
    if any(c.isspace() or ord(c)<32 for c in url):raise ValueError('Invalid website address.')
    return 'https://'+p.hostname.lower()


class Preferences:
    def __init__(self,path,profile):self.path=Path(path);self.profile=profile
    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path,timeout=5)
        db.execute('CREATE TABLE IF NOT EXISTS online_metadata(profile TEXT,module TEXT,value TEXT,PRIMARY KEY(profile,module))')
        return db
    def load(self,module):
        with closing(self.connect()) as db:
            row=db.execute('SELECT value FROM online_metadata WHERE profile=? AND module=?',(self.profile,module)).fetchone()
        return json.loads(row[0]) if row else dict(consent='ask',provider=BUILTINS.get(module,[('','','')])[0][0],websites=[],approved_origins=[])
    def save(self,module,value):
        if module in EXCLUDED or module not in BUILTINS:raise ValueError('Online lookup is not available for this module.')
        if value.get('consent') not in ('ask','allow','deny'):raise ValueError('Invalid consent setting.')
        if value.get('provider') not in {p[0] for p in BUILTINS[module]}:raise ValueError('Unsupported provider.')
        for website in value.get('websites',[]):origin(website)
        for website in value.get('approved_origins',[]):origin(website)
        with closing(self.connect()) as db,db:
            db.execute('INSERT OR REPLACE INTO online_metadata VALUES(?,?,?)',(self.profile,module,json.dumps(value)))
        from .thumbnails import ThumbnailLoader
        from PyQt6 import sip
        for loader in list(ThumbnailLoader.instances):
            if not sip.isdeleted(loader) and loader.module==module and loader.preferences and loader.preferences.path==self.path and loader.preferences.profile==self.profile:
                loader.permission=None;loader.ready.emit()


def context(widget):
    from PyQt6.QtWidgets import QWidget
    current=widget
    while isinstance(current,QWidget):
        state=getattr(current,'state',None)
        if isinstance(state,dict) and state.get('profile_id'):
            window=current.window()
            folder=getattr(window,'app_data',None) or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
            return Preferences(Path(folder)/'OnlineMetadata.sqlite',state['profile_id'])
        current=current.parent() if hasattr(current,'parent') else None
    return None


def website_text(module,provider):
    address=next((url for key,_,url in BUILTINS[module] if key==provider),'')
    extras={'openlibrary':'https://covers.openlibrary.org',
            'google':'https://books.google.com', 'movie':'https://image.tmdb.org',
            'music':'https://coverartarchive.org; https://archive.org and its artwork servers',
            'stamp':'https://commons.wikimedia.org; https://upload.wikimedia.org',
            'coin':'Numista image URLs shown in the downloaded metadata',
            'banknote':'Numista image URLs shown in the downloaded metadata'}
    return address+ ('\nArtwork: '+extras[provider] if provider in extras else '')


def gate(widget,module,provider):
    """Explicit manual downloads still obey saved consent and selected provider."""
    if module in EXCLUDED:return False
    prefs=context(widget)
    if prefs is None:return True  # Standalone editor: downloader already displays its provider.
    try:value=prefs.load(module)
    except (OSError,ValueError,sqlite3.Error):return False
    if value['consent']=='allow' and value['provider']==provider:return True
    from .online_metadata_ui import SettingsDialog
    dialog=SettingsDialog(widget,module,prefs,provider)
    if not dialog.exec():return False
    value=prefs.load(module)
    return value['consent']=='allow' and value['provider']==provider


def imported(panel,module,ids):
    ids=list(dict.fromkeys(str(i) for i in ids if i))
    if module in EXCLUDED or not ids or context(panel) is None:return
    try:
        if context(panel).load(module)['consent']=='deny':return
    except (OSError,ValueError,sqlite3.Error) as exc:
        message='Files were added; online metadata settings are unavailable: '+str(exc)
        note=getattr(panel,'note',None)
        if note is not None and hasattr(note,'setText'):note.setText(message)
        else:panel.setToolTip(message)
        return
    from .online_metadata_ui import ImportReview
    queue=getattr(panel,'online_review',None)
    if queue and queue.isVisible():queue.add(ids);return
    panel.online_review=ImportReview(panel,module,ids)
    panel.online_review.show();panel.online_review.raise_()
