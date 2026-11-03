"""Coin catalog lookup, preview and explicit draft-only merge."""
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QListWidget, QPlainTextEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QDialogButtonBox, QAbstractItemView)
from . import coin_metadata as metadata
from .collection_specs import SPECS, validate_fields

_workers = set()
LABELS = {'title': 'Title', **{f.key: f.label for f in SPECS['coininator'].fields}}


class Worker(QThread):
    result = pyqtSignal(object)
    failure = pyqtSignal(str)

    def __init__(self, operation, client):
        super().__init__(QApplication.instance())
        self.operation, self.client = operation, client
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def shutdown(self):
        self.requestInterruption(); self.wait()

    def get(self, path):
        if self.isInterruptionRequested(): raise InterruptedError('Cancelled')
        return self.client.get(path)

    def run(self):
        try:
            value = self.operation(self.get)
            if not self.isInterruptionRequested(): self.result.emit(value)
        except Exception as exc:
            if not self.isInterruptionRequested(): self.failure.emit(str(exc))
        finally:
            self.client.key = ''


def review(parent, existing, incoming):
    dialog = QDialog(parent); dialog.setWindowTitle('Review coin metadata'); dialog.resize(900, 500)
    layout = QVBoxLayout(dialog)
    note = QLabel('Keep retains this draft. Overwrite changes only downloaded fields. Merge fills blanks and requires a choice for differences. Personal collection fields are preserved. Save in the editor to commit.')
    note.setWordWrap(True); layout.addWidget(note)
    policy = QComboBox(); policy.setObjectName('metadata_policy')
    for name, mode in [('Keep existing', 'keep'), ('Overwrite with downloaded', 'overwrite'), ('Merge — review differences', 'merge')]: policy.addItem(name, mode)
    policy.setCurrentIndex(2); layout.addWidget(policy)
    table = QTableWidget(0, 4); table.setHorizontalHeaderLabels(['Field', 'Current draft', 'Downloaded', 'Result / choice'])
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); layout.addWidget(table)
    status = QLabel(); status.setWordWrap(True); layout.addWidget(status)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    layout.addWidget(buttons); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
    controls = {}; result = {}

    def update():
        values, conflicts = metadata.combine(existing, incoming, policy.currentData(), {k: c.currentData() for k, c in controls.items()})
        error = 'Choose a value for each difference. Check that year, mint and mintage describe the same issue.' if conflicts else ''
        if not error and policy.currentData() != 'keep':
            try: validate_fields(SPECS['coininator'], values)
            except ValueError as exc: error = str(exc)
        for row, key in enumerate(incoming):
            if key not in controls: table.setItem(row, 3, QTableWidgetItem(str(values.get(key, ''))))
        status.setText(error or 'Accept to update the draft; no database changes yet.')
        buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not error)
        result.clear(); result.update(values)

    def rebuild():
        controls.clear(); table.setRowCount(0); table.setRowCount(len(incoming))
        _, conflicts = metadata.combine(existing, incoming, policy.currentData())
        for row, (key, value) in enumerate(incoming.items()):
            for column, content in enumerate((LABELS.get(key, key), existing.get(key, ''), value)):
                table.setItem(row, column, QTableWidgetItem(str(content)))
            if key in conflicts:
                choice = QComboBox(); choice.setObjectName('metadata_choice_' + key)
                for label, mode in [('Choose…', None), ('Keep existing', 'existing'), ('Use downloaded', 'incoming')]: choice.addItem(label, mode)
                controls[key] = choice; table.setCellWidget(row, 3, choice); choice.currentIndexChanged.connect(update)
        table.resizeColumnsToContents(); update()
    policy.currentIndexChanged.connect(rebuild); rebuild()
    return dict(result) if dialog.exec() == QDialog.DialogCode.Accepted else None


