"""Organization preview and recovery built on the shared collection/module UI."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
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
        self.setAcceptDrops(False)
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.future=None;self.operation='';self.preview=[];self.dialog=None
        self.worker_timer=QTimer(self);self.worker_timer.setInterval(100);self.worker_timer.timeout.connect(self.poll)
        self.organize_action=QAction('Analyze / organize folders…',self);self.organize_action.triggered.connect(self.open_organizer)
        self.undo_action=QAction('Undo organization batch…',self);self.undo_action.triggered.connect(self.undo_batch)
        self.organize_action.setEnabled(self.store is not None);self.undo_action.setEnabled(self.store is not None)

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

    def start_analysis(self):
        if self.busy():return
        self.preview=[]
        self.submit('analyze',analyze,self.source.text(),self.destination.text(),self.state.get('organize_documents','By type'),self.state.get('organize_subtitles','Language suffixes'),self.state.get('organize_videos','Movies'),self.state.get('organize_music','Preserve folders'))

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
        self.submit('execute',self.run_execute,list(self.preview),mode)

    def run_execute(self,rows,mode):
        journal=Organizer(self.store.path)
        batch=journal.execute(rows,mode)
        self.store.save(dict(title='Organization '+datetime.now().isoformat(timespec='seconds'),batch=batch,notes=f'{len(rows)} analyzed files; handling: {mode}',status='Completed'))
        return batch

    def undo_batch(self):
        if self.busy() or not self.store:return
        batches=Organizer(self.store.path).batches()
        batch,ok=QInputDialog.getItem(self,'Undo organization','Batch (newest first)',batches,0,False)
        if ok and batch and QMessageBox.question(self,'Confirm undo','Restore this batch? Changed files will stop undo for review.')==QMessageBox.StandardButton.Yes:
            self.submit('undo',self.run_undo,batch)

    def run_undo(self,batch):
        Organizer(self.store.path).undo(batch)
        for item in self.store.load():
            if item.fields.get('batch')==batch:
                self.store.save(dict(item.fields,status='Undone'),item.id,item.revision)

    def poll(self):
        if not self.future.done():return
        future=self.future;self.future=None;self.worker_timer.stop()
        try:
            result=future.result()
            if self.operation=='analyze':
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
        if self.dialog:
            self.source.setEnabled(True);self.destination.setEnabled(True);self.analyze_button.setEnabled(True);self.execute_button.setEnabled(any(not r['problem'] for r in self.preview))

    def review_close(self):
        if self.busy():
            QMessageBox.information(self,'Operation in progress','Wait for analysis, organization or undo to finish before closing.');return False
        return super().review_close()

    def unattended_close_blocked(self):return self.busy() or super().unattended_close_blocked()

    def shutdown(self):
        self.worker_timer.stop();self.executor.shutdown(wait=False);super().shutdown()
