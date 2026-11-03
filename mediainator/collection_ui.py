"""Shared Qt collection workflows with domain-specific fields and persistent state."""
from concurrent.futures import ThreadPoolExecutor
from html import escape
import json
from pathlib import Path
from threading import Event

from PyQt6.QtCore import Qt, QTimer, QUrl, QSize
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QIcon, QImageReader, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from .collection_specs import IMAGES, validate_fields
from .collection_store import CollectionError, Item
from .import_options import ImportOptions
from .database_info import COLLECTION_MENU_MODULES
from .import_store import atomic_json
from .rating_ui import RatingSelector
from .ratings import stars


class CollectionEditor(QDialog):
    def __init__(self, owner, item=None):
        super().__init__(owner)
        self.owner, self.item = owner, item
        self.setWindowTitle(('Metadata editor — ' if item else 'Add ') + owner.spec.singular + ' — ' + owner.spec.name)
        self.resize(620, 680)
        layout = QVBoxLayout(self)
        scroller = QScrollArea(); scroller.setWidgetResizable(True)
        content = QWidget(); form = QFormLayout(content); scroller.setWidget(content); layout.addWidget(scroller)
        self.widgets = {}
        self.title = QLineEdit(); self.widgets['title'] = self.title; form.addRow('Title / name *', self.title)
        self.status_choice = QComboBox(); self.status_choice.addItems(owner.spec.statuses)
        self.widgets['status'] = self.status_choice; form.addRow('Status', self.status_choice)
        for field in owner.spec.fields:
            if field.kind == 'choice':
                widget = QComboBox(); widget.addItems([''] + list(field.choices))
            elif field.kind == 'multiline':
                widget = QPlainTextEdit(); widget.setMinimumHeight(120)
            else:
                widget = QLineEdit()
                if field.kind == 'date': widget.setPlaceholderText('YYYY-MM-DD')
                if field.kind == 'url': widget.setPlaceholderText('https://…')
            widget.setAccessibleName(field.label)
            self.widgets[field.key] = widget; form.addRow(field.label, widget)
        if owner.spec.id not in ('organizeinator', 'documentinator'):
            from .thumbnails import ThumbnailChoice
            self.thumbnail = ThumbnailChoice(owner.store.root, self)
            form.addRow('Thumbnail', self.thumbnail)
        self.tags = QLineEdit(); self.tags.setPlaceholderText('Comma-separated tags')
        self.widgets['tags'] = self.tags; form.addRow('Tags', self.tags)
        self.notes = QPlainTextEdit(); self.widgets['notes'] = self.notes; form.addRow('Notes', self.notes)
        self.rating = RatingSelector(); form.addRow(self.rating)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Close)
        buttons.accepted.connect(self.save_changes); buttons.rejected.connect(self.close); layout.addWidget(buttons)
        if owner.spec.id == 'coininator':
            download = QPushButton('Download metadata…'); download.clicked.connect(self.download_metadata)
            layout.insertWidget(0, download)
        if owner.spec.id == 'stampinator':
            from .catalog_download_ui import download
            button = QPushButton('Download metadata…'); button.clicked.connect(lambda: download(self, 'stamp'))
            layout.insertWidget(0, button)
        if owner.spec.id in ('currencyinator','gameinator','pictureinator','recipeinator','videoinator'):
            from .online_lookup import lookup_editor
            button=QPushButton('Download metadata…');button.clicked.connect(lambda:lookup_editor(self,owner.spec.id))
            layout.insertWidget(0,button)
        self.load(item.fields if item else {})

    def download_metadata(self,automatic=False):
        from .coin_metadata_dialog import CoinDownloadDialog
        from .online_metadata import gate
        if not gate(self,'coininator','coin'):return
        dialog = CoinDownloadDialog(self)
        from .online_lookup import configure
        configure(dialog,'coininator','coin',automatic)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected is not None:
            baseline = dict(self.baseline)
            self.load(dialog.selected); self.baseline = baseline
            self.status.setText('Downloaded metadata reviewed. Select Save to commit changes.')

    def load(self, fields):
        if hasattr(self, 'thumbnail'): self.thumbnail.set_value(fields.get('thumbnail_path', ''))
        for key, widget in self.widgets.items():
            value = str(fields.get(key, self.owner.spec.statuses[0] if key == 'status' else ''))
            if isinstance(widget, QComboBox): widget.setCurrentText(value)
            elif isinstance(widget, QPlainTextEdit): widget.setPlainText(value)
            else: widget.setText(value)
        self.rating.setCurrentIndex(fields.get('rating') or 0)
        self.baseline = self.values()

    def values(self):
        values = {}
        for key, widget in self.widgets.items():
            values[key] = (widget.currentText() if isinstance(widget, QComboBox) else
                           widget.toPlainText() if isinstance(widget, QPlainTextEdit) else widget.text())
        if hasattr(self, 'thumbnail'): values['thumbnail_path'] = self.thumbnail.value()
        values['rating'] = self.rating.currentIndex() or None
        return values

    def dirty(self):
        return self.values() != self.baseline

    def save_changes(self):
        try:
            key = self.owner.store.save(self.values(), self.item.id if self.item else None,
                                        self.item.revision if self.item else None)
            self.item = self.owner.store.get(key)
        except (CollectionError, OSError) as exc:
            self.status.setText('Not saved: ' + str(exc)); return False
        self.load(self.item.fields)
        self.owner.state['selected_' + self.owner.spec.id] = key
        self.owner.record('Item saved', key)
        self.owner.reload()
        self.status.setText('Saved.')
        return True

    def save_for_close(self):
        return self.save_changes()

    def discard(self):
        self.load(self.item.fields if self.item else {})
        return True

    def review(self):
        if not self.dirty(): return True
        choice = QMessageBox.question(self, 'Unsaved changes', 'Save changes before closing?',
                    QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel)
        if choice == QMessageBox.StandardButton.Save: return self.save_changes()
        if choice == QMessageBox.StandardButton.Discard: return self.discard()
        return False

    def closeEvent(self, event):
        event.accept() if self.review() else event.ignore()

    def reject(self):
        if self.review(): super().reject()


