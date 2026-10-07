"""Shared, persisted file handling choice for all import dialogs."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QComboBox, QCheckBox, QLabel


class ImportOptions(QWidget):
    def __init__(self, owner=None):
        super().__init__()
        self.owner = owner
        self.state = getattr(owner, 'state', {})
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel('File handling:'))
        self.choice = QComboBox()
        for label, value in [('Copy files', 'copy'), ('Move files', 'move'),
                             ('Leave files in place and create a link', 'link')]:
            self.choice.addItem(label, value)
        self.choice.setCurrentIndex(max(0, self.choice.findData(self.state.get('import_mode', 'move'))))
        layout.addWidget(self.choice)
        self.remember = QCheckBox('Use this as my preference for all modules')
        layout.addWidget(self.remember)
        self.note = QLabel('')
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.choice.currentIndexChanged.connect(self.changed)
        self.remember.toggled.connect(self.changed)
        self.changed()

    def mode(self):
        return self.choice.currentData()

    def changed(self, *_):
        self.note.setText({'copy': 'Copies are saved in the library; originals stay in place.',
                           'move': 'Files are saved in the library, then verified originals are removed.',
                           'link': 'Files stay in place. Keep them available at their current locations.'}[self.mode()])
        if self.remember.isChecked():
            self.state['import_mode'] = self.mode()
            save = getattr(self.owner, 'save', None)
            if save:
                save()
