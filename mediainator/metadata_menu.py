"""Common Tools entry reuses module draft editors and their close/save safeguards."""
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMessageBox


def install_metadata_action(panel, module_id, menu):
    methods={'movieinator':'edit_movie','musicinator':'edit_album','paperinator':'edit_item',
             'coininator':'edit_item','stampinator':'edit_item',
             'gameinator':'edit_item','pictureinator':'edit_item','recipeinator':'edit_item',
             'currencyinator':'edit_item'}
    if module_id=='documentinator':
        menu.addAction(panel.metadata_action);return
    if module_id in ('videoinator','organizeinator'):
        action=menu.addAction('Metadata editor… (awaiting your input)')
        action.setEnabled(False)
        action.setToolTip('Awaiting the module metadata guide and editing requirements from you.')
        return
    if module_id not in methods:return
    if not hasattr(panel,'metadata_action'):
        panel.metadata_action=QAction('Metadata editor…',panel)
        def open_editor():
            current=panel.current()
            if current is None or getattr(current,'trashed',False):
                QMessageBox.information(panel,'Metadata editor','Select an active catalog item to edit its metadata.')
                return
            getattr(panel,methods[module_id])()
        panel.metadata_action.triggered.connect(open_editor)
    menu.addAction(panel.metadata_action)
    panel.metadata_action.setEnabled(panel.store is not None)
