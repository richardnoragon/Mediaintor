import sys
import argparse
from pathlib import Path
from PyQt6.QtCore import QStandardPaths, QLockFile
from PyQt6.QtWidgets import QApplication, QMessageBox
from .settings import SettingsError
from .process_hub import ProcessHub as Hub
from .process_settings import ProcessSettingsStore


def main():
    parser = argparse.ArgumentParser(description="Media-inator development preview")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--test-library', type=Path, help='Explicitly registered disposable library only')
    mode.add_argument('--sample', action='store_true', help='Built-in sample catalog without library access')
    parser.add_argument('--movie-catalog', type=Path, help='Movie-inator catalog file to use instead of the default (e.g. a disposable test catalog)')
    parser.add_argument('--music-catalog', type=Path, help='Music-inator catalog file to use instead of the default (e.g. a disposable test catalog)')
    parser.add_argument('--paper-library', type=Path, help='Paper-inator library folder to use instead of the default (e.g. a disposable test library); each profile gets its own subfolder')
    parser.add_argument('--collection-library', type=Path, help='Root for the seven collection modules; enables writable disposable collections in sample mode')
    args = parser.parse_args()
    app = QApplication(sys.argv)
    app.setApplicationName("Media-inator")
    app.setOrganizationName("Media-inator")
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation))
    from .sample_lab import available
    lab_root=available(folder/'Hub.db');lab_lock=None;lab_usage=None
    import os
    if os.environ.get('MEDIAINATOR_SAMPLE_LAB') and lab_root is None:
        QMessageBox.critical(None,'Sample Lab is unavailable','The registered lab or its reset baseline is missing. No lab was opened.')
        return 1
    if lab_root:
        from .sample_lab import usage_lock
        try:lab_usage=usage_lock(lab_root)
        except ValueError as exc:
            QMessageBox.warning(None,'Sample Lab is busy',str(exc));return 1
        lab_lock=QLockFile(str(lab_root.with_name(lab_root.name+'.reset.lock')))
        if not lab_lock.tryLock(0):
            QMessageBox.warning(None,'Sample Lab is busy','Another Sample Lab Hub or reset is running. Try again after it closes.')
            return 1
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        QMessageBox.critical(None, "Cannot create settings folder", f"Check available disk space and write permissions, then restart. Your library was not opened.\n\n{exc}")
        return 1
    lock = QLockFile(str(folder / "instance.lock"))
    if not lock.tryLock(0):
        QMessageBox.warning(None, "Media-inator cannot start", "Close the other Media-inator window and try again. If none is open, check that your settings folder is writable. Do not delete settings or recovery data.")
        return 1
    store = ProcessSettingsStore(folder / "Hub.db")
    try:
        state = store.load()
    except SettingsError as exc:
        QMessageBox.critical(None, "Cannot load settings", f"{exc}\nExisting settings were not overwritten. Keep a copy and repair the settings file, or use an application version supporting its schema. Do not delete recovery data. Settings location:\n{store.path}")
        return 1
    if args.test_library:
        from .library import check_library
        try:
            args.test_library = check_library(args.test_library)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(None, "Cannot use test library", str(exc))
            return 1
    try:
        window = Hub(store, state, args.test_library, live=not (args.sample or args.test_library),
                     app_data=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)),
                     movie_catalog=args.movie_catalog.expanduser().resolve() if args.movie_catalog else None,
                     music_catalog=args.music_catalog.expanduser().resolve() if args.music_catalog else None,
                     paper_library=args.paper_library.expanduser().resolve() if args.paper_library else None,
                     collection_library=args.collection_library.expanduser().resolve() if args.collection_library else None)
    except (SettingsError, OSError) as exc:
        QMessageBox.critical(None, 'Cannot open Hub storage', str(exc))
        return 1
    app.commitDataRequest.connect(window.commit_shutdown)
    window.show()
    result=app.exec()
    if window.sample_reset_requested and lab_root and lab_lock:
        # Acquire every module lock, including surviving windows not adopted by this Hub.
        held=[]
        try:
            import fcntl
            try:fcntl.flock(lab_usage,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError:raise ValueError('A Sample Lab process is still running. Close every lab module and retry the reset.') from None
            from .modules import MODULES
            for module in MODULES:
                runtime=folder/'module-runtime'/module.id
                runtime.mkdir(parents=True,exist_ok=True)
                module_lock=QLockFile(str(runtime/'instance.lock'))
                if not module_lock.tryLock(0):raise ValueError('A lab module is still running. Close it and retry the reset.')
                held.append(module_lock)
            for module_lock in held:module_lock.unlock()
            held.clear()
            lock.unlock()
            from .sample_lab import restore
            restore(lab_root)
            lab_lock.unlock()
            lab_usage.close()
            import os
            log=lab_root/'profile/state/desktop.log';log.parent.mkdir(parents=True,exist_ok=True)
            with log.open('a') as stream:
                os.dup2(stream.fileno(),1);os.dup2(stream.fileno(),2)
            os.execv(sys.executable,[sys.executable,'-m','mediainator',*sys.argv[1:]])
        except (OSError,ValueError) as exc:
            QMessageBox.critical(None,'Sample Lab reset did not complete',str(exc)+'\nThe lab and any dated backup remain available. Relaunch Sample Lab to continue.')
            return 1
        finally:
            for module_lock in held:module_lock.unlock()
    return result


if __name__ == "__main__":
    sys.exit(main())
