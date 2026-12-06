# -*- coding: utf-8 -*-
"""
MyCAD Feature Tree / Scene Hierarchy Widget
"""

from __future__ import annotations
from PySide6 import QtCore, QtGui, QtWidgets
try:
    from ..core.document import CADDocument
    from ..commands.command_manager import CommandManager
    from ..commands.primitive_commands import DeleteObjectCommand
except (ImportError, ValueError):
    from core.document import CADDocument
    from commands.command_manager import CommandManager
    from commands.primitive_commands import DeleteObjectCommand


class FeatureTreeWidget(QtWidgets.QWidget):
    """Dockable panel showing hierarchical CAD model objects."""

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.cmd_mgr = cmd_mgr

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Header filter/status
        self.header_label = QtWidgets.QLabel("Model Hierarchy")
        self.header_label.setStyleSheet("font-weight: bold; color: #BBB; padding: 2px;")
        layout.addWidget(self.header_label)

        # Tree Widget
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Object Name", "Type"])
        self.tree.setColumnWidth(0, 160)
        self.tree.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection_changed)
        self.tree.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree)

        # Document listeners
        self._updating_tree = False
        self.doc.add_listener(
            on_doc_changed=self.refresh_tree,
            on_selection_changed=self._sync_selection_from_doc
        )
        self.refresh_tree()

    def set_document(self, doc: CADDocument, cmd_mgr: CommandManager):
        """Switches active CADDocument and CommandManager when changing drawing tabs."""
        self.doc = doc
        self.cmd_mgr = cmd_mgr
        self.doc.add_listener(
            on_doc_changed=self.refresh_tree,
            on_selection_changed=self._sync_selection_from_doc
        )
        self.refresh_tree()

    def refresh_tree(self):
        """Re-populates tree from document objects with high performance."""
        if self._updating_tree:
            return
        self._updating_tree = True
        self.tree.setUpdatesEnabled(False)
        self.tree.clear()

        objects = self.doc.get_all_objects()
        self.header_label.setText(f"Model Hierarchy ({len(objects)} parts)")

        top_items = []

        if len(objects) > 200:
            # High-performance Layer grouping for large drawings (prevents UI freeze)
            layer_counts: dict[str, int] = {}
            for obj in objects:
                layer_counts[obj.layer] = layer_counts.get(obj.layer, 0) + 1

            for layer_name, layer in self.doc.layers.items():
                cnt = layer_counts.get(layer_name, 0)
                item = QtWidgets.QTreeWidgetItem([f"Layer: {layer_name} ({cnt})", "layer"])
                item.setData(0, QtCore.Qt.ItemDataRole.UserRole, f"layer:{layer_name}")
                item.setCheckState(0, QtCore.Qt.CheckState.Checked if (layer.is_on and not layer.is_frozen) else QtCore.Qt.CheckState.Unchecked)
                # Visual swatch
                r, g, b, _ = layer.color
                pix = QtGui.QPixmap(12, 12)
                pix.fill(QtGui.QColor(int(r * 255), int(g * 255), int(b * 255)))
                item.setIcon(0, QtGui.QIcon(pix))
                top_items.append(item)
        else:
            for obj in objects:
                item = QtWidgets.QTreeWidgetItem([obj.name, obj.kind])
                item.setData(0, QtCore.Qt.ItemDataRole.UserRole, obj.obj_id)
                item.setCheckState(0, QtCore.Qt.CheckState.Checked if obj.visible else QtCore.Qt.CheckState.Unchecked)
                if obj.selected:
                    item.setSelected(True)
                top_items.append(item)

        self.tree.addTopLevelItems(top_items)
        self.tree.setUpdatesEnabled(True)
        self._updating_tree = False

    def _on_item_changed(self, item: QtWidgets.QTreeWidgetItem, column: int):
        if self._updating_tree or column != 0:
            return
        data = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        is_checked = (item.checkState(0) == QtCore.Qt.CheckState.Checked)

        if isinstance(data, str) and data.startswith("layer:"):
            layer_name = data[6:]
            self.doc.set_layer_visibility(layer_name, is_checked)
        elif isinstance(data, int):
            obj = self.doc.get_object(data)
            if obj and obj.visible != is_checked:
                obj.visible = is_checked
                self.doc.notify_doc_changed()

    def _on_tree_selection_changed(self):
        if self._updating_tree:
            return
        selected_items = self.tree.selectedItems()
        if selected_items:
            obj_id = selected_items[0].data(0, QtCore.Qt.ItemDataRole.UserRole)
            self.doc.select_object(obj_id)
        else:
            self.doc.select_object(None)

    def _sync_selection_from_doc(self):
        if self._updating_tree:
            return
        count = self.tree.topLevelItemCount()
        if count > 200:
            # High entity count: skip synchronous widget traversal to keep selection instant
            return
        self._updating_tree = True
        try:
            self.tree.clearSelection()
            selected_ids = set(self.doc._selected_ids)
            for i in range(count):
                item = self.tree.topLevelItem(i)
                obj_id = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
                if obj_id in selected_ids:
                    item.setSelected(True)
        finally:
            self._updating_tree = False

    def _show_context_menu(self, pos: QtCore.QPoint):
        item = self.tree.itemAt(pos)
        if not item:
            return
        obj_id = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        menu = QtWidgets.QMenu(self)

        act_del = menu.addAction("Delete")
        chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if chosen == act_del:
            self.cmd_mgr.execute(DeleteObjectCommand(self.doc, obj_id))