class CollectionImportDialog(QDialog):
    def __init__(self, owner, target=None):
        super().__init__(owner)
        self.owner, self.target = owner, target
        self.paths, self.proposals, self.pending = [], [], []
        self.future = None
        self.cancelled = Event()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.applying = False
        self.closed = False
        self.setWindowTitle('Attach files' if target else 'File importer')
        self.resize(950, 620); self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        self.file_options = ImportOptions(owner); layout.addWidget(self.file_options)
        layout.addWidget(QLabel('Review the files and titles, then confirm. Identical contents are skipped, including items in Trash.'))
        if target:
            layout.addWidget(QLabel('Attach to: ' + target.title))
        bar = QHBoxLayout(); layout.addLayout(bar)
        for label, method in [('Add files…', self.choose_files), ('Add folder…', self.choose_folder), ('Build preview', self.build_preview)]:
            button = QPushButton(label); button.clicked.connect(method); bar.addWidget(button)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(['Import', 'Title', 'Source', 'Result'])
        self.table.setColumnWidth(1, 220); self.table.setColumnWidth(2, 350); layout.addWidget(self.table)
        self.status = QLabel('Choose files or drop them here.'); self.status.setWordWrap(True); layout.addWidget(self.status)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.confirm = QPushButton('Confirm and import'); self.confirm.setEnabled(False); self.confirm.clicked.connect(self.apply)
        bar.addWidget(self.confirm)
        stop = QPushButton('Stop after current file'); stop.clicked.connect(self.stop); bar.addWidget(stop)
        close = QPushButton('Close'); close.clicked.connect(self.close); bar.addWidget(close)
        self.timer = QTimer(self); self.timer.setInterval(50); self.timer.timeout.connect(self.poll)

    def busy(self):
        return self.future is not None or self.applying

    def add_paths(self, paths):
        if self.busy(): return
        self.paths = list(dict.fromkeys(self.paths + list(paths)))
        self.proposals = []; self.table.setRowCount(0); self.confirm.setEnabled(False)
        self.status.setText(f'{len(self.paths)} file(s) or folder(s) chosen. Build the preview.')

    def choose_files(self):
        if self.busy(): return
        extensions = ' '.join('*' + e for e in self.owner.spec.extensions)
        paths, _ = QFileDialog.getOpenFileNames(self, 'Choose files', '', f'Supported files ({extensions})')
        self.add_paths(paths)

    def choose_folder(self):
        if self.busy(): return
        folder = QFileDialog.getExistingDirectory(self, 'Choose folder')
        if folder: self.add_paths([folder])

    def dragEnterEvent(self, event):
        if not self.busy() and event.mimeData().hasUrls(): event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_paths([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]); event.acceptProposedAction()

    def build_preview(self):
        if self.busy() or not self.paths: return
        from .collection_import import plan
        try:
            known = self.owner.store.known_files()
        except CollectionError as exc:
            self.status.setText(str(exc)); return
        self.cancelled.clear(); self.confirm.setEnabled(False)
        self.status.setText('Inspecting files… Nothing has been imported.')
        self.future = self.executor.submit(plan, self.paths[:], self.owner.spec, known, self.owner.store.root, self.cancelled.is_set)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done(): return
        future, self.future = self.future, None
        try:
            result = future.result()
            if self.applying:
                key, warning = result
                self.metadata_ids.append(key)
                self.table.item(self.current_row, 3).setText(warning or 'Imported')
                self.table.item(self.current_row, 0).setCheckState(Qt.CheckState.Unchecked)
                self.table.item(self.current_row, 0).setFlags(Qt.ItemFlag.NoItemFlags)
                self.done += 1
            else:
                self.proposals, skipped = result
                self.table.setRowCount(len(self.proposals) + len(skipped))
                for row, proposal in enumerate(self.proposals):
                    check = QTableWidgetItem(); check.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                    check.setCheckState(Qt.CheckState.Checked); self.table.setItem(row, 0, check)
                    self.table.setItem(row, 1, QTableWidgetItem(proposal['fields']['title']))
                    for col, text in [(2, proposal['source']), (3, 'Ready')]:
                        item = QTableWidgetItem(text); item.setFlags(Qt.ItemFlag.ItemIsEnabled); self.table.setItem(row, col, item)
                for row, (path, reason) in enumerate(skipped, len(self.proposals)):
                    for col, text in enumerate(('', '', path, reason)):
                        item = QTableWidgetItem(text); item.setFlags(Qt.ItemFlag.ItemIsEnabled); self.table.setItem(row, col, item)
                self.confirm.setEnabled(bool(self.proposals))
                self.status.setText(f'{len(self.proposals)} ready; {len(skipped)} skipped.' + (' Scan stopped; preview contains only inspected files.' if self.cancelled.is_set() else ' Review and confirm.'))
        except Exception as exc:
            if self.applying:
                self.table.item(self.current_row, 3).setText('Not imported: ' + str(exc)); self.failed += 1
            else:
                self.status.setText('Preview failed: ' + str(exc))
        if self.applying:
            self.submit_next()
        else:
            self.timer.stop()

    def apply(self):
        if self.busy(): return
        self.pending = [(row, dict(p, fields=dict(p['fields'], title=self.table.item(row, 1).text())))
                        for row, p in enumerate(self.proposals)
                        if self.table.item(row, 0).checkState() == Qt.CheckState.Checked]
        if not self.pending: return
        self.mode = self.file_options.mode()
        self.metadata_ids=[]
        self.done = self.failed = 0; self.cancelled.clear(); self.applying = True
        self.confirm.setEnabled(False); self.file_options.setEnabled(False); self.table.setEnabled(False)
        self.submit_next(); self.timer.start()

    def submit_next(self):
        if not self.pending or self.cancelled.is_set():
            self.applying = False; self.timer.stop(); self.file_options.setEnabled(True); self.table.setEnabled(True)
            self.status.setText(f'{self.done} imported; {self.failed} failed; {len(self.pending)} not attempted. Review the row results.')
            self.confirm.setEnabled(bool(self.failed or self.pending))
            self.owner.record('File import', str(self.owner.store.path), 'partial' if self.failed or self.pending else 'success',
                              dict(completed=self.done, failed=self.failed, pending=len(self.pending)))
            self.owner.reload()
            from .online_metadata import imported
            imported(self.owner,self.owner.spec.id,self.metadata_ids)
            return
        self.current_row, p = self.pending.pop(0)
        self.status.setText('Importing ' + Path(p['source']).name + '…')
        self.future = self.executor.submit(self.owner.store.import_file, p['source'], self.mode, p['fields'],
                                           self.target.id if self.target else None, p['sha256'])

    def stop(self):
        self.cancelled.set()
        self.status.setText('Stopping after the current file…')

    def shutdown(self):
        if hasattr(self, 'thumbnails'): self.thumbnails.shutdown()
        self.cancelled.set(); self.executor.shutdown(wait=True); self.timer.stop(); self.closed = True

    def closeEvent(self, event):
        if self.busy():
            self.stop(); event.ignore()
        else:
            self.shutdown(); event.accept()

    def reject(self):
        self.close()


