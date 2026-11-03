"""Country and time filters for owned coins, banknotes and stamps."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIntValidator
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QCheckBox, QLineEdit, QTreeWidget, QTreeWidgetItem, QMessageBox)
from .collectible_discovery import MODULES, LABELS, country_key, date_range, matching, navigate
from .item_actions_ui import Operation


def install(panel):
    panel.discovery_ids = None
    panel.discovery_note = QLabel(); panel.discovery_note.hide()
    panel.layout().insertWidget(2, panel.discovery_note)
    button = QPushButton('Related coins, currency & stamps…', panel)
    button.setObjectName('collectible_discovery_button')
    panel.layout().insertWidget(2, button)
    panel.discovery_dialog = None

    def show():
        if panel.discovery_dialog is not None:
            panel.discovery_dialog.show(); panel.discovery_dialog.raise_(); return
        if panel.busy() or not panel.review_editor():
            return
        dialog = DiscoveryDialog(panel.window())
        panel.discovery_dialog = dialog
        dialog.finished.connect(lambda: setattr(panel, 'discovery_dialog', None))
        dialog.finished.connect(dialog.deleteLater)
        dialog.show()
    button.clicked.connect(show)
    panel.discovery_button = button


class DiscoveryDialog(QDialog):
    def __init__(self, hub):
        super().__init__(hub)
        self.hub = hub
        self.records = ()
        self.updating = False
        self.setWindowTitle('Related coins, currency & stamps'); self.resize(900, 600)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Owned items only. Select categories, country and/or time. No categories selected means all categories.'))
        row = QHBoxLayout(); layout.addLayout(row)
        self.categories = {}
        for module in MODULES:
            box = QCheckBox(LABELS[module]); self.categories[module] = box; row.addWidget(box)
            box.toggled.connect(self.update_results)
        self.country = QComboBox(); self.country.addItem('Any country', '')
        self.country.setAccessibleName('Country'); row.addWidget(self.country)
        self.country.currentIndexChanged.connect(self.update_results)
        row = QHBoxLayout(); layout.addLayout(row)
        self.mode = QComboBox(); self.mode.addItems(['Any time', 'Specific year', 'Time frame'])
        self.mode.setAccessibleName('Time filter'); row.addWidget(self.mode)
        self.year = QComboBox(); self.year.addItem('Select year', None); self.year.setAccessibleName('Specific year'); row.addWidget(self.year)
        self.start = QLineEdit(); self.end = QLineEdit()
        for widget, label in ((self.start, 'From year'), (self.end, 'To year')):
            widget.setPlaceholderText(label); widget.setAccessibleName(label)
            widget.setValidator(QIntValidator(1, 9999, widget)); row.addWidget(widget)
            widget.textChanged.connect(self.update_results)
        self.mode.currentIndexChanged.connect(self.update_results); self.year.currentIndexChanged.connect(self.update_results)
        reset = QPushButton('Clear filters'); reset.clicked.connect(self.reset); row.addWidget(reset)
        self.status = QLabel('Loading collections…'); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(['Select items to view', 'Category', 'Country', 'Year / time frame'])
        self.tree.setColumnWidth(0, 330); layout.addWidget(self.tree)
        self.tree.itemChanged.connect(self.update_view_button)
        row = QHBoxLayout(); layout.addLayout(row)
        select = QPushButton('Select all results'); select.clicked.connect(self.select_all); row.addWidget(select)
        clear = QPushButton('Clear selection'); clear.clicked.connect(self.clear_selection); row.addWidget(clear)
        self.view_button = QPushButton('View selected'); self.view_button.setEnabled(False)
        self.view_button.clicked.connect(self.view_selected); row.addWidget(self.view_button)
        self.refresh = QPushButton('Refresh collections'); self.refresh.clicked.connect(self.load); row.addWidget(self.refresh)
        close = QPushButton('Close'); close.clicked.connect(self.reject); row.addWidget(close)
        self.errors = []; self.worker = None
        self.load()

    def load(self):
        if self.worker is not None:
            return
        # Resolve configured paths on the UI thread, read catalogs on the worker.
        from .database_info import database_path
        paths = {m: database_path(self.hub, m) for m in MODULES}
        # database_path uses open panels; snapshot roots rather than pass Qt objects to the worker.
        from .collection_store import CollectionStore, CollectionError
        profile = self.hub.state['profile_id']
        def read():
            from .collectible_discovery import Record
            records, errors = [], []
            for module, path in paths.items():
                if path is None or not path.exists():
                    continue
                try:
                    records.extend(Record(module, i) for i in CollectionStore(path.parent, module, profile).load()
                                   if i.fields.get('status') == 'Owned')
                except (CollectionError, OSError) as exc:
                    errors.append(LABELS[module] + ': ' + str(exc))
            return tuple(records), errors
        self.refresh.setEnabled(False); self.view_button.setEnabled(False)
        self.worker = Operation(read, self)
        self.worker.success.connect(self.loaded)
        self.worker.failure.connect(lambda error: self.status.setText(error))
        self.worker.finished.connect(self.load_finished)
        self.worker.start()

    def load_finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater(); self.refresh.setEnabled(True); self.update_view_button()

    def loaded(self, result):
        self.records, self.errors = result
        self.updating = True
        country = self.country.currentData(); year = self.year.currentData()
        self.country.clear(); self.country.addItem('Any country', '')
        countries = {country_key(r.item.fields.get('country', '')) for r in self.records} - {''}
        for key in sorted(countries):
            self.country.addItem(key.title(), key)
        self.country.setCurrentIndex(max(0, self.country.findData(country)))
        years = set()
        for r in self.records:
            dates = date_range(r.item.fields)
            if dates:
                years.update(range(dates[0], dates[1] + 1))
        self.year.clear(); self.year.addItem('Select year', None)
        for value in sorted(years):
            self.year.addItem(str(value), value)
        self.year.setCurrentIndex(max(0, self.year.findData(year)))
        self.updating = False; self.update_results()

    def reset(self):
        self.updating = True
        for box in self.categories.values(): box.setChecked(False)
        self.country.setCurrentIndex(0); self.mode.setCurrentIndex(0); self.year.setCurrentIndex(0)
        self.start.clear(); self.end.clear()
        self.updating = False; self.update_results()

    def filters(self):
        mode = self.mode.currentIndex()
        if mode == 1:
            year = self.year.currentData()
            if year is None: raise ValueError('Select a specific year.')
            return year, year
        if mode == 2:
            if not self.start.text() or not self.end.text():
                raise ValueError('Enter both From and To years (1–9999).')
            lo, hi = int(self.start.text()), int(self.end.text())
            if not 1 <= lo <= hi <= 9999: raise ValueError('From year must be no later than To year (1–9999).')
            return lo, hi
        return None, None

    def checked(self):
        return {self.tree.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)
                for i in range(self.tree.topLevelItemCount())
                if self.tree.topLevelItem(i).checkState(0) == Qt.CheckState.Checked}

    def update_results(self, *_):
        if self.updating: return
        self.updating = True
        selected = self.checked()
        categories = tuple(m for m, box in self.categories.items() if box.isChecked())
        country = self.country.currentData() or ''
        mode = self.mode.currentIndex()
        self.year.setVisible(mode == 1); self.start.setVisible(mode == 2); self.end.setVisible(mode == 2)
        try:
            lo, hi = self.filters(); error = ''
        except ValueError as exc:
            lo = hi = None; error = str(exc)
        # Each facet ignores its own selection so alternatives remain reachable.
        for module, box in self.categories.items():
            available = bool(matching(self.records, (module,), country, lo, hi))
            box.setEnabled(available)
            if not available: box.setChecked(False)
        categories = tuple(m for m, box in self.categories.items() if box.isChecked())
        for index in range(1, self.country.count()):
            self.country.model().item(index).setEnabled(bool(matching(self.records, categories, self.country.itemData(index), lo, hi)))
        if self.country.currentIndex() > 0 and not self.country.model().item(self.country.currentIndex()).isEnabled():
            self.country.setCurrentIndex(0); country = ''
        dated = matching(self.records, categories, country)
        intervals = [date_range(r.item.fields) for r in dated if date_range(r.item.fields)]
        for index in range(1, self.year.count()):
            value = self.year.itemData(index)
            self.year.model().item(index).setEnabled(any(a <= value <= b for a, b in intervals))
        if mode == 1 and self.year.currentIndex() > 0 and not self.year.model().item(self.year.currentIndex()).isEnabled():
            self.year.setCurrentIndex(0); error = 'Select a specific year.'
        for index in (1, 2): self.mode.model().item(index).setEnabled(bool(intervals))
        results = () if error else matching(self.records, categories, country, lo, hi)
        self.tree.clear()
        for r in sorted(results, key=lambda r: (MODULES.index(r.module), r.item.title.casefold())):
            f = r.item.fields
            entry = QTreeWidgetItem([r.item.title, LABELS[r.module], f.get('country', ''), str(f.get('year') or f.get('years') or 'Unknown')])
            entry.setData(0, Qt.ItemDataRole.UserRole, r.key)
            entry.setFlags(entry.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            entry.setCheckState(0, Qt.CheckState.Checked if r.key in selected else Qt.CheckState.Unchecked)
            self.tree.addTopLevelItem(entry)
        self.status.setText('\n'.join(filter(None, (error or f'{len(results)} matching owned items.', *self.errors))))
        self.updating = False; self.update_view_button()

    def update_view_button(self, *_):
        if not self.updating:
            self.view_button.setEnabled(bool(self.checked()) and self.worker is None)

    def select_all(self):
        for i in range(self.tree.topLevelItemCount()): self.tree.topLevelItem(i).setCheckState(0, Qt.CheckState.Checked)

    def clear_selection(self):
        for i in range(self.tree.topLevelItemCount()): self.tree.topLevelItem(i).setCheckState(0, Qt.CheckState.Unchecked)

    def view_selected(self):
        selected = self.checked()
        if not selected: return
        answer = QMessageBox.question(self, 'View selected items', 'Do you wish to view the selected items?',
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes: return
        try:
            for module in MODULES:
                ids = sorted(key for m, key in selected if m == module)
                if ids: navigate(self.hub, module, ids)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, 'Cannot view selected items', str(exc))

    def reject(self):
        if self.worker is not None:
            self.status.setText('Please wait for collection loading to finish.'); return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None: event.ignore()
        else: super().closeEvent(event)
