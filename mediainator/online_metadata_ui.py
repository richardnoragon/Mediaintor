"""Online consent settings and imported-item review, without silent metadata writes."""
from pathlib import Path
from PyQt6.QtCore import Qt,QTimer,QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QComboBox,QPlainTextEdit,QPushButton,
 QDialogButtonBox,QListWidget,QHBoxLayout,QMessageBox,QLineEdit)
from .online_metadata import BUILTINS,EXCLUDED,Preferences,context,origin,website_text


class SettingsDialog(QDialog):
    def __init__(self,parent,module,prefs=None,provider=None):
        super().__init__(parent);self.module=module;self.prefs=prefs or context(parent)
        self.setWindowTitle('Online metadata settings — '+module.removesuffix('inator').title()+'-inator')
        self.resize(650,460);layout=QVBoxLayout(self)
        note=QLabel('Online lookup sends item titles/identifiers or the source-page URL to the selected website. File contents, private notes and your collection are not uploaded. Every import still requires review and Save. Artwork URLs supplied by the provider may be contacted after review. Cached artwork remains available offline. API credentials are held only for this application session.');note.setWordWrap(True);layout.addWidget(note)
        self.value=self.prefs.load(module)
        self.consent=QComboBox()
        for label,key in [('Ask before going online','ask'),('Allow lookup after adding files','allow'),('Do not look up metadata online','deny')]:self.consent.addItem(label,key)
        self.consent.setCurrentIndex(self.consent.findData(self.value['consent']));layout.addWidget(self.consent)
        self.provider=QComboBox()
        for key,label,url in BUILTINS[module]:self.provider.addItem(label,key)
        self.provider.setCurrentIndex(max(0,self.provider.findData(provider or self.value['provider'])));layout.addWidget(self.provider)
        self.destinations=QLabel();self.destinations.setTextFormat(Qt.TextFormat.PlainText);self.destinations.setWordWrap(True);layout.addWidget(self.destinations)
        self.provider.currentIndexChanged.connect(self.describe)
        from .metadata_connection import CREDENTIALS
        self.credential=QLineEdit();self.credential.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.credential)
        self.credential.textEdited.connect(self.remember_credential)
        self.test_provider=QPushButton('Test provider URL / credentials')
        self.test_provider.clicked.connect(lambda:self.test_connection(False));layout.addWidget(self.test_provider)
        self.worker=None;self.describe()
        test_note=QLabel('Testing makes a one-time online request to the displayed provider, or to the website on the current line. It uses a fixed public search, changes no catalog data and does not save online permission. Credentials remain in memory for this session only.')
        test_note.setWordWrap(True);layout.addWidget(test_note)
        layout.addWidget(QLabel('Additional websites: one HTTPS address per line. These are manual lookup links; adding a URL does not install a connector.'))
        self.websites=QPlainTextEdit('\n'.join(self.value['websites']));layout.addWidget(self.websites)
        self.approved=QLabel('Approved source websites: '+(', '.join(self.value['approved_origins']) or 'None'))
        self.approved.setTextFormat(Qt.TextFormat.PlainText);self.approved.setWordWrap(True);layout.addWidget(self.approved)
        reset=QPushButton('Forget source-website approvals')
        def forget():self.value['approved_origins']=[];self.approved.setText('Approvals will be cleared when you Save.')
        reset.clicked.connect(forget);layout.addWidget(reset)
        manual=QPushButton('Open website on current line…')
        def open_manual():
            url=self.websites.textCursor().block().text().strip()
            try:origin(url)
            except ValueError as exc:self.status.setText(str(exc));return
            if QMessageBox.question(self,'Open manual website','Open this website in your browser?\n'+url)==QMessageBox.StandardButton.Yes:QDesktopServices.openUrl(QUrl(url))
        manual.clicked.connect(open_manual);layout.addWidget(manual)
        self.test_website=QPushButton('Test website on current line')
        self.test_website.clicked.connect(lambda:self.test_connection(True));layout.addWidget(self.test_website)
        self.status=QLabel();self.status.setTextFormat(Qt.TextFormat.PlainText);self.status.setWordWrap(True);layout.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.finished.connect(self.stop_test)
    def remember_credential(self, value):
        from .online_metadata import SESSION_KEYS
        SESSION_KEYS[(self.prefs.profile,self.module,self.provider.currentData())]=value
    def stop_test(self,*_):
        if self.worker:self.worker.requestInterruption()
    def test_connection(self, website):
        from .metadata_connection import probe
        from .coin_metadata_dialog import Worker,_workers
        from .coin_metadata import Numista
        if self.worker and self.worker.isRunning():return
        provider=self.provider.currentData()
        url=self.websites.textCursor().block().text().strip() if website else ''
        if website:
            try:origin(url)
            except ValueError:self.status.setText('Select a line containing a valid HTTPS website address.');return
        credential='' if website else self.credential.text().strip()
        self.status.setText('Testing '+(origin(url) if website else self.provider.currentText())+'…')
        self.test_provider.setEnabled(False);self.test_website.setEnabled(False)
        worker=Worker(lambda get:probe(self.module,provider,credential,url),Numista(''))
        self.worker=worker;_workers.add(worker)
        worker.result.connect(self.test_result)
        worker.failure.connect(lambda _:self.test_result('Connection test failed.'))
        worker.finished.connect(lambda:_workers.discard(worker))
        worker.finished.connect(self.test_finished)
        worker.finished.connect(worker.deleteLater)
        worker.start()
    def test_finished(self):
        worker=self.sender()
        worker.operation=None
        if self.worker is worker:self.worker=None
    def test_result(self, result):
        self.status.setText(result);self.test_provider.setEnabled(self.provider.currentData()!='structured');self.test_website.setEnabled(True)
        self.worker=None
    def describe(self):
        from .metadata_connection import CREDENTIALS
        from .online_metadata import SESSION_KEYS
        provider=self.provider.currentData()
        self.credential.setVisible(provider in CREDENTIALS)
        self.credential.setPlaceholderText(CREDENTIALS.get(provider,''))
        self.credential.setText(SESSION_KEYS.get((self.prefs.profile,self.module,provider),''))
        self.test_provider.setEnabled(provider!='structured' and not (self.worker and self.worker.isRunning()))
        self.destinations.setText('Will contact:\n'+(website_text(self.module,self.provider.currentData()) or 'The exact source-page website shown for each item. New website origins require separate approval.'))
    def save(self):
        try:
            websites=list(dict.fromkeys(s.strip() for s in self.websites.toPlainText().splitlines() if s.strip()))
            self.prefs.save(self.module,dict(self.value,consent=self.consent.currentData(),provider=self.provider.currentData(),websites=websites))
        except (ValueError,OSError) as exc:self.status.setText(str(exc));return
        self.accept()


