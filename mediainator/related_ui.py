"""Shared related-media discovery, editing and navigation UI."""
from pathlib import Path
import sqlite3
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QTreeWidget, QTreeWidgetItem, QLineEdit, QInputDialog, QMessageBox,
    QListWidget, QDialogButtonBox)
from .related_core import (MediaItem, LinkStore, MODULES, TYPES, AUDIO, accessible,
    read_books, read_movies, read_music, suggest, item_from_snapshot)
from .item_actions_ui import Operation
from .movie_player import PlayerError as MoviePlayerError
from .music_player import PlayerError as MusicPlayerError

LABELS = {'bookinator': 'Books', 'movieinator': 'Movies', 'musicinator': 'Music'}


def catalog_paths(hub):
    from .database_info import database_path
    # Refresh the selected Calibre library from shared state in separate module hosts.
    root = hub.state.get('library') if hub.live else hub.library
    return dict(bookinator=Path(root) if root else None,
                movieinator=database_path(hub, 'movieinator'),
                musicinator=database_path(hub, 'musicinator'))


def load_catalogs(paths, book_database):
    items, errors = [], []
    for module, path in paths.items():
        if path is None:
            errors.append(LABELS[module] + ': no catalog configured.'); continue
        try:
            items.extend(read_books(path, book_database) if module == 'bookinator' else
                         read_movies(path) if module == 'movieinator' else read_music(path))
        except (OSError, ValueError, sqlite3.Error, KeyError, TypeError) as exc:
            errors.append(LABELS[module] + ': catalog unavailable: ' + str(exc))
    # File-system checks run on the worker, never while the results tree renders.
    for item in items:
        item.availability_cache = item.playable
    return items, errors


def selected_record(panel, module):
    if module == 'bookinator':
        return next((b.uuid for b in panel.books if b.id == panel.state.get('selected_book')), None)
    item = panel.current()
    return item.id if item else None


def guard(panel, module):
    if module == 'bookinator':
        if panel.import_active() or panel.bulk_active() or (panel.loader and panel.loader.active):
            return False
    elif panel.busy():
        return False
    return panel.editor_review()


def install(panel, module):
    if hasattr(panel, 'related_button'):
        return
    button = QPushButton('Related books/movies/music', panel)
    button.setObjectName('related_media_button')
    panel.layout().insertWidget(2, button)
    panel.related_button = button
    panel.related_dialogs = []

    def show():
        if not guard(panel, module):
            return
        record = selected_record(panel, module)
        if not record or getattr(getattr(panel, 'item_actions', None), 'trash_view', None) and panel.item_actions.trash_view.isChecked():
            QMessageBox.information(panel, 'Related media', 'Select an item outside Trash first.'); return
        dialog = RelatedDialog(panel.window(), module, record)
        panel.related_dialogs.append(dialog)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.destroyed.connect(lambda: panel.related_dialogs.remove(dialog) if dialog in panel.related_dialogs else None)
        dialog.show()
    button.clicked.connect(show)


