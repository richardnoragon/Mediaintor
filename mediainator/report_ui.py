"""Shared report configuration and printable, saveable HTML viewer."""
from copy import deepcopy
from pathlib import Path
import os
import json
import tempfile
from PyQt6.QtCore import Qt,QThread,pyqtSignal,QMimeData
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (QApplication,QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QLineEdit,
    QPushButton,QCheckBox,QListWidget,QListWidgetItem,QDialogButtonBox,QScrollArea,QWidget,QTextBrowser,QFileDialog,QMessageBox,QMenu,QMenuBar)
from PyQt6.QtPrintSupport import QPrinter,QPrintDialog
from .reports import ReportPreferences,owner_id,snapshot,render,enrich_books,label,DEFAULTS

_workers=set()


class ReportBrowser(QTextBrowser):
    def loadResource(self,*args):return None  # Reports never load remote images or linked files.


class ReportViewer(QDialog):
    def __init__(self,html,parent=None):
        super().__init__(parent);self.html=html;self.setWindowTitle('Report');self.resize(950,750)
        layout=QVBoxLayout(self);menu=QMenuBar();layout.setMenuBar(menu)
        file=menu.addMenu('File');file.addAction('Save as RTF…').triggered.connect(self.save_rtf);save=file.addAction('Save as HTML…');save.setShortcut(QKeySequence.StandardKey.Save);save.triggered.connect(self.save)
        print_action=file.addAction('Print…');print_action.setShortcut(QKeySequence.StandardKey.Print);print_action.triggered.connect(self.print_report)
        file.addAction('Close').triggered.connect(self.close)
        edit=menu.addMenu('Edit');self.browser=ReportBrowser();self.browser.setOpenLinks(False);self.browser.setOpenExternalLinks(False)
        self.browser.setHtml(html)
        actions=QHBoxLayout();layout.addLayout(actions)
        for title,callback in [('Save as RTF…',self.save_rtf),('Save as HTML…',self.save),('Copy to Clipboard',self.copy_report),('Print…',self.print_report)]:
            button=QPushButton(title);button.clicked.connect(callback);actions.addWidget(button)
        layout.addWidget(self.browser)
        edit.addAction('Copy to Clipboard (whole report)').triggered.connect(self.copy_report)
        copy=edit.addAction('Copy');copy.setShortcut(QKeySequence.StandardKey.Copy);copy.triggered.connect(self.browser.copy)
        select=edit.addAction('Select all');select.setShortcut(QKeySequence.StandardKey.SelectAll);select.triggered.connect(self.browser.selectAll)
        row=QHBoxLayout();layout.addLayout(row);self.search=QLineEdit();self.search.setPlaceholderText('Find in report');row.addWidget(self.search)
        find=QPushButton('Find next');row.addWidget(find);find.clicked.connect(self.find);self.search.returnPressed.connect(self.find)
        action=edit.addAction('Find');action.setShortcut(QKeySequence.StandardKey.Find);action.triggered.connect(self.search.setFocus)
        self.status=QLabel();layout.addWidget(self.status)
    def find(self):
        if not self.browser.find(self.search.text()):
            cursor=self.browser.textCursor();cursor.movePosition(cursor.MoveOperation.Start);self.browser.setTextCursor(cursor)
            self.status.setText('' if self.browser.find(self.search.text()) else 'No match.')
        else:self.status.clear()
    def copy_report(self):
        from .report_rtf import document_rtf
        data=QMimeData();data.setText(self.browser.toPlainText());data.setHtml(self.html)
        data.setData('text/rtf',document_rtf(self.browser.document()).encode('ascii'))
        QApplication.clipboard().setMimeData(data)
        self.status.setText('Entire report copied to the clipboard.')

    def save_rtf(self):
        from .report_rtf import document_rtf
        self.save_document('rtf',document_rtf(self.browser.document()))

    def save(self):
        self.save_document('html',self.html)

    def save_document(self,format,content):
        filter='Rich Text Format (*.rtf)' if format=='rtf' else 'HTML reports (*.html)'
        filename,_=QFileDialog.getSaveFileName(self,'Save report as '+format.upper(),'report.'+format,filter)
        if not filename:return
        path=Path(filename);temp=None
        try:
            fd,temp=tempfile.mkstemp(dir=path.parent,prefix='.report-')
            with os.fdopen(fd,'w',encoding='utf-8') as stream:stream.write(content)
            os.replace(temp,path);self.status.setText('Saved '+str(path))
        except OSError as exc:self.status.setText('Report not saved: '+str(exc))
        finally:
            if temp and Path(temp).exists():Path(temp).unlink()
    def print_report(self):
        printer=QPrinter(QPrinter.PrinterMode.HighResolution)
        if QPrintDialog(printer,self).exec()==QDialog.DialogCode.Accepted:self.browser.document().print(printer)


