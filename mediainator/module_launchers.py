"""Responsive, alphabetically ordered Hub launch buttons."""
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class ModuleLaunchers(QWidget):
    def __init__(self, modules, launch, parent=None):
        super().__init__(parent)
        self.grid = QGridLayout(self)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid.setSpacing(12)
        self.buttons = {}
        self.cells = {}
        self.status_labels = {}
        self.columns = 0
        for module in sorted(modules, key=lambda module: module.name.casefold()):
            button = QPushButton(module.name)
            button.setEnabled(module.available)
            button.setToolTip(module.description)
            button.clicked.connect(lambda checked=False, mid=module.id: launch(mid))
            self.buttons[module.id] = button
            cell = QWidget()
            layout = QVBoxLayout(cell)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(2)
            layout.addWidget(button)
            status = QLabel(' ')
            status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(status)
            self.cells[module.id] = cell
            self.status_labels[module.id] = status
        self.arrange()

    def arrange(self):
        if not self.buttons:
            return
        margins = self.grid.contentsMargins()
        minimum = max(180, max(button.sizeHint().width() + 24 for button in self.buttons.values()))
        self.setMinimumWidth(minimum + margins.left() + margins.right())
        available = max(minimum, self.width() - margins.left() - margins.right())
        spacing = self.grid.horizontalSpacing()
        columns = max(1, min(4, (available + spacing) // (minimum + spacing)))
        if columns != self.columns:
            for cell in self.cells.values():
                self.grid.removeWidget(cell)
            for column in range(max(self.columns, columns)):
                self.grid.setColumnStretch(column, 1 if column < columns else 0)
            for index, cell in enumerate(self.cells.values()):
                self.grid.addWidget(cell, index // columns, index % columns)
            self.columns = columns
        width = (available - spacing * (columns - 1)) // columns
        for button in self.buttons.values():
            button.setMinimumWidth(minimum)
            button.setFixedHeight(max(button.sizeHint().height(), min(100, width // 4)))

    def set_running(self, module_id, running):
        self.status_labels[module_id].setText('Running' if running else ' ')
        button = self.buttons[module_id]
        button.setAccessibleDescription('Running. Select to focus this module.' if running else 'Select to launch this module.')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange) and hasattr(self, 'buttons'):
            self.arrange()
