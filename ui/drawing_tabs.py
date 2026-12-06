# -*- coding: utf-8 -*-
"""
MyCAD Drawing Tabs Widget (AutoCAD Multi-Document Drawing Architecture)
Renders the top AutoCAD drawing document tabs bar:
[ Drawing1.dwg ✕ ]  [ Drawing2.dwg ✕ ]  [ + ]
"""

from __future__ import annotations
from PySide6 import QtCore, QtGui, QtWidgets


class DrawingTabBar(QtWidgets.QWidget):
    """AutoCAD-style top drawing tab bar managing multiple open .dwg documents."""

    current_changed = QtCore.Signal(int)
    close_requested = QtCore.Signal(int)
    new_drawing_requested = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc_count = 0

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 0)
        layout.setSpacing(4)

        self.tab_bar = QtWidgets.QTabBar(self)
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.setStyleSheet("""
            QTabBar::tab {
                background-color: #1A1D22;
                color: #8C99A8;
                border: 1px solid #282C34;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding: 5px 14px;
                margin-right: 2px;
                font-family: 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 500;
            }
            QTabBar::tab:hover {
                background-color: #23272F;
                color: #CBD5E1;
            }
            QTabBar::tab:selected {
                background-color: #282C34;
                color: #38BDF8;
                border-top: 2px solid #0098FF;
                font-weight: bold;
            }
            QTabBar::close-button {
                subcontrol-position: right;
            }
        """)

        self.tab_bar.currentChanged.connect(self.current_changed.emit)
        self.tab_bar.tabCloseRequested.connect(self.close_requested.emit)
        layout.addWidget(self.tab_bar)

        # Plus button to add document
        self.btn_new = QtWidgets.QToolButton(self)
        self.btn_new.setText("+")
        self.btn_new.setToolTip("New Drawing (AutoCAD QNEW / Ctrl+N)")
        self.btn_new.setStyleSheet("""
            QToolButton {
                background-color: #20242A;
                color: #94A3B8;
                border: 1px solid #333842;
                border-radius: 3px;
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
        self.btn_new.clicked.connect(self.new_drawing_requested.emit)
        layout.addWidget(self.btn_new)

        layout.addStretch()
        self.setStyleSheet("background-color: #16181D; border-bottom: 1px solid #22262E;")

    def add_drawing_tab(self, name: str) -> int:
        idx = self.tab_bar.addTab(name)
        self._attach_close_button(idx)
        self.tab_bar.setCurrentIndex(idx)
        return idx

    def _attach_close_button(self, idx: int):
        btn = QtWidgets.QToolButton(self.tab_bar)
        btn.setText("×")
        btn.setToolTip("Close Drawing (Ctrl+W)")
        btn.setFixedSize(16, 16)
        btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet("""
            QToolButton {
                background: transparent;
                color: #94A3B8;
                border: none;
                font-size: 14px;
                font-weight: bold;
                padding-bottom: 2px;
                margin-left: 6px;
                border-radius: 3px;
            }
            QToolButton:hover {
                background-color: #E81123;
                color: #FFFFFF;
            }
        """)
        btn.clicked.connect(lambda checked=False, b=btn: self._on_close_clicked(b))
        self.tab_bar.setTabButton(idx, QtWidgets.QTabBar.ButtonPosition.RightSide, btn)

    def _on_close_clicked(self, clicked_btn):
        for i in range(self.tab_bar.count()):
            if self.tab_bar.tabButton(i, QtWidgets.QTabBar.ButtonPosition.RightSide) == clicked_btn:
                self.close_requested.emit(i)
                break

    def remove_drawing_tab(self, idx: int):
        self.tab_bar.removeTab(idx)

    def current_index(self) -> int:
        return self.tab_bar.currentIndex()

    def set_current_index(self, idx: int):
        self.tab_bar.setCurrentIndex(idx)

    def count(self) -> int:
        return self.tab_bar.count()
