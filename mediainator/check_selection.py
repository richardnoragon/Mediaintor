"""Catalog checkbox selection shared by grid and list views."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout,QLabel,QPushButton

COLLECTIONS={'coininator','currencyinator','gameinator','pictureinator','recipeinator','stampinator'}


def install(panel,layout):
    panel.checked_ids=set()
    row=QHBoxLayout();panel.selection_count=QLabel('0 selected');row.addWidget(panel.selection_count)
    for label,callback in [('Select all search results',lambda:select_visible(panel)),('Clear selection',lambda:clear(panel))]:
        button=QPushButton(label);button.clicked.connect(callback);row.addWidget(button)
    layout.addLayout(row)


def select_visible(panel):
    panel.checked_ids.update(item.id for item in panel.visible);refresh(panel)


def clear(panel):
    panel.checked_ids.clear();refresh(panel)


def prune(panel,items):
    panel.checked_ids.intersection_update(item.id for item in items)
    panel.selection_count.setText(f'{len(panel.checked_ids)} selected')


def refresh(panel):
    previous=panel.rendering;panel.rendering=True
    for view in (panel.grid,panel.table):
        if hasattr(view.model(),'refresh_checks'):view.model().refresh_checks()
        else:
            for row,item in enumerate(panel.visible):
                cell=view.item(row) if view is panel.grid else view.item(row,0)
                if cell:cell.setCheckState(Qt.CheckState.Checked if item.id in panel.checked_ids else Qt.CheckState.Unchecked)
    panel.selection_count.setText(f'{len(panel.checked_ids)} selected')
    panel.rendering=previous
    if hasattr(panel,"item_actions"):panel.item_actions.update()


def item_changed(panel,item):
    if panel.rendering:return
    key=item.data(Qt.ItemDataRole.UserRole)
    if not key:return
    (panel.checked_ids.add if item.checkState()==Qt.CheckState.Checked else panel.checked_ids.discard)(key)
    refresh(panel)


class CheckableModel:
    def flags(self,index):
        flags=super().flags(index)
        if index.isValid() and index.column()==0:flags|=Qt.ItemFlag.ItemIsUserCheckable
        return flags

    def setData(self,index,value,role=Qt.ItemDataRole.EditRole):
        if role!=Qt.ItemDataRole.CheckStateRole or not index.isValid() or index.column()!=0:return False
        key=self.data(index,Qt.ItemDataRole.UserRole)
        if not key:return False
        checked=value==Qt.CheckState.Checked or value==Qt.CheckState.Checked.value
        (self.owner.checked_ids.add if checked else self.owner.checked_ids.discard)(key)
        refresh(self.owner);return True

    def refresh_checks(self):
        if self.rowCount():self.dataChanged.emit(self.index(0,0),self.index(self.rowCount()-1,0),[Qt.ItemDataRole.CheckStateRole])
