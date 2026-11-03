"""Dispatch approved provider lookups into the existing draft editors."""
from copy import deepcopy
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QListWidget,QMessageBox)
from .online_metadata import gate,context,SESSION_KEYS,origin


def configure(dialog,module,provider,automatic):
    prefs=context(dialog)
    if hasattr(dialog,'provider') and module=='bookinator':
        dialog.provider.setCurrentText('Google Books' if provider=='google' else 'Open Library')
    field=getattr(dialog,'token',None) or getattr(dialog,'key',None) or getattr(dialog,'api_key',None)
    if field is not None:
        key=(prefs.profile if prefs else '',module,provider)
        field.setText(SESSION_KEYS.get(key,''))
        field.textEdited.connect(lambda value:SESSION_KEYS.__setitem__(key,value))
    if automatic:QTimer.singleShot(0,dialog.search)


def lookup_editor(editor,module,automatic=False):
    prefs=context(editor);provider=prefs.load(module)['provider'] if prefs else {'coininator':'coin','stampinator':'stamp'}.get(module,'structured')
    if not gate(editor,module,provider):return
    if module in ('movieinator','musicinator','paperinator','stampinator'):
        from .catalog_download_ui import download
        download(editor,module.removesuffix('inator'),automatic=automatic);return
    if module=='coininator':
        editor.download_metadata(automatic=automatic);return
    dialog=SourceDialog(editor,module,automatic)
    if dialog.exec()==QDialog.DialogCode.Accepted and dialog.selected is not None:
        baseline=deepcopy(editor.baseline);editor.load(dialog.selected);editor.baseline=baseline
        editor.status.setText('Downloaded metadata is a draft. Save to commit, or discard to retain existing values.')


class SourceDialog(QDialog):
    def __init__(self,editor,module,automatic=False):
        super().__init__(editor);self.module=module;self.worker=None;self.records=[];self.selected=None;self.cancelled=False
        self.setWindowTitle('Online metadata — review source');self.resize(750,550)
        layout=QVBoxLayout(self);note=QLabel('Numista banknotes: enter your API key and select the matching note.' if module=='currencyinator' else 'Enter the original publisher/creator page URL. Only supported structured JSON-LD metadata is read; pages without it remain manual lookup sources. No file content is uploaded.')
        note.setWordWrap(True);layout.addWidget(note)
        values=editor.values();self.query=QLineEdit(values.get('title','') if module=='currencyinator' else values.get('source_url',''));layout.addWidget(self.query)
        self.key=QLineEdit();self.key.setEchoMode(QLineEdit.EchoMode.Password);self.key.setPlaceholderText('Numista API key (session only)');self.key.setVisible(module=='currencyinator');layout.addWidget(self.key)
        button=QPushButton('Look up metadata');button.clicked.connect(self.search);layout.addWidget(button)
        self.list=QListWidget();layout.addWidget(self.list)
        load=QPushButton('Review selected result — Keep / Overwrite / Merge…');load.clicked.connect(self.use);layout.addWidget(load)
        self.status=QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        close=QPushButton('Cancel');close.clicked.connect(self.reject);layout.addWidget(close)
        configure(self,module,'banknote' if module=='currencyinator' else 'structured',automatic)
    def start(self,fn,receiver):
        if self.worker:return
        from .coin_metadata_dialog import Worker,_workers
        from .coin_metadata import Numista
        worker=Worker(fn,Numista(self.key.text()));self.worker=worker;_workers.add(worker)
        worker.result.connect(lambda value:receiver(value) if not self.cancelled else None)
        worker.failure.connect(lambda error:self.status.setText('Lookup failed: '+error) if not self.cancelled else None)
        def done():self.worker=None;_workers.discard(worker);worker.deleteLater()
        worker.finished.connect(done);self.status.setText('Downloading metadata…');worker.start()
    def search(self):
        if self.worker:return
        from .source_metadata import banknote_search,fetch_page
        if self.module=='currencyinator':
            if not self.key.text().strip():self.status.setText('Enter your Numista API key. Imported metadata is unchanged.');return
            if not gate(self,self.module,'banknote'):return
            query=self.query.text();self.start(lambda get:banknote_search(query,get),self.results)
        else:
            url=self.query.text().strip()
            try:site=origin(url)
            except ValueError as exc:self.status.setText(str(exc));return
            if not gate(self,self.module,'structured'):return
            prefs=context(self)
            if prefs:
                value=prefs.load(self.module)
                if site not in value['approved_origins']:
                    if QMessageBox.question(self,'Going online','Allow this module to download structured metadata from\n'+site+'\n\nThe page URL is sent; local files and private notes are not uploaded. Remember this website for this module?')!=QMessageBox.StandardButton.Yes:return
                    value['approved_origins'].append(site);prefs.save(self.module,value)
            self.start(lambda _:fetch_page(self.module,url),self.results)
    def results(self,records):
        self.records=records;self.list.clear()
        for record in records:self.list.addItem(str(record.get('title','Untitled')))
        self.status.setText(f'{len(records)} results. Select the matching record.' if records else 'No compatible metadata found. Keep current values or use a manual website link.')
    def use(self):
        if self.worker or self.list.currentRow()<0:return
        value=self.records[self.list.currentRow()]
        if self.module=='currencyinator':
            if not gate(self,self.module,'banknote'):return
            from .source_metadata import banknote_details
            self.start(lambda get:banknote_details(value['id'],get),self.review)
        else:self.review(value)
    def review(self,fields):
        from .catalog_download_ui import review
        value=review(self,self.module,self.parent().values(),fields)
        if value is not None:self.selected=value;self.accept()
    def reject(self):
        self.cancelled=True;self.key.clear()
        if self.worker:self.worker.requestInterruption()
        super().reject()
    def closeEvent(self,event):self.reject();event.accept()
