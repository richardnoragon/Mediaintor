"""Document-inator file workspace and durable processing history."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from contextlib import closing
import json,shutil,subprocess
from PyQt6.QtCore import QTimer,Qt,QUrl
from PyQt6.QtGui import QAction,QDesktopServices
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QListWidget,
    QAbstractItemView,QComboBox,QLineEdit,QSpinBox,QFileDialog,QTableWidget,QTableWidgetItem,QMessageBox,QDialog,QDialogButtonBox)
from .document_core import DocumentJobs,OPERATIONS
from .collection_store import Item

class DocumentPanel(QWidget):
    def __init__(self,spec,state,save,store=None,activity=None):
        super().__init__();self.spec=spec;self.state=state;self.save=save;self.activity=activity
        self.legacy_path=store.path if store else None
        self.store=DocumentJobs(store.path.with_name('DocumentJobs.sqlite')) if store else None
        self.editor=None;self.import_dialog=None;self.future=None;self.items=[];self.visible=[];self.load_error='';self.metadata={}
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.actions={}
        for key,title,fn in [('add','Add input files…',self.add_files),('refresh','Refresh',self.reload),('export','Export job history…',lambda:self.open_export())]:
            action=QAction(title,self);action.triggered.connect(fn);self.actions[key]=action
        self.run_action=QAction('Process files',self);self.run_action.triggered.connect(self.start)
        self.office_action=QAction('Edit Office working copies…',self);self.office_action.triggered.connect(self.prepare_office)
        self.retry_action=QAction('Retry failed jobs',self);self.retry_action.triggered.connect(self.retry)
        self.log_action=QAction('View / save error log…',self);self.log_action.triggered.connect(self.error_log)
        self.metadata_action=QAction('PDF metadata settings…',self);self.metadata_action.triggered.connect(self.edit_metadata)
        layout=QVBoxLayout(self);layout.addWidget(QLabel('Current Workspace — PDF and Office processing. Originals are always preserved.'))
        self.inputs=QListWidget();self.inputs.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.inputs.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove);layout.addWidget(self.inputs)
        row=QHBoxLayout();layout.addLayout(row)
        for title,fn in [('Add files…',self.add_files),('Remove selected inputs',self.remove_inputs),('Clear inputs',self.inputs.clear)]:
            button=QPushButton(title);button.clicked.connect(fn);row.addWidget(button)
        layout.addWidget(QLabel('Drag inputs to set merge order. All listed files are processed; other operations create one job per file.'))
        form=QFormLayout();layout.addLayout(form)
        self.operation=QComboBox();self.operation.addItems(OPERATIONS);form.addRow('Operation',self.operation)
        self.ocr_language=QComboBox()
        for title,code in [('English','eng'),('German','deu'),('English and German','eng+deu')]:self.ocr_language.addItem(title,code)
        self.ocr_language.setCurrentIndex(2);form.addRow('OCR language',self.ocr_language)
        self.page_range=QLineEdit();self.page_range.setPlaceholderText('1,3-5,2; blank = all pages');form.addRow('Pages / new order',self.page_range)
        self.angle=QComboBox();self.angle.addItems(['90','180','270']);form.addRow('Clockwise rotation',self.angle)
        self.insert_file=QLineEdit();row=QHBoxLayout();row.addWidget(self.insert_file);button=QPushButton('Choose PDF…');button.clicked.connect(self.pick_insert);row.addWidget(button);form.addRow('PDF to insert',row)
        self.insert_after=QSpinBox();self.insert_after.setRange(0,100000);form.addRow('Insert after page (0 = before first)',self.insert_after)
        self.destination=QLineEdit();row=QHBoxLayout();row.addWidget(self.destination);button=QPushButton('Choose output folder…');button.clicked.connect(self.pick_output);row.addWidget(button);form.addRow('Output folder',row)
        self.hint=QLabel();self.hint.setWordWrap(True);layout.addWidget(self.hint);self.operation.currentTextChanged.connect(self.operation_changed);self.operation_changed()
        self.run_button=QPushButton('Process files');self.run_button.clicked.connect(self.start);layout.addWidget(self.run_button)
        self.note=QLabel();self.note.setWordWrap(True);layout.addWidget(self.note)
        layout.addWidget(QLabel('Processing queue and job history'))
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(['Operation / input','Status','Outputs','Error'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);layout.addWidget(self.table)
        self.grid=QListWidget(self);self.grid.hide();self.view=QComboBox(self);self.view.addItem('List');self.view.hide()
        self.table.itemSelectionChanged.connect(self.selection_changed)
        row=QHBoxLayout();layout.addLayout(row)
        for title,fn in [('Open selected output',self.open_output),('Edit output in LibreOffice',self.edit_output),('Retry failed jobs',self.retry)]:
            button=QPushButton(title);button.clicked.connect(fn);row.addWidget(button)
        self.worker_timer=QTimer(self);self.worker_timer.setInterval(300);self.worker_timer.timeout.connect(self.poll)
        self.refresh_timer=QTimer(self)
        if self.store:
            try:
                self.store.recover()
                with closing(self.store.connect()) as db:
                    db.execute('CREATE TABLE IF NOT EXISTS document_workspace(id INTEGER PRIMARY KEY,value TEXT)');db.commit()
                    saved=db.execute('SELECT value FROM document_workspace WHERE id=1').fetchone()
                if saved:self.restore_workspace(json.loads(saved[0]))
            except Exception as exc:self.load_error=str(exc)
        self.reload()
        self.actions['add'].setEnabled(bool(self.store))
        self.office_action.setEnabled(bool(self.store));self.run_action.setEnabled(bool(self.store));self.run_button.setEnabled(bool(self.store))
        if not self.store:self.note.setText('Select a writable workspace database in Settings to process documents.')
    def operation_changed(self,*_):
        op=self.operation.currentText();self.ocr_language.setEnabled(op.startswith('OCR')); self.page_range.setEnabled(op in ('Split PDF','Rotate pages','Reorder pages','Delete pages','Extract pages'))
        self.angle.setEnabled(op=='Rotate pages');self.insert_file.setEnabled(op=='Insert pages');self.insert_after.setEnabled(op=='Insert pages')
        self.hint.setText('PDF-to-Office produces text-only reconstructions, not original layout. Tables use text spacing and need review. Use OCR first for scanned pages. Native Office files can be edited as working copies in LibreOffice.' if op.startswith('PDF to') or 'tables' in op else 'Each job creates a new output subfolder. Existing files are never overwritten. Merge uses input order; Insert adds the entire chosen PDF.')
        if op.startswith('OCR'):self.hint.setText('OCR creates new searchable PDF and text files. Review recognition accuracy. Originals are preserved; scanned pages are rasterized at 200 dpi. Large jobs have the existing processing time limit.')
        if op=='Edit Office working copy':self.hint.setText('Creates verified editable copies and opens them in LibreOffice Writer, Calc or Impress. Save changes there. Existing originals are never opened for editing; Office windows remain independent of this module.')
    def workspace(self):return dict(inputs=[self.inputs.item(i).text() for i in range(self.inputs.count())],operation=self.operation.currentText(),ocr_language=self.ocr_language.currentData(),pages=self.page_range.text(),angle=int(self.angle.currentText()),insert_file=self.insert_file.text(),insert_after=self.insert_after.value(),destination=self.destination.text(),metadata=self.metadata)
    def restore_workspace(self,value):
        self.ocr_language.setCurrentIndex(max(0,self.ocr_language.findData(value.get('ocr_language','eng+deu'))))
        self.inputs.addItems(value.get('inputs',[]));self.operation.setCurrentText(value.get('operation',OPERATIONS[0]));self.page_range.setText(value.get('pages',''));self.angle.setCurrentText(str(value.get('angle',90)));self.insert_file.setText(value.get('insert_file',''));self.insert_after.setValue(value.get('insert_after',0));self.destination.setText(value.get('destination',''));self.metadata=value.get('metadata',{})
    def save_workspace(self):
        if self.store:
            with closing(self.store.connect()) as db,db:db.execute('INSERT OR REPLACE INTO document_workspace VALUES(1,?)',(json.dumps(self.workspace()),))
    def add_files(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Add document inputs','','Documents (*.pdf *.doc *.docx *.odt *.rtf *.xls *.xlsx *.ods *.ppt *.pptx *.odp *.png *.jpg *.jpeg *.tif *.tiff *.bmp);;All files (*)')
        existing={self.inputs.item(i).text() for i in range(self.inputs.count())}
        self.inputs.addItems([p for p in paths if p not in existing])
    def remove_inputs(self):
        for item in self.inputs.selectedItems():self.inputs.takeItem(self.inputs.row(item))
    def pick_insert(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose PDF to insert','','PDF (*.pdf)')
        if path:self.insert_file.setText(path)
    def pick_output(self):
        path=QFileDialog.getExistingDirectory(self,'Choose output folder')
        if path:self.destination.setText(path)
    def edit_metadata(self):
        dialog=QDialog(self);dialog.setWindowTitle('PDF metadata settings');form=QFormLayout(dialog);fields={}
        for key in ('Title','Author','Subject','Keywords'):
            fields[key]=QLineEdit(self.metadata.get(key,''));form.addRow(key,fields[key])
        form.addRow(QLabel('Applies to copies created by Edit PDF metadata; originals remain unchanged.'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);form.addRow(buttons);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
        if dialog.exec()==QDialog.DialogCode.Accepted:self.metadata={k:w.text() for k,w in fields.items()};self.operation.setCurrentText('Edit PDF metadata')
    def prepare_office(self):
        if self.busy():return
        self.operation.setCurrentText('Edit Office working copy')
        if not self.inputs.count():self.add_files()
        if not self.destination.text().strip():self.pick_output()
        self.start()
    def launch_office(self,path):
        path=Path(path)
        extensions={'.doc':'--writer','.docx':'--writer','.odt':'--writer','.rtf':'--writer',
                    '.xls':'--calc','.xlsx':'--calc','.ods':'--calc','.ppt':'--impress','.pptx':'--impress','.odp':'--impress'}
        mode=extensions.get(path.suffix.lower())
        if not mode or not path.is_file():raise ValueError('Select an existing Office output file. Convert PDFs to Office first.')
        executable=shutil.which('libreoffice')
        if not executable:raise ValueError('LibreOffice is not installed. The working copy is retained; install LibreOffice and choose Edit output again.')
        subprocess.Popen([executable,mode,str(path.resolve())],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    def edit_output(self):
        item=self.current()
        if not item or not item.fields['outputs']:return
        from PyQt6.QtWidgets import QInputDialog
        paths=item.fields['outputs'];path=paths[0]
        if len(paths)>1:
            path,ok=QInputDialog.getItem(self,'Edit Office output','Working copy',paths,0,False)
            if not ok:return
        try:self.launch_office(path);self.note.setText('LibreOffice requested. Save changes in the Office window; Document-inator does not track or close it.')
        except (ValueError,OSError) as exc:QMessageBox.warning(self,'Office editor unavailable',str(exc))
    def start(self):
        if self.busy() or not self.store:return
        spec=self.workspace()
        if not spec['inputs'] or not spec['destination'].strip():self.note.setText('Choose input files and an output folder first.');return
        if QMessageBox.question(self,'Process documents',f"Run {spec['operation']} on {len(spec['inputs'])} input file(s)? Originals will be preserved; failures will be logged and processing will continue.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return
        try:
            self.save_workspace()
            specs=[spec] if spec['operation']=='Merge PDFs' else [dict(spec,inputs=[p]) for p in spec['inputs']]
            self.submit([self.store.add(s) for s in specs])
        except Exception as exc:self.note.setText(str(exc))
    def submit(self,ids):
        self.batch_ids=set(ids)
        self.future=self.executor.submit(self.store.run,ids);self.run_action.setEnabled(False);self.run_button.setEnabled(False);self.worker_timer.start();self.note.setText('Processing in background…');self.reload()
    def retry(self):
        if self.busy() or not self.store:return
        selected={self.items[i.row()].id for i in self.table.selectionModel().selectedRows()}
        failed=[j for j in self.store.rows() if j['status'] in ('Failed','Interrupted') and (not selected or j['id'] in selected)]
        if not failed:self.note.setText('No failed or interrupted jobs in the selection. Clear the selection to retry all failures.');return
        if QMessageBox.question(self,'Retry failed jobs',f'Retry {len(failed)} job(s) using their original settings? New output folders will be created.')!=QMessageBox.StandardButton.Yes:return
        try:self.submit([self.store.add(j['spec'],j['id']) for j in failed])
        except Exception as exc:self.note.setText(str(exc))
    def poll(self):
        self.reload()
        if not self.future or not self.future.done():return
        future=self.future;self.future=None;self.worker_timer.stop();self.run_action.setEnabled(True);self.run_button.setEnabled(True)
        try:
            rows=[j for j in future.result() if j['id'] in self.batch_ids];self.note.setText(f"Batch complete: {sum(j['status']=='Success' for j in rows)} successful; {sum(j['status'] in ('Failed','Interrupted') for j in rows)} failed/interrupted. View the error log or retry failed jobs.")
            launches=[]
            for job in rows:
                if job['status']=='Success' and job['spec']['operation']=='Edit Office working copy':
                    for path in job['outputs']:
                        try:self.launch_office(path)
                        except (ValueError,OSError) as exc:launches.append(str(exc))
            if launches:self.note.setText('Working copies are saved, but the Office editor could not start: '+'; '.join(launches))
            elif any(j['spec']['operation']=='Edit Office working copy' and j['status']=='Success' for j in rows):self.note.setText(self.note.text()+' LibreOffice requested; save changes in its windows. History records copy preparation, not completion of editing.')
        except Exception as exc:self.note.setText(str(exc))
    def reload(self):
        try:rows=self.store.rows() if self.store else []
        except Exception as exc:self.note.setText(str(exc));return
        selected=self.state.get('selected_documentinator')
        self.items=[Item(j['id'],dict(title=j['spec']['operation']+' — '+Path(j['spec']['inputs'][0]).name,status=j['status'],operation=j['spec']['operation'],inputs=j['spec']['inputs'],outputs=j['outputs'],error=j['error'],created=j['created'],retry_of=j['retry_of']),1) for j in rows];self.visible=self.items
        self.table.blockSignals(True);self.table.setRowCount(len(rows))
        for row,(job,item) in enumerate(zip(rows,self.items)):
            for col,text in enumerate((item.title,job['status'],'\n'.join(job['outputs']),job['error'])):self.table.setItem(row,col,QTableWidgetItem(text))
            if item.id==selected:self.table.selectRow(row)
        self.table.blockSignals(False);self.table.resizeColumnsToContents()
    def current(self):
        row=self.table.currentRow();return self.items[row] if 0<=row<len(self.items) else None
    def selection_changed(self):
        item=self.current()
        if item:self.state['selected_documentinator']=item.id;self.save()
    def open_output(self):
        item=self.current()
        if not item or not item.fields['outputs']:return
        from PyQt6.QtWidgets import QInputDialog
        outputs=item.fields['outputs'];path=outputs[0]
        if len(outputs)>1:
            path,ok=QInputDialog.getItem(self,'Open output','File',outputs,0,False)
            if not ok:return
        if Path(path).is_file():QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else:QMessageBox.warning(self,'Output unavailable','The output file is missing or unavailable.')
    def error_log(self):
        from html import escape
        from .report_ui import ReportViewer
        rows=self.store.rows() if self.store else []
        self.log_viewer=ReportViewer('<h1>Document-inator error log</h1>'+''.join('<h2>'+escape(j['id'])+'</h2><pre>'+escape(json.dumps(j,indent=2))+'</pre>' for j in rows if j['status'] in ('Failed','Interrupted')),self);self.log_viewer.show()
    def busy(self):return self.future is not None
    def review_close(self):
        if self.busy():QMessageBox.information(self,'Processing documents','Wait for document jobs to finish before closing.');return False
        try:self.save_workspace();return True
        except Exception as exc:QMessageBox.warning(self,'Workspace not saved',str(exc));return False
    def unattended_close_blocked(self):return self.busy()
    def shutdown(self):self.worker_timer.stop();self.executor.shutdown(wait=False)
    def auto_refresh(self):
        if not self.busy():self.reload()
    def render(self):self.reload()
    def editor_review(self):return True
