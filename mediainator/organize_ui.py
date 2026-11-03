"""Organization preview and recovery built on the shared collection/module UI."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
                            QFileDialog, QAbstractItemView, QTableWidget, QTableWidgetItem, QLabel, QMessageBox, QInputDialog)
from .collection_ui import CollectionPanel
from .organize_core import Organizer, analyze


class OrganizePanel(CollectionPanel):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for key in ('add','edit','import','attach','remove','restore'):
            self.actions[key].setVisible(False)
        from .organize_library import IntakeIndex
        self.index=IntakeIndex(self.store.path) if self.store else None
        self.reference_dialog=None;self.rules_dialog=None
        self.reference_action=QAction('File references / collections…',self);self.reference_action.triggered.connect(self.open_references)
        self.rules_action=QAction('Organization rules…',self);self.rules_action.triggered.connect(self.open_rules)
        self.duplicate_action=QAction('Find exact duplicates…',self);self.duplicate_action.triggered.connect(self.find_duplicates)
        for action in (self.reference_action,self.rules_action,self.duplicate_action):action.setEnabled(self.index is not None)
        self.setAcceptDrops(False)
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.future=None;self.operation='';self.preview=[];self.dialog=None
        self.worker_timer=QTimer(self);self.worker_timer.setInterval(100);self.worker_timer.timeout.connect(self.poll)
        self.organize_action=QAction('Analyze / organize folders…',self);self.organize_action.triggered.connect(self.open_organizer)
        self.undo_action=QAction('Undo organization batch…',self);self.undo_action.triggered.connect(self.undo_batch)
        self.organize_action.setEnabled(self.store is not None);self.undo_action.setEnabled(self.store is not None)

    def protected_roots(self):
        hub=self.window();roots=[hub.app_data]
        for attr in ('library','paper_library','collection_library'):
            value=getattr(hub,attr,None)
            if value:roots.append(Path(value))
        for attr in ('movie_catalog','music_catalog'):
            value=getattr(hub,attr,None)
            if value:roots.append(Path(value).parent)
        return [str(Path(root).resolve()) for root in roots]
    def open_references(self):
        if not self.index or self.busy():return
        from .organize_library_ui import IntakeDialog
        if not self.reference_dialog:self.reference_dialog=IntakeDialog(self)
        self.reference_dialog.reload_groups();self.reference_dialog.show();self.reference_dialog.raise_()
    def open_rules(self):
        if not self.index or self.busy():return
        from .organize_library_ui import RulesDialog
        if not self.rules_dialog:self.rules_dialog=RulesDialog(self)
        self.rules_dialog.show();self.rules_dialog.raise_()
    def scan_references(self):
        if self.busy() or not self.index:return
        path=QFileDialog.getExistingDirectory(self,'Scan unmanaged staging folder (references only)')
        if path:self.submit('scan',self.index.scan,path,self.protected_roots())
    def find_duplicates(self):
        if self.busy() or not self.index:return
        self.submit('duplicates',self.index.duplicates,self.protected_roots())
    def invalidate_if_open(self):
        if self.dialog:self.invalidate()
    def override_destination(self):
        if self.busy() or not self.preview:return
        row=self.preview_table.currentRow()
        if row<0:return
        folder,ok=QInputDialog.getText(self,'Override destination','Relative folder for this file and its companions')
        if not ok:return
        from .organize_library import apply_rules
        try:
            self.preview=apply_rules(self.preview,self.source.text(),self.destination.text(),overrides={self.preview[row]['source']:folder})
            self.show_preview()
        except ValueError as exc:QMessageBox.warning(self,'Invalid destination',str(exc))
    def show_preview(self):
        self.preview_table.setRowCount(len(self.preview))
        for row,r in enumerate(self.preview):
            for col,value in enumerate((r['source'],r['target'],r['problem'] or r.get('rule','Ready'))):self.preview_table.setItem(row,col,QTableWidgetItem(value))
        self.preview_table.resizeColumnsToContents();self.execute_button.setEnabled(any(not r['problem'] for r in self.preview))
    def sync_references(self):
        journal=Organizer(self.store.path)
        for batch in reversed(journal.batches()):
            for source,target,sha,mode,state in journal.rows(batch):
                if mode=='move':
                    if state=='undone':self.index.relocate(target,source)
                    elif state in ('copied','done') and not Path(source).exists() and Path(target).is_file():self.index.relocate(source,target)

    def busy(self):
        return getattr(self,'future',None) is not None or super().busy()

    def open_organizer(self):
        if self.busy():return
        if self.dialog:self.dialog.show();self.dialog.raise_();return
        self.dialog=QDialog(self);self.dialog.setWindowTitle('Analyze and organize folders');self.dialog.resize(1000,650)
        layout=QVBoxLayout(self.dialog)
        self.source=QLineEdit();self.destination=QLineEdit()
        for title,edit in [('Source folder',self.source),('Destination folder',self.destination)]:
            row=QHBoxLayout();row.addWidget(QLabel(title));row.addWidget(edit)
            button=QPushButton('Browse…');button.clicked.connect(lambda checked=False,e=edit: self.choose_folder(e));row.addWidget(button);layout.addLayout(row)
        self.preview_status=QLabel('Analyze first. Review every destination before confirming. Unclassified files stay in place.');self.preview_status.setWordWrap(True);layout.addWidget(self.preview_status)
        self.preview_table=QTableWidget(0,3);self.preview_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);self.preview_table.setHorizontalHeaderLabels(['Source','Destination','Review']);layout.addWidget(self.preview_table)
        from .import_options import ImportOptions
        self.file_options=ImportOptions(self);layout.addWidget(self.file_options)
        row=QHBoxLayout();layout.addLayout(row)
        self.analyze_button=QPushButton('Analyze / preview');self.analyze_button.clicked.connect(self.start_analysis);row.addWidget(self.analyze_button)
        report_button=QPushButton('View analysis report…');report_button.clicked.connect(self.analysis_report);row.addWidget(report_button)
        self.execute_button=QPushButton('Confirm and organize');self.execute_button.setEnabled(False);self.execute_button.clicked.connect(self.execute);row.addWidget(self.execute_button)
        self.source.textChanged.connect(self.invalidate);self.destination.textChanged.connect(self.invalidate)
        override=QPushButton('Override selected destination…');override.clicked.connect(self.override_destination);layout.addWidget(override)
        self.dialog.show()

    def choose_folder(self,edit):
        path=QFileDialog.getExistingDirectory(self,'Choose folder')
        if path:edit.setText(path)

    def invalidate(self):
        self.preview=[];self.execute_button.setEnabled(False)

    def submit(self,operation,fn,*args):
        self.operation=operation;self.future=self.executor.submit(fn,*args);self.worker_timer.start()
        if self.dialog:
            self.source.setEnabled(False);self.destination.setEnabled(False);self.analyze_button.setEnabled(False);self.execute_button.setEnabled(False)
        self.organize_action.setEnabled(False);self.undo_action.setEnabled(False)
        for dialog in (self.rules_dialog,self.reference_dialog):
            if dialog:dialog.setEnabled(False)

    def start_analysis(self):
        if self.busy():return
        self.preview=[]
        self.submit('analyze',analyze,self.source.text(),self.destination.text(),self.state.get('organize_documents','By type'),self.state.get('organize_subtitles','Language suffixes'),self.state.get('organize_videos','Movies'),self.state.get('organize_music','Preserve folders'),self.index.rules(),self.protected_roots())

    def analysis_report(self):
        from html import escape
        from .report_ui import ReportViewer
        html='<h1>Organize-inator analysis</h1>'
        for row in self.preview:
            html+='<p>'+escape(row['source'])+'<br>→ '+escape(row['target'])+'<br>'+escape(row['problem'] or 'Ready')+'</p>'
        self.analysis_viewer=ReportViewer(html);self.analysis_viewer.show()

    def execute(self):
        if self.busy() or not self.preview:return
        mode=self.file_options.mode()
        if QMessageBox.question(self,'Confirm organization',f'Organize {sum(not r["problem"] for r in self.preview)} files using {mode}? Review the preview before continuing.')!=QMessageBox.StandardButton.Yes:return
        self.submit('execute',self.run_execute,list(self.preview),mode,self.protected_roots())

    def run_execute(self,rows,mode,protected=()):
        journal=Organizer(self.store.path)
        try:batch=journal.execute(rows,mode,protected)
        finally:self.sync_references()
        self.store.save(dict(title='Organization '+datetime.now().isoformat(timespec='seconds'),batch=batch,notes=f'{len(rows)} analyzed files; handling: {mode}',status='Completed'))
        return batch

    def undo_batch(self):
        if self.busy() or not self.store:return
        batches=Organizer(self.store.path).batches()
        batch,ok=QInputDialog.getItem(self,'Undo organization','Batch (newest first)',batches,0,False)
        if ok and batch and QMessageBox.question(self,'Confirm undo','Restore this batch? Changed files will stop undo for review.')==QMessageBox.StandardButton.Yes:
            self.submit('undo',self.run_undo,batch,self.protected_roots())

    def run_undo(self,batch,protected=()):
        try:Organizer(self.store.path).undo(batch,protected)
        finally:self.sync_references()
        for item in self.store.load():
            if item.fields.get('batch')==batch:
                self.store.save(dict(item.fields,status='Undone'),item.id,item.revision)

    def poll(self):
        if not self.future.done():return
        future=self.future;self.future=None;self.worker_timer.stop()
        try:
            result=future.result()
            if self.operation=='scan':
                self.note.setText(f'{result} file references scanned; originals unchanged.')
                if self.reference_dialog:self.reference_dialog.refresh()
            elif self.operation=='duplicates':
                from html import escape
                from .report_ui import ReportViewer
                self.duplicates_viewer=ReportViewer('<h1>Exact duplicate review</h1><p>SHA-256 and size matched. No files were removed. Results are a point-in-time check.</p>'+''.join('<h2>Group '+str(i+1)+'</h2><pre>'+escape('\n'.join(paths))+'</pre>' for i,paths in enumerate(result)),self);self.duplicates_viewer.show()
                self.note.setText(f'{len(result)} exact-duplicate groups found. No deletion performed.')
            elif self.operation=='analyze':
                self.preview=result;self.preview_table.setRowCount(len(result))
                for row,r in enumerate(result):
                    for col,value in enumerate((r['source'],r['target'],r['problem'] or 'Ready')):self.preview_table.setItem(row,col,QTableWidgetItem(value))
                self.preview_table.resizeColumnsToContents()
                self.preview_status.setText(f'{sum(not r["problem"] for r in result)} ready; {sum(bool(r["problem"]) for r in result)} left in place. No files changed.')
            else:
                self.preview=[];self.reload();self.note.setText('Organization completed.' if self.operation=='execute' else 'Undo completed.')
                if self.dialog:self.preview_status.setText(self.note.text())
        except Exception as exc:
            self.preview=[];self.note.setText(str(exc))
            if self.dialog:self.preview_status.setText(str(exc)+' Review Undo organization batches if execution was interrupted.')
        self.organize_action.setEnabled(True);self.undo_action.setEnabled(True)
        for dialog in (self.rules_dialog,self.reference_dialog):
            if dialog:dialog.setEnabled(True)
        if self.reference_dialog:self.reference_dialog.refresh()
        if self.dialog:
            self.source.setEnabled(True);self.destination.setEnabled(True);self.analyze_button.setEnabled(True);self.execute_button.setEnabled(any(not r['problem'] for r in self.preview))

    def review_close(self):
        if self.busy():
            QMessageBox.information(self,'Operation in progress','Wait for analysis, organization or undo to finish before closing.');return False
        return super().review_close()

    def unattended_close_blocked(self):return self.busy() or super().unattended_close_blocked()

    def shutdown(self):
        for dialog in (self.reference_dialog,self.rules_dialog):
            if dialog:dialog.close()
        self.worker_timer.stop();self.executor.shutdown(wait=False);super().shutdown()
