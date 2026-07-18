"""A small reusable searchable list picker.

QInputDialog.getItem (used by the old Load Team dialog) is a single combo box with
no search box — fine for a handful of saved teams, but becomes unwieldy once a
coach has saved dozens of them (see update-checklist.md Phase 10). This is
generic enough to reuse anywhere else a "pick one from a growing list" dialog is
needed, not just for team loading.
"""

from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QListWidget, QDialogButtonBox


class SearchableListDialog(QDialog):
    def __init__(self, title: str, items: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(320, 400)
        self._all_items = list(items)

        layout = QVBoxLayout(self)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.textChanged.connect(self._filter)
        layout.addWidget(self.search_box)

        self.list_widget = QListWidget()
        self.list_widget.addItems(self._all_items)
        self.list_widget.itemDoubleClicked.connect(self.accept)
        layout.addWidget(self.list_widget)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if self._all_items:
            self.list_widget.setCurrentRow(0)

        self.search_box.setFocus()

    def _filter(self, text: str):
        text = text.lower()
        self.list_widget.clear()
        self.list_widget.addItems([item for item in self._all_items if text in item.lower()])
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def selected_item(self):
        current = self.list_widget.currentItem()
        return current.text() if current else None

    @staticmethod
    def get_item(parent, title: str, items: list):
        """Convenience wrapper matching QInputDialog.getItem's (value, ok) return shape."""
        dialog = SearchableListDialog(title, items, parent)
        if dialog.exec() == QDialog.Accepted:
            selected = dialog.selected_item()
            return selected, selected is not None
        return None, False
