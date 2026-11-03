"""Shared asynchronous search, artwork preview and draft-only metadata review."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import hashlib
import os
import tempfile
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QListWidget, QPlainTextEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QDialogButtonBox, QAbstractItemView, QCheckBox)
from . import metadata_sources as sources
from .download_metadata import Client, combine, flatten, display, validate_catalog_metadata

_workers=set()


def validate(domain, values):
    if domain=='movie':
        from .movie_store import validate_movie
        return validate_movie(values)
    if domain=='music':
        from .music_store import validate_album
        return validate_album(values)
    if domain=='paper':
        from .paper_store import validate_item
        return validate_item(values)
    from .collection_specs import SPECS, validate_fields
    return validate_fields(SPECS['stampinator' if domain=='stamp' else domain], values)


def artwork(fields, domain, get, folder):
    extra=fields.get('catalog_metadata',{})
    url=extra.get('poster_url') or extra.get('cover_url') or fields.get('image_url')
    if not url: return ''
    data=get(url,image=True)
    image=QImage.fromData(data)
    if image.isNull() or image.width()*image.height()>40_000_000: raise ValueError('Invalid or oversized artwork.')
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    path=folder/(hashlib.sha256(data).hexdigest()+'.img')
    if not path.exists():
        fd,tmp=tempfile.mkstemp(dir=folder,prefix='.download-')
        try:
            with os.fdopen(fd,'wb') as stream: stream.write(data)
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    fields['image_path' if domain=='stamp' else 'cover']=str(path.resolve())
    return str(path)


class Worker(QThread):
    result=pyqtSignal(object); failure=pyqtSignal(str)
    def __init__(self,operation,token):
        super().__init__(QApplication.instance()); self.operation=operation
        self.client=Client(token,self.isInterruptionRequested)
        QApplication.instance().aboutToQuit.connect(self.shutdown)
    def shutdown(self): self.requestInterruption(); self.wait()
    def run(self):
        try:
            result=self.operation(self.client.get)
            if not self.isInterruptionRequested(): self.result.emit(result)
        except Exception as exc:
            if not self.isInterruptionRequested(): self.failure.emit(str(exc))
        finally: self.client.token=''


def review(parent, domain, existing, incoming):
    dialog=QDialog(parent); dialog.setWindowTitle('Review downloaded metadata'); dialog.resize(950,550)
    layout=QVBoxLayout(dialog)
    note=QLabel('Choose Keep, Overwrite or Merge. Missing values and personal data stay unchanged. Merge combines genres/keywords and asks about other differences. Accept updates only the editor draft.')
    note.setWordWrap(True); layout.addWidget(note)
    policy=QComboBox(); policy.setObjectName('metadata_policy')
    for label,key in [('Keep existing','keep'),('Overwrite downloaded fields','overwrite'),('Merge — review differences','merge')]: policy.addItem(label,key)
    policy.setCurrentIndex(2); layout.addWidget(policy)
    table=QTableWidget(0,4); table.setHorizontalHeaderLabels(['Field','Current draft','Downloaded','Result / choice'])
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); layout.addWidget(table)
    status=QLabel(); status.setWordWrap(True); layout.addWidget(status)
    buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
    layout.addWidget(buttons); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
    controls={}; result={}; old=flatten(existing); new=flatten(incoming)
    def update():
        values,conflicts=combine(domain,existing,incoming,policy.currentData(),{k:c.currentData() for k,c in controls.items()})
        error='Choose a value for each difference.' if conflicts else ''
        if not error and policy.currentData()!='keep':
            try: validate(domain,values)
            except Exception as exc: error=str(exc)
        for row,key in enumerate(new):
            if key not in controls: table.setItem(row,3,QTableWidgetItem(display(flatten(values).get(key))))
        status.setText(error or 'Ready to apply to the draft. Save in the editor to commit.')
        buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not error)
        result.clear(); result.update(values)
    def rebuild():
        controls.clear(); table.setRowCount(0); table.setRowCount(len(new))
        _,conflicts=combine(domain,existing,incoming,policy.currentData())
        for row,(key,value) in enumerate(new.items()):
            for col,text in enumerate((key.removeprefix('catalog_metadata.').replace('_',' ').title(),display(old.get(key)),display(value))): table.setItem(row,col,QTableWidgetItem(text))
            if key in conflicts:
                control=QComboBox(); control.setObjectName('metadata_choice_'+key)
                for label,data in [('Choose…',None),('Keep existing','existing'),('Use downloaded','incoming')]: control.addItem(label,data)
                controls[key]=control; table.setCellWidget(row,3,control); control.currentIndexChanged.connect(update)
        table.resizeColumnsToContents(); update()
    policy.currentIndexChanged.connect(rebuild); rebuild()
    return deepcopy(result) if dialog.exec()==QDialog.DialogCode.Accepted else None


class CatalogDownloadDialog(QDialog):
    def __init__(self,editor,domain):
        super().__init__(editor); self.domain=domain; self.worker=None; self.cancelled=False; self.records=[]; self.fields={}; self.selected=None
        self.setWindowTitle('Download metadata — '+sources.PROVIDERS[domain]); self.resize(820,700)
        layout=QVBoxLayout(self)
        message='Search '+sources.PROVIDERS[domain]+'. Only your query or chosen identifier is sent. Nothing is saved automatically.'
        if domain=='stamp': message+=' Wikidata has partial stamp coverage. Choose a stamp edition, not a person or place.'
        if domain=='music': message+=' Select the exact release/country; downloaded track details do not rearrange your audio files.'
        note=QLabel(message); note.setWordWrap(True); layout.addWidget(note)
        if domain=='movie':
            credit=QLabel('This product uses the TMDB API but is not endorsed or certified by TMDB.'); credit.setWordWrap(True); layout.addWidget(credit)
        self.token=QLineEdit(); self.token.setEchoMode(QLineEdit.EchoMode.Password); self.token.setPlaceholderText('TMDb API read access token — this dialog only')
        layout.addWidget(self.token); self.token.setVisible(domain=='movie')
        values=editor.values() if domain=='stamp' else editor.raw_values()
        query=values.get('doi') or values.get('title','')
        row=QHBoxLayout(); layout.addLayout(row); self.query=QLineEdit(query); self.query.setPlaceholderText('Title / artist / DOI / Wikidata Q-ID'); row.addWidget(self.query)
        self.search_button=QPushButton('Search'); row.addWidget(self.search_button); self.search_button.clicked.connect(self.search); self.query.returnPressed.connect(self.search)
        self.results=QListWidget(); layout.addWidget(self.results); self.results.currentRowChanged.connect(self.selection_changed)
        self.images=QCheckBox('Download primary artwork when available'); self.images.setChecked(True); self.images.setVisible(domain!='paper'); layout.addWidget(self.images)
        self.load_button=QPushButton('Load selected record'); layout.addWidget(self.load_button); self.load_button.clicked.connect(self.load_record)
        self.preview=QPlainTextEdit(); self.preview.setReadOnly(True); layout.addWidget(self.preview)
        self.picture=QLabel(); layout.addWidget(self.picture)
        self.status=QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        row=QHBoxLayout(); layout.addLayout(row); self.use_button=QPushButton('Review Keep / Overwrite / Merge…'); self.use_button.clicked.connect(self.use); row.addWidget(self.use_button)
        cancel=QPushButton('Cancel'); cancel.clicked.connect(self.reject); row.addWidget(cancel); self.set_busy(False)
    def set_busy(self,busy):
        for w in (self.query,self.token,self.results,self.search_button,self.images): w.setEnabled(not busy)
        self.load_button.setEnabled(not busy and self.results.currentRow()>=0); self.use_button.setEnabled(not busy and bool(self.fields))
    def selection_changed(self,*_):
        self.fields={}; self.preview.clear(); self.picture.clear(); self.set_busy(bool(self.worker))
    def start(self,operation,receiver):
        if self.worker: return
        from .online_metadata import gate
        if not gate(self,self.domain+'inator',self.domain):return
        if self.domain=='movie' and not self.token.text().strip(): self.status.setText('Enter your TMDb API read access token.'); return
        self.receiver=receiver; self.set_busy(True); self.status.setText('Downloading…')
        worker=Worker(operation,self.token.text()); self.worker=worker; _workers.add(worker)
        worker.result.connect(self.received); worker.failure.connect(self.failed); worker.finished.connect(self.completed)
        def release(): _workers.discard(worker); worker.deleteLater()
        worker.finished.connect(release); worker.start()
    def received(self,value):
        if not self.cancelled: self.receiver(value)
    def failed(self,message):
        if not self.cancelled: self.status.setText('Download failed: '+message+' Retry or refine your query.')
    def completed(self):
        self.worker=None
        if not self.cancelled: self.set_busy(False)
    def search(self):
        if self.worker: return
        self.records=[]; self.results.clear(); self.selection_changed(); query=self.query.text()
        self.start(lambda get:sources.search(self.domain,query,get),self.show_results)
    def show_results(self,records):
        self.records=records
        for record in records: self.results.addItem(record['label'])
        self.status.setText(f'{len(records)} results. Select the matching record.' if records else 'No results. Try a different title or identifier.')
    def load_record(self):
        row=self.results.currentRow()
        if self.worker or row<0:return
        identity=self.records[row]['id']; use_images=self.images.isChecked() and self.domain!='paper'
        store=self.parent().owner.store if self.domain=='stamp' else self.parent().store
        folder=Path(store.path).parent/'downloaded-artwork'
        def operation(get):
            fields=sources.details(self.domain,identity,get); warning=''
            if use_images:
                try: artwork(fields,self.domain,get,folder)
                except InterruptedError: raise
                except Exception as exc: warning='Artwork unavailable; current image retained. '+str(exc)
            if 'catalog_metadata' in fields: validate_catalog_metadata(fields['catalog_metadata'])
            return fields,warning
        self.start(operation,self.show_record)
    def show_record(self,result):
        self.fields,warning=result; self.preview.setPlainText(display(self.fields))
        path=self.fields.get('cover') or self.fields.get('image_path')
        if path:self.picture.setPixmap(QPixmap(path).scaled(150,150,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        self.status.setText(warning or 'Review these values before applying them to your draft.')
    def use(self):
        if self.worker or not self.fields:return
        editor=self.parent(); values=editor.values() if self.domain=='stamp' else editor.raw_values()
        try: result=review(self,self.domain,values,self.fields)
        except Exception as exc:self.status.setText(str(exc));return
        if result is not None:self.selected=result;self.token.clear();self.accept()
    def reject(self):
        self.cancelled=True;self.token.clear()
        if self.worker:self.worker.requestInterruption()
        super().reject()
    def closeEvent(self,event):self.reject();event.accept()


def download(editor,domain,automatic=False):
    from .online_metadata import gate
    if not gate(editor,domain+'inator',domain):return
    dialog=CatalogDownloadDialog(editor,domain)
    from .online_lookup import configure
    configure(dialog,domain+'inator',domain,automatic)
    if dialog.exec()!=QDialog.DialogCode.Accepted or dialog.selected is None:return
    baseline=deepcopy(editor.baseline)
    if domain=='stamp':editor.load(dialog.selected)
    else:editor.fill(SimpleNamespace(**dialog.selected))
    editor.baseline=baseline
    editor.status.setText('Downloaded metadata reviewed. Select Save to commit the draft.')


def attach_catalog_ui(editor,layout,domain):
    editor.catalog_metadata={}
    from .thumbnails import ThumbnailChoice
    editor.thumbnail = ThumbnailChoice(editor.store.path.parent, editor)
    layout.addWidget(editor.thumbnail)
    def changed():
        metadata = dict(editor.catalog_metadata)
        if editor.thumbnail.value(): metadata['thumbnail_path'] = editor.thumbnail.value()
        else: metadata.pop('thumbnail_path', None)
        editor.catalog_metadata = metadata
        editor.update_status()
    editor.thumbnail.changed.connect(changed)
    button=QPushButton('Download metadata…');button.clicked.connect(lambda:download(editor,domain));layout.addWidget(button)
    from .metadata_fields_ui import edit_catalog_fields
    edit=QPushButton('Edit catalog fields…');edit.clicked.connect(lambda:edit_catalog_fields(editor,domain));layout.addWidget(edit)
    editor.catalog_details=QPlainTextEdit();editor.catalog_details.setReadOnly(True);editor.catalog_details.setMaximumHeight(100)
    editor.catalog_details.setPlaceholderText('Downloaded catalog details and source information appear here.')
    layout.addWidget(editor.catalog_details)


def fill_catalog_ui(editor,record):
    editor.catalog_metadata=deepcopy(record.get('catalog_metadata',{}))
    editor.thumbnail.blockSignals(True)
    editor.thumbnail.set_value(editor.catalog_metadata.get('thumbnail_path', ''))
    editor.thumbnail.blockSignals(False)
    editor.catalog_details.setPlainText(display(editor.catalog_metadata))
