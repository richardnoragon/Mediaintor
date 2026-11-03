"""Bibliography workspace, reviewed reference imports and Writer connection setup."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton, QLabel,
    QTextBrowser, QFileDialog, QMessageBox, QListWidget, QListWidgetItem, QDialogButtonBox)
from .citations import STYLES, import_fields, missing_fields, parse_references, render
from .citation_bridge import library_records, book_records


def connection(owner):
    return dict(version=1, root=str(owner.store.root.resolve()), profile_id=owner.store.profile_id,
                library_uuid=owner.store.library_uuid(),
                selected_ids=['paper:' + i for i in (getattr(owner, 'checked_ids', set()) or owner.selected_ids())])


def build_extension(destination):
    source = Path(__file__).with_name('writer_extension')
    with ZipFile(destination, 'w', ZIP_DEFLATED, strict_timestamps=False) as archive:
        for path in sorted(source.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                archive.write(path, path.relative_to(source))
        archive.writestr('Scripts/python/runtime.json', json.dumps(dict(
            python=sys.executable, module_root=str(Path(__file__).resolve().parent.parent))))


class BibliographyDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner); self.owner = owner; self.setWindowTitle('Bibliographies and LibreOffice Writer')
        self.resize(900, 700); layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Choose sources, preview a bibliography, or connect LibreOffice Writer.'))
        row = QHBoxLayout(); self.scope = QComboBox()
        self.scope.addItem('Checked / selected papers', None)
        for p in owner.library.projects: self.scope.addItem('Project: ' + p.name, p.id)
        row.addWidget(self.scope); self.style = QComboBox()
        for key, label in STYLES.items(): self.style.addItem(label, key)
        row.addWidget(self.style); layout.addLayout(row)
        for labels in [[('Preview bibliography', self.preview), ('Export HTML…', self.export_html)],
                       [('Import reference file…', self.import_references), ('Link Bookinator books…', self.link_books)],
                       [('Save Writer connection…', self.save_connection), ('Build LibreOffice extension…', self.extension)]]:
            row = QHBoxLayout()
            for label, slot in labels:
                button = QPushButton(label); button.clicked.connect(slot); row.addWidget(button)
            layout.addLayout(row)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.browser = QTextBrowser(); self.browser.setOpenExternalLinks(False); layout.addWidget(self.browser)
        layout.addWidget(QLabel('Writer setup: install the .oxt using Tools → Extensions, restart LibreOffice,\n'
                               'then use the Paperinator menu to connect the saved connection file. Save documents as .odt.\n'
                               'Citation formatting: citeproc-js by Frank Bennett; styles by the CSL project.'))
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close); close.rejected.connect(self.reject); layout.addWidget(close)

    def selected_records(self):
        records, _ = library_records(connection(self.owner))
        project = self.scope.currentData()
        ids = self.owner.library.container(project).item_ids if project else (
            getattr(self.owner, 'checked_ids', set()) or self.owner.selected_ids())
        selected = {'paper:' + i for i in ids}
        result = [r for r in records if r['id'] in selected]
        if not result: raise ValueError('Check papers in the library or choose a project containing papers.')
        return result

    def preview(self):
        try:
            records = self.selected_records()
            result = render(records, style=self.style.currentData(), uncited=[r['id'] for r in records])
            self.html = '<html><head><meta charset="utf-8"></head><body>' + ''.join(result['bibliography']) + '</body></html>'
            self.browser.setHtml(self.html)
            warnings = [r['title'] + ': missing ' + ', '.join(missing_fields(r)) for r in records if missing_fields(r)]
            self.status.setText(f'{len(records)} reference(s). ' + '\n'.join(warnings))
            return True
        except Exception as exc:
            self.status.setText(str(exc)); return False

    def export_html(self):
        if not self.preview(): return
        path, _ = QFileDialog.getSaveFileName(self, 'Export bibliography', 'bibliography.html', 'HTML (*.html)')
        if path:
            try: Path(path).write_text(self.html, encoding='utf-8')
            except OSError as exc: self.status.setText(str(exc))

    def import_references(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Import references', '', 'Reference files (*.bib *.bibtex *.ris *.json *.csljson)')
        if not path: return
        try:
            records = parse_references(path)
            from .paper_store import validate_item
            fields = [validate_item(import_fields(r)) for r in records]
            library = self.owner.store.load()
            existing_dois = {i.doi.casefold() for i in library.items if i.doi}
            existing_titles = {i.title.casefold().strip() for i in library.items}
            choices = QDialog(self); choices.setWindowTitle('Review references to import'); choices.resize(750, 500)
            layout = QVBoxLayout(choices); listing = QListWidget(); layout.addWidget(listing)
            for record, f in zip(records, fields):
                duplicate = bool(f.get('doi') and f['doi'].casefold() in existing_dois or f['title'].casefold().strip() in existing_titles)
                text = f['title'] + (' — possible duplicate (unchecked)' if duplicate else '')
                missing = missing_fields(record)
                if missing: text += ' — missing ' + ', '.join(missing)
                item = QListWidgetItem(text); item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked if duplicate else Qt.CheckState.Checked); listing.addItem(item)
                if f.get('doi'): existing_dois.add(f['doi'].casefold())
                existing_titles.add(f['title'].casefold().strip())
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Import checked references')
            buttons.accepted.connect(choices.accept); buttons.rejected.connect(choices.reject); layout.addWidget(buttons)
            if choices.exec() != QDialog.DialogCode.Accepted: return
            selected = [(f, r) for index, (f, r) in enumerate(zip(fields, records)) if listing.item(index).checkState() == Qt.CheckState.Checked]
            count = 0
            try:
                for f, r in selected:
                    self.owner.store.add_item(f, states={'needs_review': bool(missing_fields(r))}); count += 1
            finally:
                self.owner.reload(); self.status.setText(f'{count} reference(s) imported; {len(selected) - count} not imported.')
        except Exception as exc: self.status.setText(self.status.text() + '\n' + str(exc))

    def link_books(self):
        root = QFileDialog.getExistingDirectory(self, 'Choose the Bookinator / Calibre library to link')
        if not root: return
        try:
            records = book_records(root)
            dialog = QDialog(self); dialog.setWindowTitle('Link Bookinator books'); dialog.resize(700, 500)
            layout = QVBoxLayout(dialog); layout.addWidget(QLabel('Book metadata stays owned by Bookinator. Refresh reads current metadata.'))
            listing = QListWidget(); layout.addWidget(listing)
            existing = {(i.catalog_metadata.get('bookinator_link', {}).get('root'), i.catalog_metadata.get('bookinator_link', {}).get('uuid'))
                        for i in self.owner.library.items}
            for record in records:
                item = QListWidgetItem(record['title']); item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked); listing.addItem(item)
                if (str(Path(root).resolve()), record['id']) in existing: item.setFlags(Qt.ItemFlag.NoItemFlags)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
            if dialog.exec() != QDialog.DialogCode.Accepted: return
            count = 0
            try:
                for index, record in enumerate(records):
                    if listing.item(index).checkState() != Qt.CheckState.Checked: continue
                    fields = import_fields(record)
                    fields['catalog_metadata']['bookinator_link'] = dict(root=str(Path(root).resolve()), uuid=record['id'])
                    self.owner.store.add_item(fields, states={'needs_review': bool(missing_fields(record))}); count += 1
            finally:
                self.owner.reload(); self.status.setText(f'{count} Bookinator link(s) created.')
        except Exception as exc: self.status.setText(str(exc))

    def save_connection(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save Writer connection', 'paperinator-connection.json', 'JSON (*.json)')
        if path:
            try:
                Path(path).write_text(json.dumps(connection(self.owner), indent=2), encoding='utf-8')
                self.status.setText('Connection saved. In Writer, use Paperinator → Connect library and select this file.')
            except Exception as exc: self.status.setText(str(exc))

    def extension(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Build LibreOffice extension', 'paperinator.oxt', 'LibreOffice extension (*.oxt)')
        if path:
            try:
                build_extension(path)
                self.status.setText('Extension built for this installation. Install it through LibreOffice Tools → Extensions, then restart LibreOffice.')
            except Exception as exc: self.status.setText(str(exc))
