"""Reference library and explicit custom-rule editing for intake folders."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLineEdit,QComboBox,QPushButton,QTableWidget,
 QTableWidgetItem,QAbstractItemView,QInputDialog,QMessageBox,QFileDialog,QLabel)

class IntakeDialog(QDialog):
    def __init__(self,panel):
        super().__init__(panel);self.panel=panel;self.index=panel.index;self.setWindowTitle('Unmanaged file references');self.resize(1000,650)
        layout=QVBoxLayout(self);layout.addWidget(QLabel('Collections, projects, topics and tags contain references only. No file content or location is changed here.'))
        row=QHBoxLayout();layout.addLayout(row);self.search=QLineEdit();self.search.setPlaceholderText('Search names, paths, classification, tags, notes and groups');row.addWidget(self.search)
        self.groups=QComboBox();row.addWidget(self.groups)
        self.table=QTableWidget(0,5);self.table.setHorizontalHeaderLabels(['Path','Classification','Tags','Groups','Notes']);self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);layout.addWidget(self.table)
        row=QHBoxLayout();layout.addLayout(row)
        for title,fn in [('Scan staging folder…',panel.scan_references),('New group…',self.new_group),('Assign group…',self.assign),('Remove from group',lambda:self.assign(True)),('Edit tags / notes…',self.annotate),('Forget references',self.forget),('Find exact duplicates',panel.find_duplicates)]:
            button=QPushButton(title);button.clicked.connect(fn);row.addWidget(button)
        self.status=QLabel();layout.addWidget(self.status);self.search.textChanged.connect(self.refresh);self.groups.currentIndexChanged.connect(self.refresh);self.reload_groups()
    def reload_groups(self):
        selected=self.groups.currentData();self.groups.blockSignals(True);self.groups.clear();self.groups.addItem('All references',None)
        for g in self.index.groups():self.groups.addItem(g['kind']+': '+g['name'],g['id'])
        self.groups.setCurrentIndex(max(0,self.groups.findData(selected)));self.groups.blockSignals(False);self.refresh()
    def refresh(self,*_):
        self.rows=self.index.files(self.search.text(),self.groups.currentData());self.table.setRowCount(len(self.rows))
        for i,row in enumerate(self.rows):
            for j,value in enumerate((row['path'],row['category'],row['tags'],', '.join(g['kind']+': '+g['name'] for g in row['groups']),row['notes'])):self.table.setItem(i,j,QTableWidgetItem(value))
        self.table.resizeColumnsToContents();self.status.setText(f'{len(self.rows)} references. Missing files remain listed until forgotten.')
    def selected(self):return [self.rows[i.row()]['id'] for i in self.table.selectionModel().selectedRows()]
    def new_group(self):
        kind,ok=QInputDialog.getItem(self,'New group','Type',['Collection','Project','Topic'],0,False)
        if not ok:return
        name,ok=QInputDialog.getText(self,'New '+kind,'Name')
        if ok and name.strip():self.index.group(kind,name);self.reload_groups()
    def assign(self,remove=False):
        ids=self.selected()
        if not ids:return
        groups=self.index.groups()
        if not groups:QMessageBox.information(self,'Groups','Create a collection, project or topic first.');return
        labels=[g['kind']+': '+g['name'] for g in groups];label,ok=QInputDialog.getItem(self,'Group membership','Group',labels,0,False)
        if ok:self.index.assign(ids,groups[labels.index(label)]['id'],remove);self.refresh()
    def annotate(self):
        ids=self.selected()
        if not ids:return
        first=next(r for r in self.rows if r['id']==ids[0]);tags,ok=QInputDialog.getText(self,'Edit tags','Comma-separated tags (replaces tags on selected references)',text=first['tags'] if len(ids)==1 else '')
        if not ok:return
        notes,ok=QInputDialog.getMultiLineText(self,'Edit notes','Notes (replaces notes on selected references)',first['notes'] if len(ids)==1 else '')
        if ok:self.index.annotate(ids,tags,notes);self.refresh()
    def forget(self):
        ids=self.selected()
        if ids and QMessageBox.question(self,'Forget references',f'Forget {len(ids)} references and their group memberships? Original files will remain untouched.')==QMessageBox.StandardButton.Yes:self.index.forget(ids);self.refresh()


class RulesDialog(QDialog):
    def __init__(self,panel):
        super().__init__(panel);self.panel=panel;self.index=panel.index;self.setWindowTitle('Organization rules');self.resize(800,500)
        layout=QVBoxLayout(self);layout.addWidget(QLabel('Higher priority wins; ties within a companion group must agree. Manual preview overrides take precedence. Rules never run automatically.'))
        self.table=QTableWidget(0,5);self.table.setHorizontalHeaderLabels(['Pattern','Relative folder','Priority','Minimum age (days)','Enabled']);self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);layout.addWidget(self.table)
        row=QHBoxLayout();layout.addLayout(row)
        for title,fn in [('Add rule…',lambda:self.edit(False)),('Edit rule…',lambda:self.edit(True)),('Enable / disable',self.toggle),('Delete rule',self.delete)]:
            button=QPushButton(title);button.clicked.connect(fn);row.addWidget(button)
        self.reload()
    def reload(self):
        self.rows=self.index.rules();self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            for j,key in enumerate(('pattern','folder','priority','age_days','enabled')):self.table.setItem(i,j,QTableWidgetItem(str(r[key])))
        self.table.resizeColumnsToContents()
    def current(self):
        i=self.table.currentRow();return self.rows[i] if 0<=i<len(self.rows) else None
    def edit(self,existing):
        r=self.current() if existing else dict(pattern='*.pdf',folder='Documents/PDFs',priority=10,age_days=0,enabled=1,id=None)
        if not r:return
        pattern,ok=QInputDialog.getText(self,'Rule pattern','Filename or relative-path glob',text=r['pattern'])
        if not ok:return
        folder,ok=QInputDialog.getText(self,'Destination folder','Relative to selected output folder',text=r['folder'])
        if not ok:return
        priority,ok=QInputDialog.getInt(self,'Priority','Higher number wins',r['priority'],-9999,9999)
        if not ok:return
        age,ok=QInputDialog.getInt(self,'Minimum age','Days since modification (0 = any age)',r['age_days'],0,36500)
        if not ok:return
        try:self.index.rule(pattern,folder,priority,age,r['id'],r['enabled']);self.reload();self.panel.invalidate_if_open()
        except ValueError as exc:QMessageBox.warning(self,'Invalid rule',str(exc))
    def toggle(self):
        r=self.current()
        if r:self.index.rule(r['pattern'],r['folder'],r['priority'],r['age_days'],r['id'],not r['enabled']);self.reload();self.panel.invalidate_if_open()
    def delete(self):
        r=self.current()
        if r and QMessageBox.question(self,'Delete rule','Delete this rule? Files are unchanged.')==QMessageBox.StandardButton.Yes:self.index.delete_rule(r['id']);self.reload();self.panel.invalidate_if_open()
