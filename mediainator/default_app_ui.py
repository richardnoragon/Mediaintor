"""Desktop-default opening; association lookup never blocks the UI thread."""
from pathlib import Path
import shutil
from PyQt6.QtCore import QMimeDatabase, QProcess, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox, QInputDialog


def missing_default(parent):
    answer = QMessageBox.question(parent, 'No default application selected',
        'No default application selected. Would you like to select a default application?',
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No)
    if answer == QMessageBox.StandardButton.Yes:
        # DEFAULT-APP-01: implement application discovery/selection and association saving.
        QMessageBox.information(parent, 'Select default application — placeholder',
            'Application selection is not implemented yet (DEFAULT-APP-01). '
            'For now, choose a default application in your Linux desktop settings, then try again.')


def open_default(parent, path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        QMessageBox.warning(parent, 'File unavailable', f'The file is missing or unavailable:\n{path}')
        return
    executable = shutil.which('xdg-mime')
    if not executable:
        QMessageBox.warning(parent, 'Cannot check default application',
                            'The desktop association tool xdg-mime is unavailable.')
        return
    mime = QMimeDatabase().mimeTypeForFile(str(path)).name()
    process = QProcess(parent)
    timer = QTimer(process); timer.setSingleShot(True)
    finished = False
    def complete(error=None):
        nonlocal finished
        if finished: return
        finished = True; timer.stop()
        if error:
            process.kill()
            QMessageBox.warning(parent, 'Cannot check default application', error)
        elif process.exitCode() != 0:
            QMessageBox.warning(parent, 'Cannot check default application',
                                'The desktop association lookup failed. Please check your desktop settings.')
        elif not bytes(process.readAllStandardOutput()).strip():
            missing_default(parent)
        elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(parent, 'Cannot open file', 'The default application could not be started.')
        process.deleteLater()
    process.finished.connect(lambda *_: complete())
    process.errorOccurred.connect(lambda *_: complete('The desktop association lookup could not run.'))
    timer.timeout.connect(lambda: complete('The desktop association lookup timed out.'))
    process.start(executable, ['query', 'default', mime]); timer.start(5000)


def open_item(parent, module):
    if hasattr(parent, 'item_actions') and parent.item_actions.trash_view.isChecked(): return
    if module == 'bookinator':
        item = next((b for b in parent.books if b.id == parent.state.get('selected_book')), None)
        paths = [path for _, path in item.paths] if item else []
    else:
        item = parent.current()
        copies = [copy for edition in item.editions for copy in edition.copies] if item else []
        paths = ([copy.path for copy in copies if copy.path] if module == 'movieinator'
                 else [file.path for copy in copies for file in copy.files])
    if not item: return
    if hasattr(parent, 'item_actions'):
        controller = parent.item_actions
        paths.extend(entry['path'] for entry in controller.store().attachments([controller.key(item)]))
    paths = list(dict.fromkeys(paths))
    if not paths:
        QMessageBox.information(parent, 'No file attached', 'This item has no file to open. Import or attach a file first.')
        return
    path = paths[0]
    if len(paths) > 1:
        path, accepted = QInputDialog.getItem(parent, 'Open with default application',
                                            'Choose a file:', paths, 0, False)
        if not accepted: return
    open_default(parent, path)
