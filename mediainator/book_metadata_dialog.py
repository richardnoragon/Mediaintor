"""Non-blocking provider lookup and edition selection for the metadata editor."""
import time
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QListWidget, QTextEdit, QCheckBox, QApplication)
from . import book_metadata_download as providers

# Retain cancelled network workers until their bounded request finishes. A dialog
# can close immediately without destroying a running QThread or touching Calibre.
_workers = set()


class DownloadWorker(QThread):
    result = pyqtSignal(object)
    failure = pyqtSignal(str)

    def __init__(self, operation):
        super().__init__(QApplication.instance())
        self.operation = operation
        self.last_request = 0.0
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def shutdown(self):
        self.requestInterruption()
        self.wait()  # Only module shutdown; never destroy a running network thread.

    def get(self, url, image=False):
        if self.isInterruptionRequested(): raise InterruptedError('Download cancelled')
        # Space dependent provider requests without blocking the UI.
        delay = max(0.0, 1.0 - (time.monotonic() - self.last_request))
        if delay: time.sleep(delay)
        if self.isInterruptionRequested(): raise InterruptedError('Download cancelled')
        self.last_request = time.monotonic()
        return providers.fetch(url, image=image)

    def run(self):
        try:
            value = self.operation(self.get)
            if not self.isInterruptionRequested(): self.result.emit(value)
        except Exception as exc:
            if not self.isInterruptionRequested(): self.failure.emit(str(exc))


class DownloadDialog(QDialog):
    def __init__(self, existing, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Download book metadata'); self.resize(780, 660)
        self.records = []; self.record = None; self.selected = None
        self.worker = None; self.cancelled = False
        layout = QVBoxLayout(self)
        note = QLabel('Search an ISBN or title/author, then load an edition. Searches are sent to the selected provider. Nothing is saved automatically.')
        note.setWordWrap(True); layout.addWidget(note)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.provider = QComboBox(); self.provider.addItems(['Open Library', 'Google Books']); bar.addWidget(self.provider)
        self.query = QLineEdit(existing.get('title', '')); self.query.setPlaceholderText('ISBN, title or author'); bar.addWidget(self.query)
        self.search_button = QPushButton('Search'); self.search_button.clicked.connect(self.search); bar.addWidget(self.search_button)
        self.query.returnPressed.connect(self.search)
        self.api_key = QLineEdit(); self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText('Optional Google Books API key (used for this dialog only)'); layout.addWidget(self.api_key)
        self.api_key.hide()
        self.provider.currentTextChanged.connect(lambda name: self.api_key.setVisible(name == 'Google Books'))
        self.results = QListWidget(); layout.addWidget(self.results)
        self.results.currentRowChanged.connect(self.selection_changed)
        self.load_button = QPushButton('Load selected edition'); self.load_button.clicked.connect(self.load_edition); layout.addWidget(self.load_button)
        self.preview = QTextEdit(); self.preview.setReadOnly(True); layout.addWidget(self.preview)
        self.facts = QCheckBox('Include publisher, date, language, pages, IDs and source/date in the description')
        self.facts.setChecked(True); layout.addWidget(self.facts)
        note = QLabel('Subtitle is included in the title; genres/subjects become tags. Edition facts use the description because this editor has no custom Calibre columns. Missing fields are retained. Check the edition before saving. A downloaded series starts at number 1; correct this in the editor if needed.')
        note.setWordWrap(True); layout.addWidget(note)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        bar = QHBoxLayout(); layout.addLayout(bar)
        self.use_button = QPushButton('Review Keep / Overwrite / Merge…'); self.use_button.clicked.connect(self.use); bar.addWidget(self.use_button)
        cancel = QPushButton('Cancel'); cancel.clicked.connect(self.reject); bar.addWidget(cancel)
        self.set_busy(False)

    def set_busy(self, busy):
        for widget in (self.provider, self.query, self.api_key, self.search_button, self.results): widget.setEnabled(not busy)
        self.load_button.setEnabled(not busy and self.results.currentRow() >= 0)
        self.use_button.setEnabled(not busy and self.record is not None)

    def start(self, operation, receiver):
        if self.worker is not None: return
        self.set_busy(True); self.status.setText('Downloading…')
        worker = DownloadWorker(operation); self.worker = worker; _workers.add(worker)
        self.receiver = receiver
        worker.result.connect(self.received); worker.failure.connect(self.failed)
        worker.finished.connect(self.worker_finished)
        def release():
            _workers.discard(worker); worker.deleteLater()
        worker.finished.connect(release)
        worker.start()

    def received(self, value):
        if not self.cancelled: self.receiver(value)

    def failed(self, error):
        if not self.cancelled:
            self.status.setText('Download failed: ' + error + '\nRetry or choose another provider. Google Books may require quota/API access.')

    def worker_finished(self):
        self.worker = None
        if not self.cancelled: self.set_busy(False)

    def search(self):
        if self.worker is not None: return
        provider, query, key = self.provider.currentText(), self.query.text(), self.api_key.text()
        from .online_metadata import gate
        if not gate(self,'bookinator','google' if provider=='Google Books' else 'openlibrary'):return
        self.record = None; self.records = []; self.results.clear(); self.preview.clear()
        self.start(lambda get: providers.search(provider, query, get, key), self.show_results)

    def show_results(self, values):
        self.records = values
        for r in values:
            self.results.addItem(r['title'] + ' — ' + ', '.join(r.get('authors', [])) + ' — ' + r.get('date', '') + (' — ' + r['edition'] if r.get('edition') else ''))
        self.status.setText(f'{len(values)} results. Select and load an edition.' if values else 'No matches. Try an ISBN or a different title/provider.')

    def selection_changed(self, row):
        self.record = None; self.preview.clear(); self.set_busy(self.worker is not None)

    def load_edition(self):
        row = self.results.currentRow()
        if self.worker is not None or row < 0: return
        record = self.records[row]
        from .online_metadata import gate
        if not gate(self,'bookinator','google' if record['source']=='Google Books' else 'openlibrary'):return
        self.start(lambda get: providers.details(record, get), self.show_details)

    def show_details(self, record):
        self.record = record
        lines = []
        for key, value in record.items():
            if key in ('cover_data', 'warning') or value in (None, '', []): continue
            if isinstance(value, dict): value = ', '.join(str(k) + ': ' + str(v) for k, v in value.items())
            elif isinstance(value, list): value = ', '.join(str(v) for v in value)
            lines.append(key.replace('_', ' ').title() + ': ' + str(value))
        self.preview.setPlainText('\n\n'.join(lines))
        self.status.setText(record.get('warning') or 'Edition loaded. Review the metadata before applying it to your draft.')

    def use(self):
        if self.worker is not None or self.record is None: return
        from .metadata_choices import review
        existing = self.parent().draft()
        try:
            selected = review(self, existing, providers.incoming(self.record, self.facts.isChecked()))
        except (ValueError, TypeError, KeyError) as exc:
            self.status.setText('Cannot use this provider record: ' + str(exc)); return
        if selected is not None:
            self.selected = selected; self.accept()

    def reject(self):
        self.cancelled = True
        if self.worker: self.worker.requestInterruption()
        super().reject()

    def closeEvent(self, event):
        self.reject(); event.accept()