class ReportWorker(QThread):
    result=pyqtSignal(str);failure=pyqtSignal(str)
    def __init__(self,module,records,prefs,library,export=False):
        super().__init__(QApplication.instance());self.module=module;self.records=records;self.prefs=prefs;self.library=library;self.export=export
        QApplication.instance().aboutToQuit.connect(self.shutdown)
    def shutdown(self):self.requestInterruption();self.wait()
    def run(self):
        try:
            if self.module=='bookinator' and set(self.prefs['fields']) & {'description','publication_date','series_index','identifiers','publishers','languages'}:enrich_books(self.records,self.library)
            if self.isInterruptionRequested():return
            html=json.dumps(self.records) if self.export else render(self.module,self.records,self.prefs)
            if not self.isInterruptionRequested():self.result.emit(html)
        except Exception as exc:
            if not self.isInterruptionRequested():self.failure.emit(str(exc))


class ReportDialog(QDialog):
    def __init__(self,panel,module,hub,scope=None,export=False):
        super().__init__(panel);self.panel=panel;self.module=module;self.worker=None;self.cancelled=False;self.export_mode=export
        self.records,self.scopes=snapshot(panel,module)
        self.book_library=(getattr(getattr(panel,'loader',None),'root',None) or panel.library) if module=='bookinator' else None
        self.preferences=ReportPreferences(hub.store.path.parent,owner_id(hub),'export' if export else 'report');self.saved=self.preferences.load(module)
        self.setWindowTitle('Catalog export settings' if export else 'Report settings');self.resize(690,720);layout=QVBoxLayout(self)
        note=QLabel('Reports use saved catalog data, not unsaved editor drafts. Choose fields, preview, then save as RTF/HTML, copy or print. Five named preferences are available per user for this module; one can be the default.')
        if export:note.setText('Choose fields and record scope before exporting JSON. Save up to five configurations for this user and module, separately from reports. Saved scopes use the current records each time; specific record IDs are not saved. This is a selected-data export, not a backup. File contents are not copied.')
        note.setWordWrap(True);layout.addWidget(note)
        row=QHBoxLayout();layout.addLayout(row);self.slots=QComboBox();row.addWidget(self.slots)
        self.name=QLineEdit();self.name.setPlaceholderText('Preference name');row.addWidget(self.name)
        self.default=QCheckBox('Use as default');row.addWidget(self.default)
        menu=QMenuBar(self);layout.setMenuBar(menu);settings=menu.addMenu('Settings')
        for title,callback in [('Load preference',self.load_slot),('Save preference',self.save_slot),('Delete preference',self.delete_slot)]:
            settings.addAction(title).triggered.connect(callback)
        self.scope=QComboBox()
        for text,key in [('Selected item(s)','selected'),('Current collection / filtered results','view'),('Entire loaded catalog','all'),('Selected Paper collection / project','collection'),('Selected Paper notes','notes')]:
            if key in self.scopes:self.scope.addItem(f'{text} ({len(self.scopes[key])})',key)
        layout.addWidget(self.scope)
        settings.addAction('Choose export items…' if export else 'Choose report items…').triggered.connect(self.choose_items)
        self.sort=QComboBox();self.sort.addItem('Title A–Z','title');self.sort.addItem('Current displayed order','current');layout.addWidget(self.sort)
        self.paths=QCheckBox('Include full attachment/file paths');layout.addWidget(self.paths)
        row=QHBoxLayout();layout.addLayout(row)
        for title,state in [('Select all fields',True),('Clear fields',False)]:
            b=QPushButton(title);b.clicked.connect(lambda _,v=state:self.check_all(v));row.addWidget(b)
        scroll=QScrollArea();scroll.setWidgetResizable(True);content=QWidget();fields_layout=QVBoxLayout(content);scroll.setWidget(content);layout.addWidget(scroll)
        fields=set().union(*(r.keys() for r in self.records.values())) if self.records else {'title'}
        fields.update(f for preset in self.saved.values() for f in preset['options']['fields'])
        if module=='bookinator':fields.update(('description','publication_date','series_index','identifiers','publishers','languages'))
        self.fields={}
        for field in sorted(fields,key=label):
            box=QCheckBox(label(field));box.setObjectName('report_field_'+field);fields_layout.addWidget(box);self.fields[field]=box
        self.status=QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        row=QHBoxLayout();layout.addLayout(row);self.preview=QPushButton('Export catalog…' if export else 'Generate report');self.preview.clicked.connect(self.generate);row.addWidget(self.preview)
        close=QPushButton('Close');close.clicked.connect(self.reject);row.addWidget(close)
        self.refresh_slots()
        default=next((slot for slot,v in self.saved.items() if v['default']),None)
        if default:self.slots.setCurrentIndex(default-1);self.load_slot()
        else:
            basic=[f for f in ('title','author','authors','artists','year','country','tags','genres','synopsis','abstract','description','notes','body','attachments') if f in self.fields]
            self.apply(dict(DEFAULTS,fields=basic or ['title']))
        if scope:self.scope.setCurrentIndex(max(0,self.scope.findData(scope)));self.sort.setCurrentIndex(1 if scope in ('view','collection') else 0)
    def choose_items(self):
        dialog=QDialog(self);dialog.setWindowTitle('Choose export items' if self.export_mode else 'Choose report items');dialog.resize(500,500)
        layout=QVBoxLayout(dialog);items=QListWidget();layout.addWidget(items)
        for key,record in self.records.items():
            row=QListWidgetItem(str(record.get('title','Untitled')));row.setData(Qt.ItemDataRole.UserRole,key)
            row.setFlags(row.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            row.setCheckState(Qt.CheckState.Checked if key in self.scopes['selected'] else Qt.CheckState.Unchecked);items.addItem(row)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.scopes['selected']=[items.item(i).data(Qt.ItemDataRole.UserRole) for i in range(items.count()) if items.item(i).checkState()==Qt.CheckState.Checked]
            index=self.scope.findData('selected');self.scope.setItemText(index,f"Selected item(s) ({len(self.scopes['selected'])})");self.scope.setCurrentIndex(index)

    def check_all(self,value):
        for checkbox in self.fields.values():checkbox.setChecked(value)
    def values(self):return dict(fields=[k for k,w in self.fields.items() if w.isChecked()],scope=self.scope.currentData(),sort=self.sort.currentData(),paths=self.paths.isChecked())
    def apply(self,value):
        for field,box in self.fields.items():box.setChecked(field in value['fields'])
        for widget,key in ((self.scope,'scope'),(self.sort,'sort')):widget.setCurrentIndex(max(0,widget.findData(value[key])))
        self.paths.setChecked(value['paths'])
    def refresh_slots(self):
        current=max(0,self.slots.currentIndex());self.slots.clear()
        for slot in range(1,6):
            item=self.saved.get(slot);self.slots.addItem(f'{slot}: '+(item['name']+(' (default)' if item['default'] else '') if item else 'Empty'),slot)
        self.slots.setCurrentIndex(current)
    def load_slot(self):
        item=self.saved.get(self.slots.currentData())
        if not item:self.name.clear();self.default.setChecked(False);self.status.setText('Empty slot. Choose fields and save a preference.');return
        self.name.setText(item['name']);self.default.setChecked(item['default']);self.apply(item['options']);self.status.setText('Preference loaded.')
    def save_slot(self):
        slot=self.slots.currentData()
        if slot in self.saved and QMessageBox.question(self,'Replace report preference','Replace '+self.saved[slot]['name']+' with these choices?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            self.preferences.save(self.module,self.slots.currentData(),self.name.text(),self.values(),self.default.isChecked())
            self.saved=self.preferences.load(self.module);self.refresh_slots();self.status.setText('Preference saved for this user and module.')
        except Exception as exc:self.status.setText('Preference not saved: '+str(exc))
    def delete_slot(self):
        slot=self.slots.currentData()
        if slot not in self.saved:return
        if QMessageBox.question(self,'Delete report preference','Delete '+self.saved[slot]['name']+'?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:self.preferences.delete(self.module,slot);self.saved=self.preferences.load(self.module);self.refresh_slots();self.status.setText('Preference deleted.')
        except Exception as exc:self.status.setText(str(exc))
    def generate(self):
        if self.worker:return
        from .reports import options
        try:
            prefs=options(self.values());records=[deepcopy(self.records[k]) for k in self.scopes[prefs['scope']]]
            if not records:raise ValueError('There are no items in this scope. Select items or choose another scope.')
        except ValueError as exc:self.status.setText(str(exc));return
        self.generated_prefs=prefs
        worker=ReportWorker(self.module,records,prefs,self.book_library,self.export_mode)
        self.worker=worker;_workers.add(worker);self.preview.setEnabled(False);self.status.setText('Preparing export…' if self.export_mode else 'Generating report…')
        worker.result.connect(self.ready);worker.failure.connect(self.failed);worker.finished.connect(self.finished_worker)
        def release():_workers.discard(worker);worker.deleteLater()
        worker.finished.connect(release);worker.start()
    def export_catalog(self,records,prefs):
        from .reports import scrub
        from .import_store import atomic_json
        if prefs['sort']=='title':records.sort(key=lambda r:str(r.get('title','')).casefold())
        payload={'schema':2,'module':self.module,'fields':prefs['fields'],'scope':prefs['scope'],
                 'items':[{field:scrub(record.get(field),prefs['paths'],'notes' in prefs['fields'],field)
                           for field in prefs['fields'] if field in record} for record in records]}
        path,_=QFileDialog.getSaveFileName(self,'Export catalog',self.module+'.json','JSON (*.json)')
        if not path:return
        try:atomic_json(path,payload)
        except (OSError,ValueError) as exc:self.status.setText('Export failed: '+str(exc));return
        self.status.setText(f'Exported {len(records)} record(s) to {path}')

    def ready(self,html):
        if self.cancelled:return
        if self.export_mode:
            self.export_catalog(json.loads(html),self.generated_prefs);return
        self.viewer=ReportViewer(html,self);self.viewer.show();self.status.setText('Report ready. Save as RTF/HTML, copy to the clipboard or print in the report window.')
    def failed(self,message):
        if not self.cancelled:self.status.setText('Report could not be generated: '+message)
    def finished_worker(self):
        self.worker=None
        if not self.cancelled:self.preview.setEnabled(True)
    def reject(self):
        self.cancelled=True
        if self.worker:self.worker.requestInterruption()
        super().reject()
    def closeEvent(self,event):self.reject();event.accept()


def install_reports(panel,module,hub):
    def open_report(scope=None):
        try:
            panel.report_dialog=ReportDialog(panel,module,hub,scope);panel.report_dialog.show()
        except Exception as exc:QMessageBox.warning(panel,'Cannot create report',str(exc))
    panel.open_report=open_report
    def open_export():
        try:
            panel.export_dialog=ReportDialog(panel,module,hub,export=True);panel.export_dialog.show()
        except Exception as exc:QMessageBox.warning(panel,'Cannot export catalog',str(exc))
    panel.open_export=open_export
    from PyQt6.QtGui import QAction
    panel.export_action=QAction('Catalog exporter…',panel)
    panel.export_action.triggered.connect(open_export)
    from .database_info import REPORT_MENU_MODULES
    if module in REPORT_MENU_MODULES:
        from PyQt6.QtGui import QAction
        panel.report_action = QAction('Report generator…', panel)
        panel.report_action.setObjectName('generate_report')
        panel.report_action.triggered.connect(lambda: open_report())
    else:
        button=QPushButton('Report generator…');button.setObjectName('generate_report');button.clicked.connect(lambda:open_report())
        panel.layout().insertWidget(1,button)
    def context(view,position,collection=False,notes=False):
        index=view.indexAt(position)
        if index.isValid() and not view.selectionModel().isSelected(index):view.setCurrentIndex(index)
        menu=QMenu(view)
        if notes:menu.addAction('Generate Report from Selected Notes…',lambda:open_report('notes'))
        elif collection:menu.addAction('Generate Report from Collection…',lambda:open_report('collection'))
        else:
            menu.addAction('Generate Report from Selected Item(s)…',lambda:open_report('selected'))
            menu.addAction('Generate Report from Current Collection / Search…',lambda:open_report('view'))
        menu.exec(view.viewport().mapToGlobal(position))
    for attr in ('grid','table'):
        view=getattr(panel,attr,None)
        if view is not None:
            # Append report actions without replacing an existing module context menu.
            from PyQt6.QtGui import QAction
            for title,scope in [('Generate Report from Selected Item(s)…','selected'),('Generate Report from Current Collection / Search…','view')]:
                action=QAction(title,view);action.triggered.connect(lambda _,s=scope:open_report(s));view.addAction(action)
            if view.contextMenuPolicy()==Qt.ContextMenuPolicy.DefaultContextMenu:
                view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                view.customContextMenuRequested.connect(lambda point,v=view:context(v,point))
    if module=='paperinator':
        notes=panel.note_list
        notes.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu);notes.customContextMenuRequested.connect(lambda point:context(notes,point,notes=True))
        view=panel.container_list
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu);view.customContextMenuRequested.connect(lambda point:context(view,point,True))
