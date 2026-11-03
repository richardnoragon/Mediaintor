"""Common Add/Edit/Attach/Trash/Restore workflows for Book, Movie and Music."""
from pathlib import Path
from uuid import uuid4
import json,sqlite3
from PyQt6.QtCore import QObject,QThread,pyqtSignal,Qt,QUrl
from PyQt6.QtGui import QAction,QDesktopServices
from PyQt6.QtWidgets import (QApplication,QDialog,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,
    QListWidgetItem,QPushButton,QCheckBox,QFileDialog,QMessageBox,QLineEdit,QFormLayout)
from .item_actions_store import ItemActionsStore
from .import_options import ImportOptions

class Operation(QThread):
    success=pyqtSignal(object);failure=pyqtSignal(str)
    def __init__(self,fn,parent):super().__init__(parent);self.fn=fn
    def run(self):
        try:self.success.emit(self.fn())
        except Exception as exc:self.failure.emit(str(exc))

class ItemActions(QObject):
    def __init__(self,panel,module):
        super().__init__(panel);self.panel=panel;self.module=module;self.worker=None;self.dialogs=[];self.add_dialog=None
        self.trash_view=QCheckBox('Trash');panel.layout().insertWidget(1,self.trash_view)
        self.trash_view.toggled.connect(self.switch_view)
        self.actions={}
        for key,label,fn in [('add','Add',self.add),('edit','Edit',self.edit),('attach','Attach Files',self.attach),
                             ('trash','Move to Trash',self.trash),('restore','Restore',lambda:self.trash(True))]:
            action=QAction(label,panel);action.triggered.connect(lambda checked=False,f=fn:f());self.actions[key]=action
        for view in (panel.grid,panel.table):
            view.selectionModel().currentChanged.connect(lambda *_:self.update())
            view.model().modelReset.connect(self.update)
        self.update()

    def items(self):
        return getattr(self.panel,{'bookinator':'books','movieinator':'movies','musicinator':'albums'}[self.module])

    def key(self,item):return item.uuid if self.module=='bookinator' else item.id

    def store(self):
        p=self.panel
        if self.module!='bookinator':
            if not p.store:raise ValueError('Select a catalog first.')
            p.store.initialize();return ItemActionsStore(p.store.path)
        if not p.library or not p.rating_store:raise ValueError('Choose and load a Calibre library first.')
        from .book_store import BookStore
        path=p.window().book_database;BookStore(path).initialize()
        identity=p.rating_store.identity
        return ItemActionsStore(path,json.dumps([identity['library'],identity['library_uuid']]))

    def selected(self):
        p=self.panel
        checked=p.bulk_selection if self.module=='bookinator' else p.checked_ids
        hidden=self.store().trash_ids()
        items=[i for i in self.items() if (self.key(i) in hidden)==self.trash_view.isChecked()]
        if checked:return [i for i in items if self.key(i) in checked]
        if self.module=='bookinator':return [i for i in items if i.id==p.state.get('selected_book')]
        current=p.current();return [i for i in items if current and i.id==current.id]

    def update(self):
        try:
            ready=(self.panel.compatibility_allowed and bool(self.panel.library) and bool(self.panel.rating_store)) if self.module=='bookinator' else bool(self.panel.store and not self.panel.load_error)
            chosen=bool(self.selected()) if ready else False
        except (OSError,ValueError,sqlite3.Error):ready=chosen=False
        busy=self.worker is not None
        for key,action in self.actions.items():
            action.setEnabled(ready and not busy and (key=='add' or chosen) and
                (self.trash_view.isChecked() if key=='restore' else not self.trash_view.isChecked()))
        self.trash_view.setEnabled(not busy)
        editor_action=getattr(self.panel,'metadata_action',None) or getattr(self.panel,'edit_action',None)
        if editor_action:editor_action.setEnabled(ready and chosen and not busy and not self.trash_view.isChecked())

    def switch_view(self):
        p=self.panel
        (p.bulk_selection if self.module=='bookinator' else p.checked_ids).clear()
        self.reload();self.update()

    def reload(self):
        if self.module=='bookinator':self.panel.render()
        else:self.panel.reload()
        self.update()

    def guard(self):
        if self.worker:return False
        if not self.actions['add'].isEnabled() and not self.trash_view.isChecked():return False
        p=self.panel
        if self.module=='bookinator':
            if p.import_active() or p.bulk_active() or (p.loader and p.loader.active):return False
        elif p.busy():return False
        return p.editor_review()

    def show(self,dialog):
        self.dialogs.append(dialog);dialog.show();return dialog

    def run(self,fn,receiver,on_finished=None):
        worker=Operation(fn,self);self.worker=worker;self.update()
        worker.success.connect(receiver)
        worker.failure.connect(lambda message:QMessageBox.warning(self.panel,'Action did not complete',message))
        def done():
            self.worker=None;self.update();worker.deleteLater()
            if on_finished:on_finished()
        worker.finished.connect(done);worker.start()

    def review_close(self):
        if self.worker:
            QMessageBox.information(self.panel,'Action in progress','Wait for the item action to finish before closing.');return False
        if self.add_dialog and self.add_dialog.isVisible() and not self.add_dialog.close():return False
        return True

    def close_dialogs(self):
        for dialog in self.dialogs:dialog.close()

    def add(self):
        if not self.guard() or self.trash_view.isChecked():return
        if self.module=='bookinator':
            if self.add_dialog and self.add_dialog.isVisible():self.add_dialog.raise_();return
            self.add_dialog=BlankBookDialog(self);self.show(self.add_dialog)
        else:getattr(self.panel,'add_movie' if self.module=='movieinator' else 'add_album')()

    def edit_one(self,item):
        if not self.guard():return
        p=self.panel
        if p.editor and not p.editor.close():return
        state_key={'bookinator':'selected_book','movieinator':'selected_movie','musicinator':'selected_album'}[self.module]
        p.state[state_key]=item.id;p.save()
        getattr(p,{'bookinator':'edit_metadata','movieinator':'edit_movie','musicinator':'edit_album'}[self.module])()

    def edit(self):
        if not self.guard() or self.trash_view.isChecked():return
        items=self.selected()
        if len(items)==1:self.edit_one(items[0]);return
        if not items:return
        dialog=QDialog(self.panel);dialog.setWindowTitle('Edit selected items');dialog.resize(600,420)
        layout=QVBoxLayout(dialog);layout.addWidget(QLabel(f'{len(items)} selected. Open each item in its dedicated metadata editor.'))
        listing=QListWidget();listing.addItems([i.title for i in items]);listing.setCurrentRow(0);layout.addWidget(listing)
        button=QPushButton('Edit selected item');layout.addWidget(button)
        def open_item():
            row=listing.currentRow()
            if row>=0:self.edit_one(items[row])
        button.clicked.connect(open_item);listing.itemDoubleClicked.connect(lambda *_:open_item())
        self.show(dialog)

    def trash(self,restore=False):
        if restore!=self.trash_view.isChecked() or not self.guard():return
        items=self.selected()
        if not items:return
        title='Restore' if restore else 'Move to Trash'
        if QMessageBox.question(self.panel,title,f'{title} {len(items)} selected item(s)? Catalog data and files are retained.',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return
        try:self.store().trash([self.key(i) for i in items],restore)
        except (ValueError,OSError,sqlite3.Error) as exc:QMessageBox.warning(self.panel,title,str(exc));return
        (self.panel.bulk_selection if self.module=='bookinator' else self.panel.checked_ids).clear()
        self.reload()

    def attach(self):
        if not self.guard() or self.trash_view.isChecked():return
        items=self.selected()
        if items:self.show(AttachmentDialog(self,items))

class AttachmentDialog(QDialog):
    def __init__(self,controller,items):
        super().__init__(controller.panel);self.controller=controller;self.ids=[controller.key(i) for i in items]
        self.setWindowTitle('Attach Files');self.resize(750,500)
        layout=QVBoxLayout(self);note=QLabel(f'Files will be attached to all {len(items)} selected item(s). Primary media and supporting documents are supported. Existing files and metadata are not replaced.');note.setWordWrap(True);layout.addWidget(note)
        self.options=ImportOptions(controller.panel);layout.addWidget(self.options)
        self.listing=QListWidget();layout.addWidget(self.listing)
        row=QHBoxLayout();layout.addLayout(row)
        self.choose=QPushButton('Choose files…');self.choose.clicked.connect(self.pick);row.addWidget(self.choose)
        open_button=QPushButton('Open attachment');open_button.clicked.connect(self.open);row.addWidget(open_button)
        self.status=QLabel();self.status.setWordWrap(True);layout.addWidget(self.status);self.refresh()
    def refresh(self):
        self.listing.clear()
        for entry in self.controller.store().attachments(self.ids):
            item=QListWidgetItem(entry['name']+' — '+entry['path']);item.setData(Qt.ItemDataRole.UserRole,entry['path']);self.listing.addItem(item)
    def pick(self):
        if self.controller.worker:return
        paths,_=QFileDialog.getOpenFileNames(self,'Attach files to selected items','','All files (*)')
        if not paths:return
        mode=self.options.mode()
        if QMessageBox.question(self,'Confirm attachments',f'{mode.title()} {len(paths)} file(s) and attach to {len(self.ids)} item(s)?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return
        store=self.controller.store();self.choose.setEnabled(False);self.options.setEnabled(False);self.status.setText('Attaching files…')
        previous={entry['id'] for entry in store.attachments(self.ids)}
        def finished(result):
            count,messages=result
            if count:
                from .online_metadata import imported
                imported(self.controller.panel,self.controller.module,[entry['item'] for entry in store.attachments(self.ids) if entry['id'] not in previous])
            self.refresh();self.status.setText(f'{count} attachment(s) saved. '+ '\n'.join(messages));self.choose.setEnabled(True);self.options.setEnabled(True)
        self.controller.run(lambda:store.attach(self.ids,paths,mode),finished,lambda:(self.choose.setEnabled(True),self.options.setEnabled(True)))
    def open(self):
        item=self.listing.currentItem()
        if item:
            path=Path(item.data(Qt.ItemDataRole.UserRole))
            if path.is_file():QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            else:self.status.setText('Attachment is missing: '+str(path))
    def closeEvent(self,event):
        if self.controller.worker:event.ignore()
        else:event.accept()
    def reject(self):
        if not self.controller.worker:super().reject()

class BlankBookDialog(QDialog):
    def __init__(self,controller):
        super().__init__(controller.panel);self.controller=controller;self.operation=str(uuid4());self.saved=False
        self.setWindowTitle('Add book');layout=QVBoxLayout(self);form=QFormLayout();layout.addLayout(form)
        self.title=QLineEdit();self.authors=QLineEdit();self.authors.setPlaceholderText('One or more authors separated by semicolons; optional')
        form.addRow('Title',self.title);form.addRow('Authors',self.authors)
        self.status=QLabel('Create a Calibre catalog entry without a file. Attach files afterwards.');self.status.setWordWrap(True);layout.addWidget(self.status)
        self.button=QPushButton('Save');self.button.clicked.connect(self.save);layout.addWidget(self.button)
    def save(self):
        if self.controller.worker:return
        title=self.title.text().strip()
        if not title:self.status.setText('Enter a title.');return
        p=self.controller.panel
        from .metadata import run_request
        request=dict(action='create_blank',library_uuid=p.rating_store.identity['library_uuid'],operation_uuid=self.operation,title=title,authors=[a.strip() for a in self.authors.text().split(';') if a.strip()] or ['Unknown'])
        self.button.setEnabled(False)
        def done(result):
            self.button.setEnabled(True)
            if result.get('error'):self.status.setText(result['error']);return
            self.saved=True;p.state['selected_book']=str(Path(p.library).resolve())+':'+str(result['book']);p.save()
            if p.loader:p.loader.load()
            self.status.setText('Book created. Close this dialog, then attach files from Actions.');self.title.setEnabled(False);self.authors.setEnabled(False);self.button.setEnabled(False)
        self.controller.run(lambda:run_request(p.library,request,p.window().store.path.parent/'metadata-recovery'),done,lambda:self.button.setEnabled(not self.saved))
    def closeEvent(self,event):
        if self.controller.worker:event.ignore();return
        if not self.saved and (self.title.text() or self.authors.text()):
            answer=QMessageBox.question(self,'Unsaved new book','Discard the unsaved new book?',QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)
            if answer!=QMessageBox.StandardButton.Discard:event.ignore();return
        event.accept()
    def reject(self):self.close()


def install(panel,module,menu):
    if not hasattr(panel,'item_actions'):panel.item_actions=ItemActions(panel,module)
    for action in panel.item_actions.actions.values():menu.addAction(action)
    panel.item_actions.update()
    if module!='bookinator':
        for name in ('add_button','edit_button','remove_button'):getattr(panel,name).hide()
