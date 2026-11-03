"""Named catalog fields edited as a draft, without touching files or personal state."""
from copy import deepcopy
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTreeWidget, QTreeWidgetItem,
                            QDialogButtonBox, QComboBox, QLineEdit, QPlainTextEdit, QHBoxLayout, QPushButton)
from .download_metadata import validate_catalog_metadata

# Core and optional descriptive fields from the module metadata guides.
# Values already supplied by a provider retain their original type and structure.
FIELDS = {
    'movie': dict.fromkeys(('sort_title','release_date','certification','imdb_id','tmdb_id','tvdb_id',
        'tagline','collection','collection_order','poster_url','backdrop_url','logo_url','banner_url',
        'thumbnail_url','official_website','trailer_url','wikipedia'), '') | {
        key: [] for key in ('languages','countries','writers','producers','composers','cinematographers','keywords')},
    'music': dict.fromkeys(('release_date','original_release_date','album_type','recording_year',
        'release_country','barcode','musicbrainz_release_id','musicbrainz_release_group_id','cover_url',
        'artist_country','active_years','artist_biography','artist_image_url'), '') | {
        key: [] for key in ('secondary_types','moods','themes','similar_artists','influences','website_links')} | {
        'labels': [{'label':'','catalogue_number':''}],
        'tracks': [{'title':'','number':'','disc':1,'duration_ms':0,'artists':[],
                    'explicit':False,'composers':[],'lyricists':[]}]},
    'paper': dict.fromkeys(('publication_date','publication_type','volume','issue','pages','publisher',
        'language'), '') | {key: [] for key in ('author_keywords','subject_categories','research_domains',
        'fields_of_study','acm_categories','mesh_terms','taxonomy')} | {
        'authors':[{'name':'','orcid':'','affiliations':[],'department':'','institution':'','country':'',
                    'corresponding_author':False}]},
}
READ_ONLY = {'source','source_id','source_url','downloaded_at','metadata_downloaded','provider','retrieved_at','downloaded_utc'}


class CatalogFieldsDialog(QDialog):
    """Edit existing nested provider records while preserving unknown fields."""
    def __init__(self, parent, domain, values):
        super().__init__(parent)
        self.setWindowTitle('Metadata fields — ' + domain.title() + '-inator')
        self.resize(780, 650)
        self.original = deepcopy(values)
        self.fields = []
        layout = QVBoxLayout(self)
        note = QLabel('Edit catalog details below. Apply updates the editor draft; Save in the main editor commits it. '
                      'File measurements and personal reading/listening state remain in their existing controls.')
        note.setWordWrap(True); layout.addWidget(note)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(['Field', 'Value']); self.tree.setColumnWidth(0, 280)
        layout.addWidget(self.tree)
        self.widgets = {}
        self.nodes = {}
        merged = deepcopy(FIELDS[domain]); merged.update(deepcopy(values))
        for key, template in FIELDS[domain].items():
            if isinstance(template,list) and template and isinstance(template[0],dict):
                records=merged.get(key)
                if isinstance(records,list) and all(isinstance(v,dict) for v in records):
                    merged[key]=[dict(deepcopy(template[0]),**v) for v in records] or deepcopy(template)
        for key, value in merged.items():
            self.add_value(self.tree.invisibleRootItem(), (key,), value, key in READ_ONLY)
        row=QHBoxLayout();layout.addLayout(row)
        for key,template in FIELDS[domain].items():
            if isinstance(template,list) and template and isinstance(template[0],dict) and isinstance(merged.get(key),list):
                button=QPushButton('Add ' + {'tracks':'track','labels':'label','authors':'author details'}.get(key,key))
                button.clicked.connect(lambda checked=False,k=key,t=template[0]:self.add_record(k,t));row.addWidget(button)
        self.tree.expandToDepth(0)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    def add_record(self,key,template):
        parent=self.nodes[(key,)]
        self.add_value(parent,(key,parent.childCount()),deepcopy(template))
        parent.setExpanded(True)

    def add_value(self, parent, path, value, readonly=False):
        key=path[-1]
        label = str(key + 1) if isinstance(key, int) else key.replace('_', ' ').capitalize()
        item=QTreeWidgetItem(parent,[label]);self.nodes[path]=item
        if isinstance(value, dict):
            for k,v in value.items(): self.add_value(item,path+(k,),v,readonly)
        elif isinstance(value,list) and any(isinstance(v,(dict,list)) for v in value):
            for i,v in enumerate(value): self.add_value(item,path+(i,),v,readonly)
        else:
            if isinstance(value,bool):
                widget=QComboBox();widget.addItems(['No','Yes']);widget.setCurrentIndex(int(value))
                read=lambda w=widget: bool(w.currentIndex())
            elif isinstance(value,list):
                widget=QPlainTextEdit('\n'.join(str(v) for v in value));widget.setMaximumHeight(85)
                widget.setPlaceholderText('One value per line')
                initial=widget.toPlainText()
                readonly=readonly or any(not isinstance(v,str) for v in value)
                read=lambda w=widget,original=deepcopy(value),initial=initial: (original if w.toPlainText()==initial else [v.strip() for v in w.toPlainText().splitlines() if v.strip()])
            else:
                widget=QLineEdit('' if value is None else str(value))
                def read(w=widget,v=value):
                    text=w.text()
                    if type(v) in (int,float):
                        if not text.strip(): raise ValueError('Numeric fields cannot be blank; enter a number.')
                        return type(v)(text)
                    return None if v is None and not text else text
            widget.setEnabled(not readonly);widget.setAccessibleName(' / '.join(map(str,path)))
            self.tree.setItemWidget(item,1,widget);self.widgets[path]=widget
            self.fields.append((path,deepcopy(value),read,readonly))

    def values(self):
        result=deepcopy(self.original)
        for path,previous,read,readonly in self.fields:
            value=read()
            if readonly or value == previous: continue
            target=result
            for index,key in enumerate(path[:-1]):
                next_key=path[index+1]
                if isinstance(target,list):
                    while len(target)<=key: target.append({} if isinstance(next_key,str) else [])
                    target=target[key]
                else: target=target.setdefault(key,[] if isinstance(next_key,int) else {})
            if isinstance(target,list):
                while len(target)<=path[-1]:target.append(None)
            target[path[-1]]=value
        return validate_catalog_metadata(result)

    def apply(self):
        try:self.selected=self.values()
        except ValueError as exc:self.status.setText(str(exc));return
        self.accept()


def edit_catalog_fields(editor, domain):
    dialog=CatalogFieldsDialog(editor,domain,editor.catalog_metadata)
    if dialog.exec()!=QDialog.DialogCode.Accepted:return
    from .catalog_download_ui import fill_catalog_ui
    fill_catalog_ui(editor,{'catalog_metadata':dialog.selected})
    editor.update_status()