class CoinDownloadDialog(QDialog):
    def __init__(self, editor):
        super().__init__(editor)
        self.setWindowTitle('Download coin metadata — Numista'); self.resize(800, 650)
        self.worker = None; self.cancelled = False; self.records = []; self.fields = {}; self.issue_records = []; self.selected = None
        layout = QVBoxLayout(self)
        note = QLabel('Search Numista using your API key. Provider access and charges depend on your Numista plan. The key is held only while this dialog is open. Nothing is saved automatically.')
        note.setWordWrap(True); layout.addWidget(note)
        self.key = QLineEdit(); self.key.setEchoMode(QLineEdit.EchoMode.Password); self.key.setPlaceholderText('Numista API key'); layout.addWidget(self.key)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.query = QLineEdit(editor.values().get('title', '')); self.query.setPlaceholderText('Country / denomination / name, or N#12345'); bar.addWidget(self.query)
        self.search_button = QPushButton('Search'); bar.addWidget(self.search_button); self.search_button.clicked.connect(self.search)
        self.query.returnPressed.connect(self.search)
        self.results = QListWidget(); layout.addWidget(self.results); self.results.currentRowChanged.connect(self.selection_changed)
        self.load_button = QPushButton('Download selected type'); self.load_button.clicked.connect(self.load_type); layout.addWidget(self.load_button)
        self.issue = QComboBox(); self.issue.addItem('Type only — keep my year, mint and mintage'); layout.addWidget(self.issue)
        self.issue.currentIndexChanged.connect(self.show_preview)
        self.preview = QPlainTextEdit(); self.preview.setReadOnly(True); layout.addWidget(self.preview)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.use_button = QPushButton('Review Keep / Overwrite / Merge…'); self.use_button.clicked.connect(self.use); bar.addWidget(self.use_button)
        cancel = QPushButton('Cancel'); cancel.clicked.connect(self.reject); bar.addWidget(cancel)
        self.set_busy(False)

    def set_busy(self, busy):
        for widget in (self.key, self.query, self.search_button, self.results, self.issue): widget.setEnabled(not busy)
        self.load_button.setEnabled(not busy and self.results.currentRow() >= 0)
        self.use_button.setEnabled(not busy and bool(self.fields))

    def start(self, operation, receiver):
        if self.worker: return
        from .online_metadata import gate
        if not gate(self,'coininator','coin'):return
        if not self.key.text().strip(): self.status.setText('Enter your Numista API key to download catalog metadata.'); return
        self.receiver = receiver; self.set_busy(True); self.status.setText('Downloading…')
        worker = Worker(operation, metadata.Numista(self.key.text())); self.worker = worker; _workers.add(worker)
        worker.result.connect(self.received); worker.failure.connect(self.failed); worker.finished.connect(self.completed)
        def release(): _workers.discard(worker); worker.deleteLater()
        worker.finished.connect(release); worker.start()

    def received(self, value):
        if not self.cancelled: self.receiver(value)

    def failed(self, error):
        if not self.cancelled: self.status.setText('Download failed: ' + error)

    def completed(self):
        self.worker = None
        if not self.cancelled: self.set_busy(False)

    def selection_changed(self, *_):
        self.fields = {}; self.issue_records = []; self.preview.clear()
        self.issue.clear(); self.issue.addItem('Type only — keep my year, mint and mintage')
        self.set_busy(bool(self.worker))

    def search(self):
        if self.worker: return
        self.records = []; self.results.clear(); self.selection_changed()
        query = self.query.text()
        self.start(lambda get: metadata.search(query, get), self.show_results)

    def show_results(self, records):
        self.records = records
        for value in records:
            self.results.addItem(metadata.text(value.get('title')) + ' — ' + metadata.text(value.get('issuer')) + ' — N#' + str(value['id']))
        self.status.setText(f'{len(records)} results (up to 30). Refine your query if needed.' if records else 'No coin matches found. Try another query.')

    def load_type(self):
        row = self.results.currentRow()
        if self.worker or row < 0: return
        identity = self.records[row]['id']
        def operation(get):
            fields = metadata.details(identity, get)
            try: values = metadata.issues(identity, get); warning = ''
            except Exception as exc: values = []; warning = 'Issue details unavailable: ' + str(exc)
            return fields, values, warning
        self.start(operation, self.show_details)

    def show_details(self, result):
        self.fields, self.issue_records, warning = result
        self.issue.blockSignals(True); self.issue.clear(); self.issue.addItem('Type only — keep my year, mint and mintage')
        for issue in self.issue_records:
            values = metadata.issue_fields(issue)
            self.issue.addItem(' — '.join(values.values()))
        self.issue.blockSignals(False); self.show_preview()
        self.status.setText(warning or 'Check the type and optionally choose a specific issue. Image URLs are retained; catalog images are not downloaded.')

    def incoming(self):
        fields = dict(self.fields)
        row = self.issue.currentIndex() - 1
        if 0 <= row < len(self.issue_records): fields.update(metadata.issue_fields(self.issue_records[row]))
        return fields

    def show_preview(self, *_):
        self.preview.setPlainText('\n\n'.join(LABELS.get(k, k) + ': ' + str(v) for k, v in self.incoming().items()))

    def use(self):
        if self.worker or not self.fields: return
        try: selected = review(self, self.parent().values(), self.incoming())
        except (ValueError, TypeError) as exc: self.status.setText(str(exc)); return
        if selected is not None: self.selected = selected; self.key.clear(); self.accept()

    def reject(self):
        self.cancelled = True; self.key.clear()
        if self.worker: self.worker.requestInterruption()
        super().reject()

    def closeEvent(self, event):
        self.reject(); event.accept()
