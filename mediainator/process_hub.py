"""The coordinator UI never imports or constructs a module's catalog panel."""
from copy import deepcopy
from pathlib import Path
from PyQt6.QtCore import QByteArray, QTimer, Qt
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton,
                             QScrollArea, QMenu, QMessageBox)
from .appearance import AppearanceController
from .hub_settings import HubSettingsDialog
from .module_launchers import ModuleLaunchers
from .module_processes import ModuleProcesses
from .modules import MODULES
from .settings import SettingsError


class ProcessHub(QMainWindow):
    def __init__(self, store, state, library=None, live=False, app_data=None,
                 movie_catalog=None, music_catalog=None, paper_library=None, collection_library=None):
        super().__init__()
        self.store, self.state, self.live = store, state, live
        self.app_data = Path(app_data or store.path.parent / 'data')
        self.appearance = AppearanceController(store, state, self)
        self.appearance_dialog = None
        self.workspace_dialog = None
        self.closing = False
        self.sample_reset_requested = None
        self.shutdown_pending = False
        self.shutdown_selection = None
        self.active_module = 'hub'
        self.bookinator = self.movieinator = self.musicinator = self.paperinator = None
        self.collections = {}
        options = dict(library=library, live=live, app_data=self.app_data, movie_catalog=movie_catalog,
                       music_catalog=music_catalog, paper_library=paper_library, collection_library=collection_library)
        options = {key: str(value) if isinstance(value, Path) else value for key, value in options.items()}
        if hasattr(store.disk, 'register_connections'):
            connections = [('bookinator', 'app_data', self.app_data / 'Books' / 'Bookinator.db')]
            if live or movie_catalog:
                connections.append(('movieinator', 'catalog', movie_catalog or self.app_data / 'Movies' / 'catalog.sqlite'))
            if live or music_catalog:
                connections.append(('musicinator', 'catalog', music_catalog or self.app_data / 'Music' / 'catalog.sqlite'))
            if live or paper_library:
                root = Path(paper_library) if paper_library else self.app_data / 'Paper'
                connections.append(('paperinator', 'catalog', root / 'profiles' / state['profile_id'] / 'library.sqlite'))
            if live or collection_library:
                from .collection_specs import SPECS, catalog_filename
                root = Path(collection_library) if collection_library else self.app_data / 'Collections'
                connections.extend((mid, 'catalog', root / mid / 'profiles' / state['profile_id'] / ('DocumentJobs.sqlite' if mid=='documentinator' else catalog_filename(mid))) for mid in SPECS)
            store.disk.register_connections(connections)
        self.processes = ModuleProcesses(store.path, options, self)
        self.processes.changed.connect(self.module_changed)
        self.processes.message.connect(self.module_message)
        from .installation import window_title
        self.setWindowTitle(window_title())
        self.resize(1050, 760)
        if state.get('geometry'): self.restoreGeometry(QByteArray.fromHex(state['geometry'].encode()))
        central = QWidget(); layout = QVBoxLayout(central); self.setCentralWidget(central)
        layout.addWidget(QLabel('Media-inator Hub'))
        layout.addWidget(QLabel('Profile: ' + state['profile_name']))
        note = QLabel('Modules open in separate windows. Select a running module to focus it. Right-click a module for close and restart controls.')
        note.setWordWrap(True); layout.addWidget(note)
        self.menuBar().addMenu('Settings').addAction('Preferences…').triggered.connect(self.show_appearance)
        self.module_launchers = ModuleLaunchers(MODULES, self.launch_module)
        self.module_tiles = self.module_launchers.buttons
        for module in MODULES:
            self.set_status(module.id, 'Installed' if module.available else 'Not Installed')
            button = self.module_tiles[module.id]
            button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda position, mid=module.id: self.module_menu(mid, position))
        scroller = QScrollArea(); scroller.setWidgetResizable(True); scroller.setWidget(self.module_launchers)
        layout.addWidget(scroller, 1)
        from .sample_lab import available
        self.sample_lab_root = available(store.path)
        if self.sample_lab_root:
            self.reset_lab_button = QPushButton('Reset Sample Lab…')
            self.reset_lab_button.clicked.connect(self.reset_sample_lab)
            layout.addWidget(self.reset_lab_button)
        self.notice = QLabel(); self.notice.setWordWrap(True); layout.addWidget(self.notice)
        self.menuBar().addMenu('Modules').addAction('Close all modules').triggered.connect(self.close_all)
        activity_menu = self.menuBar().addMenu('Activity and recovery')
        for module in sorted(MODULES, key=lambda m: m.name):
            activity_menu.addAction(module.name).triggered.connect(lambda checked=False, mid=module.id: self.show_activity(mid))
        self.menuBar().addMenu('Workspaces').addAction('Manage named workspaces…').triggered.connect(self.show_workspaces)
        help_menu = self.menuBar().addMenu('Help')
        help_menu.addAction('User guide').triggered.connect(self.show_help)
        from .help_ui import about_text
        help_menu.addAction('About Media-inator Hub').triggered.connect(lambda: QMessageBox.about(self, 'About Media-inator Hub', about_text()))
        from .process_workspaces import ProcessWorkspaces
        self.workspaces = ProcessWorkspaces(self)
        self.sync_timer = QTimer(self); self.sync_timer.setInterval(1000)
        self.sync_timer.timeout.connect(self.sync_settings); self.sync_timer.start()
        QTimer.singleShot(0, self.workspaces.startup)
        from .assistance_ui import install as install_assistance
        install_assistance(self, help_menu)

    def set_status(self, module_id, status, detail=''):
        self.module_launchers.status_labels[module_id].setText(status)
        self.module_tiles[module_id].setAccessibleDescription(status + '. ' + detail)
        module = next(m for m in MODULES if m.id == module_id)
        self.module_tiles[module_id].setToolTip(module.description + '\n' + status + (' — ' + detail if detail else ''))

    def launch_module(self, module_id):
        if self.sample_reset_requested and module_id not in self.processes.active():return
        self.processes.launch(module_id)

    def module_changed(self, module_id, status, detail):
        self.set_status(module_id, status, detail)
        self.state[module_id + '_open'] = status not in ('Installed', 'Error', 'Not Installed')
        self.persist()
        prefix = next(m.name for m in MODULES if m.id == module_id) + ': '
        if detail: self.notice.setText(prefix + detail)
        elif self.notice.text().startswith(prefix): self.notice.clear()
        if self.shutdown_pending and not self.processes.active(): QTimer.singleShot(0, self.close)

    def module_message(self, module_id, message):
        event = message.get('event')
        if event == 'collectible_navigate':
            from .collectible_discovery import MODULES, validate_navigation
            try:
                if module_id not in MODULES or self.shutdown_pending:
                    return
                target = message['module']
                validate_navigation(self, target, message['ids'], message['profile'])
                self.processes.launch(target)
                self.processes.command(target, 'collectible_navigate', module=target,
                                       ids=message['ids'], profile=message['profile'])
            except (ValueError, KeyError, TypeError) as exc:
                self.notice.setText('Cannot view selected collection items: ' + str(exc))
            return
        if event == 'related_navigate':
            from .related_core import MODULES
            item = message.get('item', {})
            target = item.get('module') if isinstance(item, dict) else None
            if (module_id in MODULES and target in MODULES and message.get('profile') == self.state['profile_id']
                    and message.get('action') in ('display', 'play') and not self.shutdown_pending):
                self.processes.launch(target)
                self.processes.command(target, 'related_navigate', item=item, action=message['action'], profile=message['profile'])
            return
        self.workspaces.receive(module_id, message)
        if event == 'focused' or (event == 'heartbeat' and message.get('active')):
            self.active_module = module_id
        if event == 'close_cancelled':
            self.cancel_sample_reset()
            self.shutdown_pending = False
            self.shutdown_selection = None
            self.workspaces.abort('Workspace restore cancelled by module close review.')
            self.notice.setText('Close cancelled; the module remains open.')
        if event == 'error': self.notice.setText(message.get('detail', 'Module request failed.'))

    def module_menu(self, module_id, position):
        menu = QMenu(self)
        active = module_id in self.processes.active()
        menu.addAction('Focus' if active else 'Launch').triggered.connect(lambda: self.launch_module(module_id))
        close = menu.addAction('Close'); close.setEnabled(active)
        close.triggered.connect(lambda: self.processes.close(module_id))
        restart = menu.addAction('Restart'); restart.setEnabled(active)
        restart.triggered.connect(lambda: self.processes.close(module_id, restart=True))
        if active:
            menu.addSeparator()
            menu.addAction('Force close…').triggered.connect(lambda: self.force_stop(module_id))
            menu.addAction('Force restart…').triggered.connect(lambda: self.force_stop(module_id, restart=True))
        menu.exec(self.module_tiles[module_id].mapToGlobal(position))

    def force_stop(self, module_id, restart=False):
        name = next(m.name for m in MODULES if m.id == module_id)
        action = 'restart' if restart else 'close'
        answer = QMessageBox.warning(self, 'Force ' + action,
            f'Force {action} {name}? Unsaved changes will be lost and active imports may need recovery.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Yes:
            self.processes.force_stop(module_id, restart=restart)

    def cancel_sample_reset(self):
        self.sample_reset_requested = None
        if hasattr(self,'reset_lab_button'):self.reset_lab_button.setEnabled(True)

    def reset_sample_lab(self):
        if self.sample_reset_requested:return
        answer=QMessageBox.warning(self,'Reset Sample Lab',
            'Restore all Sample Lab databases, files, settings and report preferences to the prepared baseline? '
            'Test imports, exports and saved reports inside the lab will be cleared. '
            'Running modules must close first; cancelling a close cancels the reset. '
            'The current lab is retained in a dated backup beside the lab folder. '
            'Files outside the Sample Lab are not reset.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)
        if answer!=QMessageBox.StandardButton.Yes:return
        self.sample_reset_requested=self.sample_lab_root
        self.reset_lab_button.setEnabled(False)
        if not self.close() and not self.shutdown_pending:self.cancel_sample_reset()

    def close_all(self):
        for module_id in self.processes.active(): self.processes.close(module_id)

    def show_appearance(self):
        self.sync_settings()
        if self.appearance_dialog is None: self.appearance_dialog = HubSettingsDialog(self)
        else: self.appearance_dialog.refresh()
        self.appearance_dialog.show(); self.appearance_dialog.raise_(); self.appearance_dialog.activateWindow()

    def choose_library(self):
        if self.sample_reset_requested:return
        self.processes.launch('bookinator')
        self.processes.command('bookinator', 'choose_library')

    def sync_settings(self):
        try:
            changed = self.store.refresh(self.state)
            if 'appearance' in changed:
                self.appearance.saved = dict(changed['appearance']); self.appearance.apply(changed['appearance'])
            if changed and self.appearance_dialog: self.appearance_dialog.refresh()
        except (SettingsError, OSError) as exc:
            self.notice.setText(str(exc))

    def persist(self):
        try:
            self.store.save(self.state)
            return True
        except (SettingsError, OSError) as exc:
            self.notice.setText(str(exc)); return False

    def show_workspaces(self):
        from .workspace_ui import WorkspaceDialog
        if self.workspace_dialog is None: self.workspace_dialog = WorkspaceDialog(self)
        else: self.workspace_dialog.reload()
        self.workspace_dialog.show(); self.workspace_dialog.raise_()

    def show_activity(self, module_id):
        if self.sample_reset_requested:return
        self.processes.launch(module_id)
        self.processes.command(module_id, 'activity')

    def show_help(self):
        if hasattr(self, 'assistance'):
            self.assistance.open_help('guide:hub'); return
        from .help_ui import HelpDialog
        if getattr(self, 'help_dialog', None) is None:
            self.help_dialog = HelpDialog(self, 'User guide')
        self.help_dialog.show(); self.help_dialog.raise_()

    def capture_workspace(self):
        from .workspaces import WORKSPACE_MODULES, MODULE_SELECTIONS
        normal = self.normalGeometry() if self.isMaximized() else self.geometry()
        screen = self.screen(); available = screen.availableGeometry()
        rect = lambda r: [r.x(), r.y(), r.width(), r.height()]
        modules = ['hub'] + [m for m in WORKSPACE_MODULES if m in self.processes.active()]
        result = dict(modules=modules, active=self.active_module if self.active_module in modules else 'hub', selection=None,
                      geometry=dict(qt=bytes(self.saveGeometry()).hex(), normal=rect(normal), maximized=self.isMaximized(),
                                    screen=screen.name(), available=rect(available)))
        for mid in modules[1:]:
            snap = self.processes.sessions[mid].snapshot
            if mid == 'bookinator': result['selection'] = deepcopy(snap.get('selection'))
            for key, (owner, _) in MODULE_SELECTIONS.items():
                if owner == mid and snap.get(key): result[key] = deepcopy(snap[key])
        return result

    def commit_shutdown(self, manager):
        if self.processes.active():
            if manager.allowsInteraction(): self.close()
            manager.cancel()
        elif not self.close(): manager.cancel()

    def closeEvent(self, event):
        if self.processes.active():
            if not self.shutdown_pending:
                if not self.workspaces.flush(): event.ignore(); return
                self.shutdown_selection = set(self.processes.active())
                self.shutdown_pending = True
                self.close_all()
            self.notice.setText('Waiting for module close reviews. For an unresponsive module, right-click its button and choose Force close.')
            event.ignore(); return
        self.state['geometry'] = bytes(self.saveGeometry()).hex()
        if self.shutdown_selection is not None:
            for module in MODULES: self.state[module.id + '_open'] = module.id in self.shutdown_selection
        if not self.persist(): self.cancel_sample_reset(); event.ignore(); return
        if self.shutdown_selection is None and not self.workspaces.flush(): self.cancel_sample_reset(); event.ignore(); return
        self.closing = True
        if hasattr(self, 'assistance'): self.assistance.shutdown()
        self.sync_timer.stop(); self.workspaces.timer.stop(); self.processes.timer.stop()
        for child in (self.appearance_dialog, self.workspace_dialog, getattr(self, 'help_dialog', None)):
            if child: child.close()
        event.accept()
