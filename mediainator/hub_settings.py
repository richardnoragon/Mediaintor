"""Hub access to shared preferences and every registered module's settings."""
from PyQt6.QtWidgets import (QComboBox, QFormLayout, QLabel, QLineEdit, QPushButton,
                             QTabWidget, QVBoxLayout, QWidget)
from PyQt6.QtCore import Qt
from .database_info import DATABASE_MODULES, database_path, database_details
from .appearance import AppearanceDialog
from .modules import MODULES, module_panel
from .settings import SettingsError
from .movie_player import PlayerError
from .paper_store import PaperStoreError


class HubSettingsDialog(AppearanceDialog):
    def __init__(self, hub):
        super().__init__(hub.appearance, hub)
        self.hub = hub
        self.setWindowTitle('Settings')
        self.resize(600, 510)
        appearance = QWidget()
        appearance.setLayout(self.layout())
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget(); layout.addWidget(self.tabs)
        general = QWidget(); form = QFormLayout(general)
        note = QLabel('Shared preferences apply to every module. Module-specific settings can be changed even while that module is closed.')
        note.setWordWrap(True); form.addRow(note)
        self.import_mode = QComboBox()
        for text, mode in [('Copy files', 'copy'), ('Move files', 'move'), ('Leave files in place and create a link', 'link')]:
            self.import_mode.addItem(text, mode)
        form.addRow('Default import handling', self.import_mode)
        self.import_mode.currentIndexChanged.connect(self.save_import_mode)
        self.tabs.addTab(general, 'General')
        self.tabs.addTab(appearance, 'Appearance')
        page = QWidget(); page_layout = QVBoxLayout(page)
        self.module_choice = QComboBox()
        for module in MODULES:
            self.module_choice.addItem(module.name, module.id)
        page_layout.addWidget(self.module_choice)
        self.module_form = QFormLayout(); page_layout.addLayout(self.module_form)
        self.module_controls = {}
        self.database_details = QLabel()
        self.database_details.setObjectName('database_details')
        self.database_details.setTextFormat(Qt.TextFormat.PlainText)
        self.database_details.setWordWrap(True)
        self.database_details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        page_layout.addWidget(self.database_details)
        self.online_metadata=QPushButton('Online metadata consent / websites…')
        from .online_metadata_ui import open_settings
        self.online_metadata.clicked.connect(lambda:open_settings(self.hub,self.module_choice.currentData()))
        page_layout.addWidget(self.online_metadata)
        self.library = QPushButton('Choose Calibre library…')
        self.library.clicked.connect(hub.choose_library); page_layout.addWidget(self.library)
        help_text = QLabel('All modules inherit General and Appearance settings. Leave player/reader commands empty for the desktop default. Changes save when you select a value or finish editing a command.')
        help_text.setWordWrap(True); page_layout.addWidget(help_text); page_layout.addStretch()
        self.tabs.addTab(page, 'Modules')
        self.module_choice.currentIndexChanged.connect(self.load_module)
        self.result = QLabel(); self.result.setWordWrap(True); layout.addWidget(self.result)
        close = QPushButton('Close settings'); close.clicked.connect(self.close); layout.addWidget(close)
        host_module = getattr(hub, 'host_module', None)
        if host_module:
            self.module_choice.setCurrentIndex(self.module_choice.findData(host_module))
        self.refresh()

    def refresh(self):
        previous = self.import_mode.blockSignals(True)
        self.import_mode.setCurrentIndex(self.import_mode.findData(self.hub.state.get('import_mode', 'move')))
        self.import_mode.blockSignals(previous)
        self.load_module()

    def load_module(self, *_):
        while self.module_form.rowCount():
            self.module_form.removeRow(0)
        self.module_controls = {}
        module = next(m for m in MODULES if m.id == self.module_choice.currentData())
        for setting in module.settings:
            value = self.hub.state.get(setting.key, setting.default)
            if setting.choices:
                control = QComboBox(); control.addItems(setting.choices); control.setCurrentText(value)
                control.currentTextChanged.connect(lambda text, key=setting.key: self.change(key, text))
            else:
                control = QLineEdit(value)
                control.setPlaceholderText('System default (empty), or command with arguments')
                control.editingFinished.connect(lambda key=setting.key, widget=control: self.change(key, widget.text()))
            control.setAccessibleName(module.name + ' ' + setting.label)
            self.module_controls[setting.key] = control; self.module_form.addRow(setting.label, control)
        self.database_details.setVisible(module.id in DATABASE_MODULES)
        self.database_details.setText(database_details(database_path(self.hub, module.id), self.hub.state['profile_id'])
                                      if module.id in DATABASE_MODULES else '')
        self.online_metadata.setVisible(module.id not in ('documentinator','organizeinator'))
        self.library.setVisible(module.id == 'bookinator')
        can_choose_library = self.hub.live and getattr(self.hub, 'host_module', None) in (None, 'bookinator')
        self.library.setEnabled(can_choose_library)
        if self.hub.live and not can_choose_library:
            self.library.setToolTip('Choose the Calibre library from the Hub or Book-inator settings.')
        if not self.hub.live: self.library.setToolTip('Live Calibre library selection is available in normal mode.')

    def save_import_mode(self, *_):
        self.change('import_mode', self.import_mode.currentData())

    def change(self, key, value):
        try:
            if key in ('movie_player', 'music_player'):
                from .movie_player import validate_command
                value = validate_command(value)
            elif key == 'paper_reader':
                from .paper_adapters import validate_command
                value = validate_command(value)
            candidate = dict(self.hub.state, **{key: value})
            self.hub.store.save(candidate)
        except (SettingsError, PlayerError, PaperStoreError, ValueError, OSError) as exc:
            self.result.setText('Not saved; previous setting retained: ' + str(exc))
            self.reset_control(key)
            return False
        self.hub.state[key] = value
        self.apply_to_open_modules(key, value)
        self.reset_control(key)
        self.result.setText('Saved.')
        return True

    def reset_control(self, key):
        control = self.import_mode if key == 'import_mode' else self.module_controls.get(key)
        if control is None: return
        previous = control.blockSignals(True)
        if key == 'import_mode': control.setCurrentIndex(control.findData(self.hub.state.get(key, 'move')))
        elif isinstance(control, QComboBox):
            setting = next(s for m in MODULES for s in m.settings if s.key == key)
            control.setCurrentText(self.hub.state.get(key, setting.default))
        else:
            setting = next(s for m in MODULES for s in m.settings if s.key == key)
            control.setText(self.hub.state.get(key, setting.default))
        control.blockSignals(previous)

    def apply_to_open_modules(self, key, value):
        for module in MODULES:
            panel = module_panel(module.id, self.hub)
            if panel is None: continue
            if key in ('view', 'movie_view', 'music_view', module.id + '_view') and any(s.key == key for s in module.settings):
                previous = panel.view.blockSignals(True); panel.view.setCurrentText(value); panel.view.blockSignals(previous)
                # Book-inator keeps its view stack separately from catalog rendering.
                if module.id == 'bookinator': panel.pages.setCurrentIndex(0 if value == 'Grid' else 1)
                else: panel.render()
            if key == 'paper_startup' and module.id == 'paperinator':
                previous = panel.startup.blockSignals(True); panel.startup.setCurrentText(value); panel.startup.blockSignals(previous)
            if key == 'movie_player' and module.id == 'movieinator': panel.update_player_label()
            if key == 'music_player' and module.id == 'musicinator': panel.update_player_label()
            if key == 'paper_reader' and module.id == 'paperinator': panel.update_reader_label()