class RelatedDialog(QDialog):
    def __init__(self, hub, module, record):
        super().__init__(hub)
        self.hub, self.module, self.record = hub, module, record
        self.store = LinkStore(hub.app_data / 'MediaLinks.sqlite', hub.state['profile_id'])
        self.items = {}; self.worker = None; self.prompted = False
        self.setWindowTitle('Related books/movies/music'); self.resize(960, 590)
        layout = QVBoxLayout(self)
        self.status = QLabel('Reading local catalogs…'); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.source_box = QComboBox(); self.source_box.setAccessibleName('Link from album, track, book or series')
        layout.addWidget(self.source_box)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(['Related item', 'Relationship / suggestion', 'Availability'])
        self.tree.setColumnWidth(0, 440); self.tree.setColumnWidth(1, 260); layout.addWidget(self.tree, 1)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_item())
        row = QHBoxLayout(); layout.addLayout(row)
        for text, fn in [('Display / Read / Play…', self.open_item), ('Confirm suggestion…', self.confirm),
                         ('Search local database / Add link…', self.search), ('Edit link…', self.edit),
                         ('Remove link', self.remove), ('Refresh', self.reload)]:
            b = QPushButton(text); b.clicked.connect(fn); row.addWidget(b)
        close = QPushButton('Close'); close.clicked.connect(self.close); layout.addWidget(close)
        self.source_box.currentIndexChanged.connect(self.render)
        self.reload()

    def reload(self):
        if self.worker:
            return
        self.status.setText('Reading local catalogs…')
        paths = catalog_paths(self.hub)
        self.worker = Operation(lambda: load_catalogs(paths, self.hub.book_database), self)
        self.worker.success.connect(self.loaded)
        self.worker.failure.connect(lambda error: self.status.setText('Lookup failed: ' + error))
        self.worker.finished.connect(self.finished_loading)
        self.worker.start()

    def finished_loading(self):
        self.worker.deleteLater(); self.worker = None

    def loaded(self, result):
        items, errors = result
        self.items = {i.key: i for i in items}; self.errors = errors
        previous = self.source_box.currentData()
        roots = [i for i in items if i.module == self.module and i.id == self.record and i.kind in ('book', 'movie', 'album')]
        self.source_box.blockSignals(True); self.source_box.clear()
        if roots:
            root = roots[0]
            sources = [root] + [i for i in items if i.module == self.module and
                ((i.kind == 'track' and i.parent == root.id) or (i.kind == 'series' and root.key in i.members))]
            for i in sources:
                self.source_box.addItem(f'{i.kind.title()}: {i.title} · {i.subtitle}', i.key)
        index = self.source_box.findData(previous)
        if index >= 0:
            self.source_box.setCurrentIndex(index)
        self.source_box.blockSignals(False)
        self.render()

    def source(self):
        return self.items.get(self.source_box.currentData())

    def render(self, *_):
        self.tree.clear(); source = self.source()
        if source is None:
            self.status.setText('Selected record is unavailable or the catalog could not be read.\n' + '\n'.join(getattr(self, 'errors', []))); return
        groups = {m: QTreeWidgetItem(self.tree, [LABELS[m]]) for m in MODULES if m != source.module}
        linked = set(); count = 0
        try:
            for link in self.store.links(source):
                saved = item_from_snapshot(link['item']); item = self.items.get(saved.key, saved)
                linked.add(item.key)
                direction = link['source']['title'] + ' → ' + link['target']['title']
                node = QTreeWidgetItem(groups[item.module], [item.title + ' · ' + item.kind + ' · ' + item.subtitle,
                    link['type'] + (' (series link)' if link['inherited'] else ''), item.status])
                node.setToolTip(0, item.title + '\n' + item.subtitle)
                node.setToolTip(1, direction)
                node.setData(0, Qt.ItemDataRole.UserRole, (item.key, link, None)); count += 1
            for item, reason in suggest(source, self.items.values()):
                if item.key in linked:
                    continue
                node = QTreeWidgetItem(groups[item.module], [item.title + ' · ' + item.kind + ' · ' + item.subtitle,
                    'Suggestion — not saved', item.status])
                node.setToolTip(0, item.title + '\n' + item.subtitle)
                node.setToolTip(1, reason); node.setData(0, Qt.ItemDataRole.UserRole, (item.key, None, reason)); count += 1
        except (OSError, sqlite3.Error, ValueError) as exc:
            self.status.setText('Relationships unavailable: ' + str(exc)); return
        self.tree.expandAll()
        self.status.setText(('Choose a related item, confirm a suggestion, or search the local database.' if count else 'No match.') +
                            '\n' + '\n'.join(getattr(self, 'errors', [])))
        if not count and not self.prompted:
            self.prompted = True
            QTimer.singleShot(0, self.offer_search)

    def offer_search(self):
        if self.isVisible() and QMessageBox.question(self, 'No match', 'No match. Would you like to search the local Movie/Music/Book database?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.search()

    def selection(self):
        node = self.tree.currentItem()
        return node.data(0, Qt.ItemDataRole.UserRole) if node else None

    def search(self):
        source = self.source()
        if not source:
            return
        dialog = QDialog(self); dialog.setWindowTitle('Search local database / Add link'); dialog.resize(820, 480)
        layout = QVBoxLayout(dialog); query = QLineEdit(); query.setPlaceholderText('Title, artist, year, album or series')
        layout.addWidget(query); results = QListWidget(); layout.addWidget(results)
        candidates = [i for i in self.items.values() if i.module != source.module and i.available]
        def fill():
            results.clear(); text = query.text().casefold()
            from PyQt6.QtWidgets import QListWidgetItem
            for item in candidates:
                if text in (item.title + ' ' + item.subtitle + ' ' + item.series).casefold():
                    node = QListWidgetItem(f'{LABELS[item.module]} · {item.kind} · {item.title} · {item.subtitle} · {item.status}')
                    node.setData(Qt.ItemDataRole.UserRole, item.key); results.addItem(node)
        query.textChanged.connect(fill); fill()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec() and results.currentItem():
            self.save_link(source, self.items[results.currentItem().data(Qt.ItemDataRole.UserRole)])

    def save_link(self, source, target, link=None):
        if not link and (not source.available or not target.available):
            QMessageBox.information(self, 'Unavailable', 'New connections require available digital files on both sides.'); return
        pair = {source.module, target.module}
        types = (('Soundtrack', 'Score', 'Song', 'Related') if pair == {'movieinator', 'musicinator'} else
                 ('Film adaptation', 'Novelization', 'Inspired by', 'Related') if pair == {'bookinator', 'movieinator'} else
                 ('Inspired by', 'Music mentioned in book', 'Reading playlist', 'Related'))
        relation, ok = QInputDialog.getItem(self, 'Relationship type',
            source.title + ' → ' + target.title + '\nChoose relationship type:', types,
            types.index(link['type']) if link and link['type'] in types else 0, False)
        if not ok:
            return
        # Direction is explicit for adaptations and inspiration; users can reverse it.
        forward = 'From this item: ' + source.title + ' → ' + target.title
        reverse = 'From related item: ' + target.title + ' → ' + source.title
        direction, ok = QInputDialog.getItem(self, 'Relationship direction',
            'For Inspired by, the first item is inspired by the second.\nFor Film adaptation / Novelization, the first item adapts the second.',
            [forward, reverse], 0, False)
        if not ok:
            return
        if direction == reverse:
            source, target = target, source
        if QMessageBox.question(self, 'Save relationship', f'Save {relation}:\n{source.title} → {target.title}?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.save(source, target, relation, link['id'] if link else None); self.render()
        except (OSError, sqlite3.Error, ValueError) as exc:
            QMessageBox.warning(self, 'Relationship not saved', str(exc))

    def confirm(self):
        value = self.selection()
        if value and not value[1] and value[0] in self.items:
            self.save_link(self.source(), self.items[value[0]])

    def edit(self):
        value = self.selection()
        if value and value[1]:
            link = value[1]
            a, b = item_from_snapshot(link['source']), item_from_snapshot(link['target'])
            self.save_link(self.items.get(a.key, a), self.items.get(b.key, b), link)

    def remove(self):
        value = self.selection()
        if value and value[1] and QMessageBox.question(self, 'Remove relationship',
                'Remove this relationship from both sides? A series relationship is removed for all its members.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Yes:
            try:
                self.store.remove(value[1]['id']); self.render()
            except (OSError, sqlite3.Error) as exc:
                QMessageBox.warning(self, 'Relationship not removed', str(exc))

    def open_item(self):
        value = self.selection()
        if not value:
            return
        item = self.items.get(value[0])
        if item is None and value[1]:
            item = item_from_snapshot(value[1]['item'])
        if item:
            action_dialog(self.hub, item, self)

    def closeEvent(self, event):
        if self.worker:
            self.status.setText('Wait for local catalog lookup to finish before closing.'); event.ignore()
        else:
            event.accept()


def action_dialog(hub, item, parent):
    box = QMessageBox(parent); box.setWindowTitle(item.title)
    box.setText(item.title + '\n' + item.status)
    display = box.addButton('Display', QMessageBox.ButtonRole.ActionRole)
    labels = list(item.playable)
    is_audio = item.kind != 'book' or all(Path(f.path).suffix.lower().lstrip('.') in AUDIO for fs in item.playable.values() for f in fs)
    launch = box.addButton('Play' if is_audio else 'Read / Play', QMessageBox.ButtonRole.ActionRole)
    if item.kind == 'book' and not is_audio:
        launch.setText('Read' if not any(Path(f.path).suffix.lower().lstrip('.') in AUDIO for fs in item.playable.values() for f in fs) else 'Read / Play')
    launch.setEnabled(bool(labels)); box.addButton(QMessageBox.StandardButton.Cancel); box.exec()
    if box.clickedButton() not in (display, launch):
        return
    action = 'display' if box.clickedButton() is display else 'play'
    navigate(hub, item, action)


def navigate(hub, item, action):
    if getattr(hub, 'closing', False):
        return
    if getattr(hub, 'host_module', None) and hub.host_module != item.module:
        service = getattr(hub, 'service', None)
        if service and service.clients:
            service.broadcast(dict(event='related_navigate', item=item.snapshot(), action=action,
                                   profile=hub.state['profile_id']))
        else:
            QMessageBox.information(hub, 'Hub unavailable', 'Reopen the Hub to navigate to another module. Saved links are retained.')
        return
    receive_navigation(hub, item.snapshot(), action, hub.state['profile_id'])


def receive_navigation(hub, snapshot, action, profile):
    """Resolve current catalog/file state again; IPC never supplies executable paths."""
    if getattr(hub, 'closing', False):
        return
    item_from_snapshot(snapshot)
    if profile != hub.state['profile_id'] or snapshot.get('module') not in MODULES or action not in ('display', 'play'):
        raise ValueError('Invalid related-media navigation request.')
    if getattr(hub, '_related_navigation_worker', None):
        raise ValueError('Another related-media navigation is loading. Please retry.')
    paths = catalog_paths(hub); module = snapshot['module']
    worker = Operation(lambda: load_catalogs({module: paths[module]}, hub.book_database), hub)
    hub._related_navigation_worker = worker
    def done(result):
        try:
            items, errors = result; saved = item_from_snapshot(snapshot)
            item = next((i for i in items if i.key == saved.key), None)
            if item is None:
                raise ValueError('The linked record or catalog is unavailable. ' + '\n'.join(errors))
            perform_navigation(hub, item, items, action)
        except (OSError, ValueError, sqlite3.Error, MoviePlayerError, MusicPlayerError) as exc:
            QMessageBox.warning(hub, 'Related media unavailable', str(exc))
    worker.success.connect(done)
    worker.failure.connect(lambda error: QMessageBox.warning(hub, 'Related media unavailable', error))
    def finished():
        hub._related_navigation_worker = None; worker.deleteLater()
    worker.finished.connect(finished); worker.start()


def perform_navigation(hub, item, items, action, attempt=0):
    if getattr(hub, 'closing', False):
        return
    if item.kind == 'series':
        members = [i for i in items if i.key in item.members]
        labels = [i.title + ' · ' + i.status for i in members]
        if not labels:
            raise ValueError('This series has no available catalog members.')
        label, ok = QInputDialog.getItem(hub, item.title, 'Choose a book:', labels, 0, False)
        if not ok:
            return
        return perform_navigation(hub, members[labels.index(label)], items, action)
    panel = getattr(hub, item.module, None)
    if panel is None:
        {'bookinator': hub.open_books, 'movieinator': hub.open_movies, 'musicinator': hub.open_music}[item.module]()
        panel = getattr(hub, item.module)
    if item.module == 'bookinator' and panel.loader and (panel.loader.active or (not panel.books and getattr(hub, 'initial_books_pending', False))):
        if attempt >= 120:
            raise ValueError('The book catalog is still loading. Retry when it finishes.')
        def retry():
            try:
                perform_navigation(hub, item, items, action, attempt + 1)
            except (OSError, ValueError, sqlite3.Error, MoviePlayerError, MusicPlayerError) as exc:
                QMessageBox.warning(hub, 'Related media unavailable', str(exc))
        timer = QTimer(hub)
        timer.setSingleShot(True)
        timer.timeout.connect(retry)
        timer.timeout.connect(timer.deleteLater)
        timer.start(250)
        return
    if not guard(panel, item.module):
        return
    if item.module == 'bookinator':
        key = next((b.id for b in panel.books if b.uuid == item.id), None)
        if not key:
            raise ValueError('Refresh Book-inator before displaying this newly added book.')
        state_key = 'selected_book'
    else:
        panel.reload(); key = item.parent if item.kind == 'track' else item.id
        state_key = 'selected_movie' if item.module == 'movieinator' else 'selected_album'
    trash = getattr(getattr(panel, 'item_actions', None), 'trash_view', None)
    if trash and trash.isChecked():
        trash.setChecked(False)
    panel.clear_search_filters(); panel.state[state_key] = key; panel.render()
    hub.tabs.setCurrentWidget(panel); hub.show(); hub.raise_(); hub.activateWindow()
    if item.kind == 'track' and action == 'display':
        track_display(hub, item, items)
    if action == 'display':
        return
    copies = item.playable
    if not copies:
        raise ValueError('Unavailable: reconnect the drive or locate the files before playback.')
    label = next(iter(copies))
    if len(copies) > 1:
        label, ok = QInputDialog.getItem(hub, 'Choose format / copy', item.title, list(copies), 0, False)
        if not ok:
            return
    files = tuple(f for f in copies[label] if accessible(f.path))
    if not files:
        raise ValueError('Files became unavailable. Reconnect the drive and retry.')
    if item.kind == 'book' and Path(files[0].path).suffix.lower().lstrip('.') not in AUDIO:
        book = next((b for b in panel.books if b.uuid == item.id), None)
        if book and files[0].path in dict(book.paths).values():
            panel.open_format(files[0].path)
        else:
            from PyQt6.QtGui import QDesktopServices
            from PyQt6.QtCore import QUrl
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(files[0].path)):
                raise ValueError('No application could open this attached book file.')
    elif item.module == 'movieinator':
        from .movie_player import launch
        launch(hub.state.get('movie_player', ''), files[0].path)
    else:
        from .music_player import launch_album
        launch_album(hub.state.get('music_player', ''), files, hub.app_data / 'RelatedPlaylists')
    hub.persist()


def track_display(hub, item, items):
    """Read-only album track list with the exact catalog track selected."""
    dialog = QDialog(hub); dialog.setWindowTitle('Track in album — ' + item.subtitle)
    layout = QVBoxLayout(dialog); view = QListWidget(); layout.addWidget(view)
    for track in items:
        if track.kind == 'track' and track.parent == item.parent:
            view.addItem(track.title + ' · ' + track.subtitle + ' · ' + track.status)
            if track.id == item.id:
                view.setCurrentRow(view.count() - 1)
    close = QPushButton('Close'); close.clicked.connect(dialog.accept); layout.addWidget(close)
    dialog.resize(780, 420); dialog.exec()


def loading(hub):
    if getattr(hub, '_related_navigation_worker', None):
        return True
    return any(dialog.worker for module in MODULES for dialog in
               getattr(getattr(hub, module, None), 'related_dialogs', ()))
