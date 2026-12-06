# -*- coding: utf-8 -*-
"""
MyCAD Property Inspector Widget
Displays and modifies parameters of the currently selected CAD entity.
"""

from __future__ import annotations
from PySide6 import QtCore, QtGui, QtWidgets
try:
    from ..core.document import CADDocument
    from ..commands.command_manager import CommandManager
    from ..commands.modify_commands import TranslateCommand, ChangeColorCommand
except (ImportError, ValueError):
    from core.document import CADDocument
    from commands.command_manager import CommandManager
    from commands.modify_commands import TranslateCommand, ChangeColorCommand


class PropertyPanelWidget(QtWidgets.QWidget):
    """Dockable panel showing geometric properties and coordinates."""

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.cmd_mgr = cmd_mgr

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Title
        self.title_label = QtWidgets.QLabel("Properties")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #DDD;")
        layout.addWidget(self.title_label)

        # Form layout for properties
        form_frame = QtWidgets.QFrame()
        form_frame.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        self.form_layout = QtWidgets.QFormLayout(form_frame)
        self.form_layout.setContentsMargins(6, 6, 6, 6)
        self.form_layout.setSpacing(6)

        self.name_val = QtWidgets.QLabel("-")
        self.type_val = QtWidgets.QLabel("-")
        self.form_layout.addRow("Name:", self.name_val)
        self.form_layout.addRow("Type:", self.type_val)

        # Coordinates
        self.pos_x = QtWidgets.QDoubleSpinBox()
        self.pos_y = QtWidgets.QDoubleSpinBox()
        self.pos_z = QtWidgets.QDoubleSpinBox()
        for spin in (self.pos_x, self.pos_y, self.pos_z):
            spin.setRange(-9999.0, 9999.0)
            spin.setSingleStep(1.0)
            spin.setDecimals(2)

        self.form_layout.addRow("Pos X:", self.pos_x)
        self.form_layout.addRow("Pos Y:", self.pos_y)
        self.form_layout.addRow("Pos Z:", self.pos_z)

        # Apply position button
        self.btn_apply_pos = QtWidgets.QPushButton("Update Position")
        self.btn_apply_pos.clicked.connect(self._on_apply_position)
        self.form_layout.addRow("", self.btn_apply_pos)

        # Parameters label
        self.params_label = QtWidgets.QLabel("Parameters:")
        self.params_val = QtWidgets.QLabel("-")
        self.params_val.setWordWrap(True)
        self.form_layout.addRow(self.params_label, self.params_val)

        # Color button
        self.btn_color = QtWidgets.QPushButton("Change Color...")
        self.btn_color.clicked.connect(self._on_pick_color)
        self.form_layout.addRow("Color:", self.btn_color)

        layout.addWidget(form_frame)
        layout.addStretch()

        self._current_obj_id = None
        self.doc.add_listener(
            on_selection_changed=self.update_from_selection,
            on_doc_changed=self.update_from_selection
        )
        self.update_from_selection()

    def update_from_selection(self):
        selected = self.doc.get_selected_objects()
        if not selected:
            self._current_obj_id = None
            self.title_label.setText("Properties (No selection)")
            self.name_val.setText("-")
            self.type_val.setText("-")
            self.pos_x.setValue(0.0)
            self.pos_y.setValue(0.0)
            self.pos_z.setValue(0.0)
            self.params_val.setText("-")
            self.setEnabled(False)
            return

        self.setEnabled(True)
        obj = selected[0]
        self._current_obj_id = obj.obj_id
        self.title_label.setText(f"Properties: {obj.name}")
        self.name_val.setText(obj.name)
        self.type_val.setText(obj.kind)

        self.pos_x.blockSignals(True)
        self.pos_y.blockSignals(True)
        self.pos_z.blockSignals(True)
        self.pos_x.setValue(float(obj.position[0]))
        self.pos_y.setValue(float(obj.position[1]))
        self.pos_z.setValue(float(obj.position[2]))
        self.pos_x.blockSignals(False)
        self.pos_y.blockSignals(False)
        self.pos_z.blockSignals(False)

        # Format parameters text
        p_strs = [f"{k}: {v:g}" if isinstance(v, (int, float)) else f"{k}: {v}"
                  for k, v in obj.parameters.items()]
        self.params_val.setText(", ".join(p_strs) if p_strs else "None")

    def _on_apply_position(self):
        if not self._current_obj_id:
            return
        obj = self.doc.get_object(self._current_obj_id)
        if not obj:
            return
        target_pos = (self.pos_x.value(), self.pos_y.value(), self.pos_z.value())
        dx = target_pos[0] - float(obj.position[0])
        dy = target_pos[1] - float(obj.position[1])
        dz = target_pos[2] - float(obj.position[2])
        if abs(dx) > 1e-5 or abs(dy) > 1e-5 or abs(dz) > 1e-5:
            self.cmd_mgr.execute(TranslateCommand(self.doc, self._current_obj_id, dx, dy, dz))

    def _on_pick_color(self):
        if not self._current_obj_id:
            return
        obj = self.doc.get_object(self._current_obj_id)
        if not obj:
            return
        cur_qcolor = QtGui.QColor.fromRgbF(*obj.color[:3])
        chosen = QtWidgets.QColorDialog.getColor(cur_qcolor, self, "Select Object Color")
        if chosen.isValid():
            new_col = (chosen.redF(), chosen.greenF(), chosen.blueF(), 1.0)
            self.cmd_mgr.execute(ChangeColorCommand(self.doc, self._current_obj_id, new_col))
