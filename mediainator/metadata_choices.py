"""Explicit keep, overwrite and reviewed merge of incoming book metadata."""
from copy import deepcopy
from .metadata_rules import FIELDS, equal, validate


def combine(existing, incoming, mode, choices=None):
    if mode not in ('keep', 'overwrite', 'merge'): raise ValueError('Unknown metadata handling choice.')
    if set(incoming) - set(FIELDS): raise ValueError('Unsupported incoming metadata fields.')
    selected = deepcopy(existing)
    conflicts = []
    choices = choices or {}
    if mode == 'keep': return selected, conflicts
    if mode == 'overwrite':
        selected.update(deepcopy(incoming))
        if not selected['series']: selected['series_index'] = None
        return selected, conflicts
    paired_series = ('series' in incoming and bool(incoming['series']) and bool(existing['series'])
                     and incoming['series'] != existing['series'])
    for field, value in incoming.items():
        if field == 'series_index' and paired_series: continue
        previous = existing[field]
        if field in ('authors', 'tags'):
            merged = []
            seen = set()
            for entry in [*previous, *value]:
                identity = entry.strip().casefold()
                if identity not in seen: merged.append(entry); seen.add(identity)
            selected[field] = merged
        elif equal(field, previous, value) or value in ('', None):
            continue
        elif previous in ('', None):
            selected[field] = deepcopy(value)
        elif choices.get(field) in ('existing', 'incoming'):
            selected[field] = deepcopy(value if choices[field] == 'incoming' else previous)
        else:
            conflicts.append(field)
        if field == 'series' and paired_series and choices.get(field) == 'incoming':
            selected['series_index'] = incoming.get('series_index', 1.0)
    if not selected['series']: selected['series_index'] = None
    return selected, conflicts


def review(parent, existing, incoming):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QComboBox, QTableWidget, QTableWidgetItem, QDialogButtonBox, QAbstractItemView
    dialog = QDialog(parent); dialog.setWindowTitle('Review book metadata'); dialog.resize(850, 430)
    layout = QVBoxLayout(dialog)
    note = QLabel('Choose how incoming edits should affect existing metadata. Merge combines authors/tags and fills empty fields; review differing values. Calibre is changed only through Save metadata.')
    note.setWordWrap(True); layout.addWidget(note)
    policy = QComboBox(); policy.setObjectName('metadata_policy')
    for label, value in [('Keep existing metadata', 'keep'), ('Overwrite with incoming metadata', 'overwrite'), ('Merge metadata — review conflicts', 'merge')]:
        policy.addItem(label, value)
    policy.setCurrentIndex(2); layout.addWidget(policy)
    table = QTableWidget(); table.setColumnCount(4); table.setHorizontalHeaderLabels(['Field', 'Existing', 'Incoming', 'Result / choice'])
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    layout.addWidget(table)
    notice = QLabel(); notice.setWordWrap(True); layout.addWidget(notice)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
    controls = {}
    result = {}

    def display(field, value):
        if field == 'cover': return 'Image present' if value else 'No cover'
        return ', '.join(value) if isinstance(value, list) else ('' if value is None else str(value))

    def update():
        candidate, conflicts = combine(existing, incoming, policy.currentData(), {field: control.currentData() for field, control in controls.items()})
        error = 'Choose a value for each conflicting field.' if conflicts else ''
        if not error:
            try: validate(candidate)
            except ValueError as exc: error = str(exc)
        notice.setText(error or 'Review complete. Accept to update the editor draft.')
        buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not error)
        for row, field in enumerate(incoming):
            if field not in controls:
                table.setItem(row, 3, QTableWidgetItem(display(field, candidate[field])))
        result.clear(); result.update(candidate)

    def rebuild():
        controls.clear(); table.setRowCount(0)
        candidate, conflicts = combine(existing, incoming, policy.currentData())
        table.setRowCount(len(incoming))
        for row, (field, value) in enumerate(incoming.items()):
            for column, text in enumerate((field, display(field, existing[field]), display(field, value))):
                cell = QTableWidgetItem(text)
                if field == 'cover' and column in (1, 2):
                    image_data = existing[field] if column == 1 else value
                    if image_data:
                        import base64
                        from PyQt6.QtGui import QIcon, QPixmap
                        from PyQt6.QtCore import QSize
                        pixmap = QPixmap(); pixmap.loadFromData(base64.b64decode(image_data))
                        cell.setIcon(QIcon(pixmap)); table.setIconSize(QSize(70, 90)); table.setRowHeight(row, 95)
                table.setItem(row, column, cell)
            if field in conflicts:
                control = QComboBox(); control.setObjectName('metadata_choice_' + field)
                control.addItem('Choose…', None); control.addItem('Keep existing', 'existing'); control.addItem('Use incoming', 'incoming')
                if field == 'series': control.setToolTip('The series name and its number are kept together.')
                controls[field] = control; table.setCellWidget(row, 3, control)
                control.currentIndexChanged.connect(update)
            else: table.setItem(row, 3, QTableWidgetItem(display(field, candidate[field])))
        table.resizeColumnsToContents(); update()

    policy.currentIndexChanged.connect(rebuild); rebuild()
    if dialog.exec() != QDialog.DialogCode.Accepted: return None
    return dict(result)
