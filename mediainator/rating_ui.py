"""Shared, keyboard-accessible five-star selector for every collection module."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QToolButton, QWidget

from .ratings import validate_rating


class RatingSelector(QWidget):
    currentIndexChanged = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self.setAccessibleName('Your rating')
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(QLabel('Your rating:'))
        self.buttons = []
        for value in range(1, 6):
            button = QToolButton()
            button.setText('-')
            button.setAutoRaise(True)
            button.setAccessibleName(f'Rate {value} out of 5 stars')
            button.setToolTip(f'Select {value} out of 5 stars; completion is not required.')
            button.clicked.connect(lambda checked=False, n=value: self.setCurrentIndex(n))
            layout.addWidget(button)
            self.buttons.append(button)
        self.clear_button = QPushButton('Clear rating')
        self.clear_button.clicked.connect(lambda: self.setCurrentIndex(0))
        layout.addWidget(self.clear_button)
        layout.addStretch()
        self._render()

    def currentIndex(self):
        return self._value

    def setCurrentIndex(self, value):
        if type(value) is not int:
            raise ValueError('Invalid rating selection.')
        validate_rating(value if value else None)
        changed = self._value != value
        self._value = value
        self._render()
        if changed:
            self.currentIndexChanged.emit(value)

    def _render(self):
        for n, button in enumerate(self.buttons, 1):
            button.setText(('★' if n <= self._value else '☆') if self._value else '-')
            button.setStyleSheet('QToolButton { color: palette(mid); }' if not self._value else '')
        self.clear_button.setEnabled(bool(self._value))
        self.setAccessibleDescription(f'{self._value} out of 5 stars' if self._value else 'No rating. Select 1 to 5 stars.')
