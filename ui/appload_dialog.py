# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD-Style APPLOAD / NETLOAD Dialog
Allows users to browse and dynamically load plugins at runtime.
"""

from __future__ import annotations
import os
from PySide6 import QtCore, QtGui, QtWidgets
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.plugin_manager import PluginManager


class ApploadDialog(QtWidgets.QDialog):
    """AutoCAD-like Load/Unload Applications Dialog."""

    def __init__(self, plugin_mgr: PluginManager, parent=None):
        super().__init__(parent)
        self.plugin_mgr = plugin_mgr
        self.setWindowTitle("Load/Unload Applications (APPLOAD / NETLOAD)")
        self.resize(580, 400)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(8)

        # Tab widget or group
        group = QtWidgets.QGroupBox("Loaded Applications")
        grp_layout = QtWidgets.QVBoxLayout(group)

        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Plugin Name", "Version", "Author", "File Path"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        grp_layout.addWidget(self.table)
        layout.addWidget(group)

        # File selection row
        file_row = QtWidgets.QHBoxLayout()
        self.edit_path = QtWidgets.QLineEdit()
        self.edit_path.setPlaceholderText("Select a Python CAD plugin (*.py)...")
        file_row.addWidget(self.edit_path)

        btn_browse = QtWidgets.QPushButton("Browse...")
        btn_browse.clicked.connect(self._on_browse)
        file_row.addWidget(btn_browse)
        layout.addLayout(file_row)

        # Buttons row
        btn_row = QtWidgets.QHBoxLayout()
        self.lbl_status = QtWidgets.QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #4EC9B0;")
        btn_row.addWidget(self.lbl_status)
        btn_row.addStretch()

        self.btn_load = QtWidgets.QPushButton("Load")
        self.btn_load.setStyleSheet("font-weight: bold; background-color: #007ACC; color: white; padding: 5px 15px;")
        self.btn_load.clicked.connect(self._on_load)
        btn_row.addWidget(self.btn_load)

        btn_close = QtWidgets.QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)

        layout.addLayout(btn_row)

        self.refresh_table()

    def refresh_table(self):
        plugins = list(self.plugin_mgr.loaded_plugins.values())
        self.table.setRowCount(len(plugins))
        for r, info in enumerate(plugins):
            self.table.setItem(r, 0, QtWidgets.QTableWidgetItem(info.name))
            self.table.setItem(r, 1, QtWidgets.QTableWidgetItem(info.version))
            self.table.setItem(r, 2, QtWidgets.QTableWidgetItem(info.author))
            self.table.setItem(r, 3, QtWidgets.QTableWidgetItem(info.filepath))

    def _on_browse(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select CAD Plugin (APPLOAD / NETLOAD)",
            os.path.join(os.path.dirname(__file__), "..", "plugins"),
            "CAD Plugins (*.py *.dll);;Python Scripts (*.py);;All Files (*.*)"
        )
        if path:
            self.edit_path.setText(path)

    def _on_load(self):
        path = self.edit_path.text().strip()
        if not path:
            self.lbl_status.setText("Please select a file first.")
            return

        ok, msg = self.plugin_mgr.load_plugin(path)
        if ok:
            self.lbl_status.setStyleSheet("color: #4EC9B0;")
            self.lbl_status.setText(msg)
            self.refresh_table()
        else:
            self.lbl_status.setStyleSheet("color: #F44747;")
            self.lbl_status.setText(msg)