class CollectionPanel(QWidget):
    def __init__(self, spec, state, save, store=None, activity=None):
        super().__init__()
        self.spec, self.state, self.save, self.store, self.activity = spec, state, save, store, activity
        self.editor = self.import_dialog = None
        self.items = self.visible = ()
        self.load_error = ''; self.rendering = False
        layout = QVBoxLayout(self)
        from .check_selection import COLLECTIONS,install,item_changed
        if spec.id in COLLECTIONS:install(self,layout)
        self.note = QLabel(spec.description); self.note.setWordWrap(True); layout.addWidget(self.note)
        saved = state.get(spec.id + '_search', {})
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.search = QLineEdit(saved.get('text', '')); self.search.setPlaceholderText('Search titles, fields, notes and tags…')
        self.search.setAccessibleName('Search ' + spec.name); bar.addWidget(self.search, 1)
        self.filter = QComboBox(); self.filter.addItems(['All statuses'] + list(spec.statuses)); self.filter.setCurrentText(saved.get('status', 'All statuses')); bar.addWidget(self.filter)
        self.view = QComboBox(); self.view.addItems(['Grid', 'List']); self.view.setCurrentText(state.get(spec.id + '_view', 'Grid')); bar.addWidget(self.view)
        self.sort = QComboBox(); self.sort.addItems(['Title A–Z', 'Title Z–A', 'Rating']); self.sort.setCurrentText(saved.get('sort', 'Title A–Z')); bar.addWidget(self.sort)
        self.trash_view = QCheckBox('Trash'); bar.addWidget(self.trash_view)
        clear = QPushButton('Clear filters'); clear.clicked.connect(self.clear_filters); bar.addWidget(clear)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.actions = {}
        for key, label, method in [('add', 'Add ' + spec.singular, self.add_item), ('edit', 'Edit', self.edit_item),
                                   ('import', 'File importer…', self.open_import), ('attach', 'Attach files…', self.attach_files),
                                   ('remove', 'Move to Trash', self.remove_item), ('restore', 'Restore', self.restore_item),
                                   ('export', 'Catalog exporter…', self.export), ('refresh', 'Refresh', self.reload)]:
            if spec.id in COLLECTION_MENU_MODULES:
                action = QAction(label, self)
                action.triggered.connect(lambda checked=False, fn=method: fn())
                self.actions[key] = action
            else:
                button = QPushButton(label); button.clicked.connect(lambda checked=False, fn=method: fn()); bar.addWidget(button); self.actions[key] = button
        self.stack = QStackedWidget()
        self.grid = QListWidget(); self.grid.setViewMode(QListWidget.ViewMode.IconMode); self.grid.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.grid.setIconSize(QSize(128, 100)); self.grid.setGridSize(QSize(210, 170)); self.grid.setWordWrap(True)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(['Title', spec.fields[0].label, 'Status', 'Rating'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setColumnWidth(0, 300)
        self.stack.addWidget(self.grid); self.stack.addWidget(self.table)
        splitter = QSplitter(Qt.Orientation.Vertical); splitter.addWidget(self.stack)
        detail_panel = QWidget(); details = QVBoxLayout(detail_panel)
        self.detail = QTextBrowser(); self.detail.setOpenExternalLinks(False); self.detail.setOpenLinks(False); details.addWidget(self.detail)
        self.rating = RatingSelector(); self.rating.currentIndexChanged.connect(self.rate); details.addWidget(self.rating)
        row = QHBoxLayout(); details.addLayout(row)
        self.attachments = QComboBox(); row.addWidget(self.attachments, 1)
        self.open_file_button = QPushButton('Open attachment'); self.open_file_button.clicked.connect(self.open_file); row.addWidget(self.open_file_button)
        self.locate_button = QPushButton('Locate linked file…'); self.locate_button.clicked.connect(self.locate_file); row.addWidget(self.locate_button)
        self.url_button = QPushButton('Open source / website'); self.url_button.clicked.connect(self.open_url); row.addWidget(self.url_button)
        splitter.addWidget(detail_panel); layout.addWidget(splitter, 1)
        self.search.textChanged.connect(self.render); self.filter.currentTextChanged.connect(self.render)
        self.view.currentTextChanged.connect(self.render); self.sort.currentTextChanged.connect(self.render); self.trash_view.toggled.connect(self.reload)
        if hasattr(self,'checked_ids'):
            self.grid.itemChanged.connect(lambda item:item_changed(self,item))
            self.table.itemChanged.connect(lambda item:item_changed(self,item))
        self.grid.currentRowChanged.connect(self.selection_changed); self.table.itemSelectionChanged.connect(self.selection_changed)
        self.grid.itemDoubleClicked.connect(lambda *_: self.edit_item()); self.table.itemDoubleClicked.connect(lambda *_: self.edit_item())
        self.setAcceptDrops(store is not None)
        if store:
            try: store.initialize()
            except (CollectionError, OSError) as exc: self.load_error = str(exc)
        self.reload()
        self.refresh_timer = QTimer(self); self.refresh_timer.setInterval(30000); self.refresh_timer.timeout.connect(self.auto_refresh); self.refresh_timer.start()

    def writable(self):
        return self.store is not None and not self.load_error and not self.busy()

    def reload(self):
        try:
            if self.store:
                self.items = self.store.load(self.trash_view.isChecked()); self.load_error = ''
            else:
                self.items = () if self.trash_view.isChecked() else (Item('sample', validate_fields(self.spec, self.spec.sample), 1),)
        except (CollectionError, OSError) as exc:
            self.load_error = str(exc)
        self.render()

    def auto_refresh(self):
        if not self.busy() and not (self.editor and self.editor.dirty()): self.reload()

    def clear_filters(self, preserve_discovery=False):
        if not preserve_discovery and hasattr(self, 'discovery_ids'):
            self.discovery_ids = None
            self.discovery_note.hide()
        self.search.clear(); self.filter.setCurrentIndex(0); self.sort.setCurrentIndex(0)
        self.render()

    def refresh_thumbnails(self):
        from .thumbnails import sources
        for row, item in enumerate(self.visible):
            icon = self.thumbnails.icon(sources(self.spec.id, item.fields, item.files), item.title)
            self.grid.item(row).setIcon(icon)
            if self.table.item(row, 0): self.table.item(row, 0).setIcon(icon)

    def render(self, *_):
        if hasattr(self,'checked_ids'):
            from .check_selection import prune
            prune(self,self.items)
        self.rendering = True
        text = self.search.text().strip().casefold()
        status = self.filter.currentText()
        self.visible = tuple(i for i in self.items if (not text or text in ' '.join(str(v) for v in i.fields.values()).casefold())
                             and (status == 'All statuses' or i.fields['status'] == status)
                             and (getattr(self, 'discovery_ids', None) is None or i.id in self.discovery_ids))
        key = (lambda i: (-(i.fields.get('rating') or 0), i.title.casefold())) if self.sort.currentText() == 'Rating' else lambda i: i.title.casefold()
        self.visible = tuple(sorted(self.visible, key=key, reverse=self.sort.currentText() == 'Title Z–A'))
        selected = self.state.get('selected_' + self.spec.id)
        self.grid.clear(); self.table.setRowCount(len(self.visible)); chosen = -1
        for row, item in enumerate(self.visible):
            fields = item.fields
            subtitle = str(fields.get(self.spec.fields[0].key, ''))
            entry = QListWidgetItem('\n'.join(filter(None, (item.title, subtitle, fields['status'], stars(fields.get('rating'))))))
            entry.setData(Qt.ItemDataRole.UserRole, item.id)
            if self.spec.id not in ('organizeinator', 'documentinator'):
                from .thumbnails import ThumbnailLoader, sources
                if not hasattr(self, 'thumbnails'):
                    self.thumbnails = ThumbnailLoader(self,self.spec.id)
                    self.thumbnails.ready.connect(self.refresh_thumbnails)
                entry.setIcon(self.thumbnails.icon(sources(self.spec.id, fields, item.files), item.title))
            if hasattr(self,'checked_ids'):
                entry.setFlags(entry.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                entry.setCheckState(Qt.CheckState.Checked if item.id in self.checked_ids else Qt.CheckState.Unchecked)
            self.grid.addItem(entry)
            for col, value in enumerate((item.title, subtitle, fields['status'], stars(fields.get('rating')))):
                self.table.setItem(row, col, QTableWidgetItem(value))
            if self.spec.id not in ('organizeinator', 'documentinator'): self.table.item(row,0).setIcon(entry.icon())
            if hasattr(self,'checked_ids'):
                cell=self.table.item(row,0);cell.setData(Qt.ItemDataRole.UserRole,item.id)
                cell.setFlags(cell.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                cell.setCheckState(Qt.CheckState.Checked if item.id in self.checked_ids else Qt.CheckState.Unchecked)
            if item.id == selected: chosen = row
        self.stack.setCurrentIndex(0 if self.view.currentText() == 'Grid' else 1)
        if chosen >= 0: self.grid.setCurrentRow(chosen); self.table.selectRow(chosen)
        elif self.visible and selected is None: self.grid.setCurrentRow(0); self.table.selectRow(0)
        else: self.grid.setCurrentRow(-1); self.table.setCurrentCell(-1, -1); self.table.clearSelection()
        search = dict(text=self.search.text(), status=status, sort=self.sort.currentText())
        if self.state.get(self.spec.id + '_search') != search or self.state.get(self.spec.id + '_view') != self.view.currentText():
            self.state[self.spec.id + '_search'] = search; self.state[self.spec.id + '_view'] = self.view.currentText(); self.save()
        self.rendering = False; self.selection_changed()
        self.note.setText(('Catalog unavailable: ' + self.load_error) if self.load_error else
                         (f'{self.spec.name} · {len(self.visible)} of {len(self.items)} items' + (' · Sample preview; changes are disabled.' if self.store is None else '')))

    def current(self):
        row = self.grid.currentRow() if self.view.currentText() == 'Grid' else self.table.currentRow()
        return self.visible[row] if 0 <= row < len(self.visible) else None

    def selection_changed(self, *_):
        if self.rendering: return
        self.rendering = True
        item = self.current(); writable = self.writable()
        trash = self.trash_view.isChecked()
        for key, button in self.actions.items():
            button.setEnabled(writable and not trash if key in ('add', 'import') else writable and bool(item) and not trash if key in ('edit', 'attach', 'remove') else
                              writable and bool(item) and trash if key == 'restore' else not self.busy())
        self.rating.setEnabled(writable and bool(item) and not trash)
        self.rating.setCurrentIndex(item.fields.get('rating') or 0 if item else 0)
        self.attachments.clear()
        if item:
            pieces = ['<h3>' + escape(item.title) + '</h3>']
            for field in self.spec.fields:
                value = item.fields.get(field.key)
                if value is not None and value != '': pieces.append('<p><b>' + escape(field.label) + ':</b> ' + escape(str(value)).replace('\n', '<br>') + '</p>')
            for key in ('status', 'tags', 'notes'):
                if item.fields.get(key): pieces.append('<p><b>' + key.title() + ':</b> ' + escape(str(item.fields[key])).replace('\n', '<br>') + '</p>')
            self.detail.setHtml(''.join(pieces))
            for file in item.files:
                label = Path(file['path']).name + ('' if Path(file['path']).is_file() else ' — Missing')
                self.attachments.addItem(label, file)
            if self.state.get('selected_' + self.spec.id) != item.id and self.store:
                self.state['selected_' + self.spec.id] = item.id; self.save()
        else: self.detail.setPlainText('Select an item, add a new record, or import files to begin.')
        self.open_file_button.setEnabled(bool(item and item.files))
        self.locate_button.setEnabled(writable and bool(item and item.files) and not trash)
        self.url_button.setEnabled(bool(item and any(item.fields.get(f.key) for f in self.spec.fields if f.kind == 'url')))
        self.rendering = False

    def rate(self, rating):
        if self.rendering or not self.writable(): return
        item = self.current()
        if item:
            try: self.store.save(dict(item.fields, rating=rating or None), item.id, item.revision)
            except CollectionError as exc: self.note.setText(str(exc)); return
            self.reload()

    def review_editor(self):
        if self.editor and not self.editor.review(): return False
        if self.editor: self.editor.close(); self.editor.deleteLater(); self.editor = None
        return True

    def add_item(self):
        if not self.writable() or not self.review_editor(): return
        self.editor = CollectionEditor(self); self.editor.show()

    def edit_item(self):
        item = self.current()
        if not item or item.trashed or not self.writable() or not self.review_editor(): return
        self.editor = CollectionEditor(self, item); self.editor.show()

    def open_import(self, paths=(), target=None):
        if not self.writable(): return
        if self.import_dialog and self.import_dialog.busy():
            self.import_dialog.raise_(); return self.import_dialog
        if self.import_dialog:
            self.import_dialog.close(); self.import_dialog.deleteLater()
        self.import_dialog = CollectionImportDialog(self, target)
        self.import_dialog.add_paths(paths); self.import_dialog.show()
        return self.import_dialog

    def attach_files(self):
        item = self.current()
        if item and self.review_editor(): self.open_import(target=item)

    def busy(self):
        discovery = getattr(self, 'discovery_dialog', None)
        return bool(self.import_dialog and self.import_dialog.busy()) or bool(discovery and discovery.worker)

    def unattended_close_blocked(self):
        return self.busy() or bool(self.editor and self.editor.dirty())

    def review_close(self):
        if self.busy():
            if self.import_dialog and self.import_dialog.busy(): self.import_dialog.show()
            self.note.setText('Wait for the current collection operation to finish before closing.'); return False
        return self.review_editor()

    def shutdown(self):
        discovery = getattr(self, 'discovery_dialog', None)
        if discovery:
            if discovery.worker: discovery.worker.wait()
            discovery.hide(); discovery.deleteLater()
        self.refresh_timer.stop()
        if self.import_dialog: self.import_dialog.shutdown(); self.import_dialog.hide()
        if self.editor: self.editor.hide()

    def remove_item(self):
        self.set_trash(False)

    def restore_item(self):
        self.set_trash(True)

    def set_trash(self, restore):
        item = self.current()
        if not item or not self.writable() or not self.review_editor(): return
        if not restore and QMessageBox.question(self, 'Move to Trash?', 'Move this record to Trash? Attached files are kept.',
                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes: return
        try: self.store.trash(item.id, item.revision, restore)
        except CollectionError as exc: self.note.setText(str(exc)); return
        self.record('Item restored' if restore else 'Item trashed', item.id); self.reload()

    def open_file(self):
        file = self.attachments.currentData()
        if not file: return
        path = Path(file['path'])
        if not path.is_file(): self.note.setText('File is missing. Reconnect its storage or use Locate linked file.'); return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))): self.note.setText('No application could open this file.')

    def locate_file(self):
        file = self.attachments.currentData()
        if not file or file['mode'] != 'link': self.note.setText('Only linked attachments can be relocated.'); return
        chosen, _ = QFileDialog.getOpenFileName(self, 'Locate the original file')
        if chosen:
            try: self.store.relocate(file['id'], chosen)
            except (CollectionError, OSError) as exc: self.note.setText(str(exc)); return
            self.reload()

    def open_url(self):
        item = self.current()
        if item:
            url = next((item.fields[f.key] for f in self.spec.fields if f.kind == 'url' and item.fields.get(f.key)), None)
            if url and not QDesktopServices.openUrl(QUrl(url)): self.note.setText('The browser could not open this URL.')

    def export(self):
        if hasattr(self,'open_export'):self.open_export()
        else:QMessageBox.information(self,'Catalog exporter','Open this module through the Hub to configure an export.')

    def record(self, operation, key, outcome='success', details=None):
        if self.activity:
            self.activity.invoke('record', operation, key, module=self.spec.id, outcome=outcome, pending=False, details=details or {})

    def dragEnterEvent(self, event):
        if self.writable() and event.mimeData().hasUrls(): event.acceptProposedAction()

    def dropEvent(self, event):
        self.open_import([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]); event.acceptProposedAction()