def open_settings(parent,module):
    if module not in EXCLUDED:SettingsDialog(parent,module).exec()


class ImportReview(QDialog):
    def __init__(self,panel,module,ids):
        super().__init__(panel);self.panel=panel;self.module=module;self.ids=[];self.processing=False
        self.prefs=context(panel);self.setWindowTitle('Imported files — online metadata review');self.resize(700,450)
        layout=QVBoxLayout(self)
        self.note=QLabel();self.note.setWordWrap(True);self.note.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.note)
        self.list=QListWidget();layout.addWidget(self.list);self.add(ids)
        row=QHBoxLayout();layout.addLayout(row)
        settings=QPushButton('Consent / websites…');settings.clicked.connect(self.settings);row.addWidget(settings)
        self.review=QPushButton('Look up selected item…');self.review.clicked.connect(self.lookup);row.addWidget(self.review)
        self.links=QComboBox();row.addWidget(self.links)
        manual=QPushButton('Open manual website');manual.clicked.connect(self.open_link);row.addWidget(manual)
        close=QPushButton('Keep current / Close');close.clicked.connect(self.close);layout.addWidget(close)
        self.refresh()
        if self.prefs.load(module)['consent']=='allow':QTimer.singleShot(0,self.lookup)
    def add(self,ids):
        previous=len(self.ids)
        for ident in ids:
            if ident not in self.ids:
                self.ids.append(ident)
                try:item=self.item(ident);label=getattr(item,'title',ident)
                except Exception:label=ident
                self.list.addItem(label)
        if self.list.currentRow()<0 and self.ids:self.list.setCurrentRow(0)
        if hasattr(self,'review') and len(self.ids)>previous and not self.processing and self.prefs.load(self.module)['consent']=='allow':
            self.list.setCurrentRow(previous);QTimer.singleShot(0,self.lookup)
    def item(self,ident):
        p=self.panel
        if self.module=='bookinator':
            return next(b for b in p.books if b.uuid==ident or b.id==ident or str(b.id).rsplit(':',1)[-1]==ident)
        return p.store.get_item(ident) if self.module=='paperinator' else p.store.get(ident)
    def refresh(self):
        value=self.prefs.load(self.module);self.links.clear();self.links.addItems(value['websites'])
        self.review.setEnabled(value['consent']!='deny')
        self.note.setText('Files were added successfully. Current metadata is preserved until you review and save each item.\nConsent: '+value['consent']+'\nDestination: '+(website_text(self.module,value['provider']) or 'The item’s source-page website, subject to approval.'))
    def settings(self):
        if SettingsDialog(self,self.module,self.prefs).exec():
            self.refresh()
            if self.prefs.load(self.module)['consent']=='allow':self.lookup()
    def open_link(self):
        url=self.links.currentText()
        if url and QMessageBox.question(self,'Open website','Open this manual lookup website in your browser?\n'+url)==QMessageBox.StandardButton.Yes:QDesktopServices.openUrl(QUrl(url))
    def track_editor(self,editor,row):
        self.processing=True;self.review.setEnabled(False)
        watcher=QTimer(self);watcher.setInterval(100);closed=False
        def finished(*_):
            nonlocal closed
            if closed:return
            closed=True;watcher.stop();watcher.deleteLater()
            self.processing=False;self.refresh()
            self.list.item(row).setText(self.list.item(row).text()+' — review closed')
            if row+1<len(self.ids):
                self.list.setCurrentRow(row+1)
                if self.isVisible() and self.prefs.load(self.module)['consent']=='allow':QTimer.singleShot(0,self.lookup)
        editor.finished.connect(finished)
        from PyQt6 import sip
        watcher.timeout.connect(lambda:finished() if sip.isdeleted(editor) or not editor.isVisible() else None)
        watcher.start()

    def lookup(self):
        if self.processing:return
        row=self.list.currentRow()
        if row<0:return
        if self.prefs.load(self.module)['consent']!='allow':
            self.settings();return
        try:
            item=self.item(self.ids[row]);p=self.panel
            if self.module=='bookinator':
                if not p.editor_review():return
                if p.editor:p.editor.approve_parent_close();p.editor.close()
                p.state['selected_book']=item.id;p.edit_metadata()
                editor=p.editor
                if editor is None:self.note.setText('Wait for the library to finish loading, then retry lookup.');return
                self.track_editor(editor,row)
                def ready():
                    from PyQt6 import sip
                    if sip.isdeleted(editor) or not self.isVisible():return
                    if editor.busy:QTimer.singleShot(100,ready)
                    elif editor.baseline is not None:editor.download_metadata()
                QTimer.singleShot(0,ready)
                self.note.setText('Review the downloaded book metadata, then Save metadata in its editor.');return
            if hasattr(p,'review_editor') and not p.review_editor():return
            if hasattr(p,'editor_review') and not p.editor_review():return
            if self.module in ('movieinator','musicinator'):
                editor=p.open_editor(item)
            elif self.module=='paperinator':
                if not p.review_editors():return
                from .paper_ui import ItemEditor
                editor=p.find_editor('item',item.id) or p.track(ItemEditor(p.store,item,p))
            else:
                from .collection_ui import CollectionEditor
                editor=CollectionEditor(p,item);p.editor=editor;editor.show()
            self.track_editor(editor,row)
            from .online_lookup import lookup_editor
            def begin():
                from PyQt6 import sip
                if sip.isdeleted(editor) or not editor.isVisible() or not self.isVisible():return
                try:lookup_editor(editor,self.module,automatic=True)
                except Exception as exc:self.note.setText('Metadata lookup unavailable: '+str(exc)+'. Current data is retained.')
            QTimer.singleShot(0,begin)
            self.note.setText('Lookup opened. Select the matching record, review Keep / Overwrite / Merge, then Save in the editor. Select another imported item here when ready.')
        except Exception as exc:self.note.setText('Cannot open metadata review: '+str(exc)+'. Imported files remain intact.')
