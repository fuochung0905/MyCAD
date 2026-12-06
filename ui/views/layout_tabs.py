# -*- coding: utf-8 -*-
"""
MyCAD Bottom Space Tabs Widget (AutoCAD Model / Layout Space Architecture)
Switches between 3D Infinite Model Space and Paper Space Layouts:
[ ▦ Model ]  [ 📄 Layout1 ]  [ 📄 Layout2 ]  [ + ]
"""

from __future__ import annotations
from typing import TYPE_CHECKING
from PySide6 import QtCore, QtGui, QtWidgets

if TYPE_CHECKING:
    pass


class SpaceTabBar(QtWidgets.QWidget):
    """AutoCAD-style bottom tab bar switching between Model and Paper space layouts."""

    space_changed = QtCore.Signal(str, bool)  # (name, is_paper_space)
    new_layout_requested = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_space = "Model"

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(2)

        self.btn_group = QtWidgets.QButtonGroup(self)
        self.btn_group.setExclusive(True)

        self.btn_model = QtWidgets.QPushButton("  ▦  Model  ")
        self.btn_model.setCheckable(True)
        self.btn_model.setChecked(True)
        self._style_tab_btn(self.btn_model, is_model=True)
        self.btn_model.clicked.connect(lambda: self._select_space("Model", False))
        self.btn_group.addButton(self.btn_model)
        layout.addWidget(self.btn_model)

        # Plus button to add layout
        self.btn_add = QtWidgets.QToolButton(self)
        self.btn_add.setText("+")
        self.btn_add.setToolTip("Create New Layout (AutoCAD NEWLAYOUT)")
        self.btn_add.setStyleSheet("""
            QToolButton {
                background-color: #20242A;
                color: #A0AEC0;
                border: 1px solid #333842;
                border-radius: 2px;
                padding: 3px 8px;
                font-weight: bold;
                font-size: 13px;
            }
            QToolButton:hover {
                background-color: #007ACC;
                color: #FFFFFF;
                border-color: #007ACC;
            }
        """)
        self.btn_add.clicked.connect(self._on_add_layout)
        layout.addWidget(self.btn_add)

        self.layout_buttons: list[QtWidgets.QPushButton] = []
        self._add_layout_btn("Layout1")
        self._add_layout_btn("Layout2")

        layout.addStretch()

        self.setStyleSheet("background-color: #16181C; border-top: 1px solid #282C34;")

    def _style_tab_btn(self, btn: QtWidgets.QPushButton, is_model: bool = False):
        btn.setStyleSheet("""
            QPushButton {
                background-color: #20242A;
                color: #94A3B8;
                border: 1px solid #333842;
                border-bottom: none;
                border-top-left-radius: 3px;
                border-top-right-radius: 3px;
                padding: 4px 12px;
                font-family: 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #282E37;
                color: #E2E8F0;
            }
            QPushButton:checked {
                background-color: #2D333D;
                color: #38BDF8;
                border-top: 2px solid #0098FF;
                border-color: #0098FF #333842 #2D333D #333842;
            }
        """)

    def _add_layout_btn(self, name: str) -> QtWidgets.QPushButton:
        btn = QtWidgets.QPushButton(f"  📄  {name}  ")
        btn.setCheckable(True)
        self._style_tab_btn(btn)
        btn.clicked.connect(lambda: self._select_space(name, True))
        self.btn_group.addButton(btn)

        # Insert before the add button
        layout: QtWidgets.QHBoxLayout = self.layout()  # type: ignore
        idx = layout.indexOf(self.btn_add)
        layout.insertWidget(idx, btn)
        self.layout_buttons.append(btn)
        return btn

    def _select_space(self, name: str, is_paper: bool):
        self.current_space = name
        self.space_changed.emit(name, is_paper)

    def _on_add_layout(self):
        new_name = f"Layout{len(self.layout_buttons) + 1}"
        btn = self._add_layout_btn(new_name)
        btn.setChecked(True)
        self._select_space(new_name, True)
        self.new_layout_requested.emit()
