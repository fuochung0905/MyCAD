# -*- coding: utf-8 -*-
"""
MyCAD Multi-Viewport Container (AutoCAD VPORTS Architecture)
Manages tiling layouts of multiple synchronized CAD viewports:
- Single Viewport
- Two: Vertical (Left / Right split)
- Two: Horizontal (Top / Bottom split)
- Four: Equal (Top, Front, Right, SE Isometric 2x2 grid)

All viewports share the same CADDocument, with individual cameras and active highlight border.
"""

from __future__ import annotations
from typing import TYPE_CHECKING
from PySide6 import QtCore, QtGui, QtWidgets
from ui.viewport import CADViewport

if TYPE_CHECKING:
    from core.document import CADDocument


class ViewportFrame(QtWidgets.QFrame):
    """Container frame wrapping a CADViewport with an AutoCAD active focus border."""

    activated = QtCore.Signal(object)  # Emits self

    def __init__(self, viewport: CADViewport, parent=None):
        super().__init__(parent)
        self.viewport = viewport
        self.is_active = False

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        layout.addWidget(viewport)

        self._update_border()

    def set_active(self, active: bool):
        self.is_active = active
        self._update_border()

    def _update_border(self):
        if self.is_active:
            # AutoCAD Active Viewport Highlight (Cyan/Blue border)
            self.setStyleSheet("ViewportFrame { border: 2px solid #0098FF; border-radius: 2px; }")
        else:
            # Inactive Viewport Border (Subtle dark separator)
            self.setStyleSheet("ViewportFrame { border: 1px solid #2B3038; border-radius: 2px; }")

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        self.activated.emit(self)
        super().mousePressEvent(event)


class CADViewportContainer(QtWidgets.QWidget):
    """
    Manages tiled viewports sharing a single CADDocument.
    Supports Single, Two: Vertical, Two: Horizontal, and Four: Equal layout configs.
    """

    active_viewport_changed = QtCore.Signal(CADViewport)
    layout_changed = QtCore.Signal(str)

    def __init__(self, doc: CADDocument, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.current_layout = "single"

        # Create up to 4 Viewports with wrappers
        self.viewports: list[CADViewport] = []
        self.frames: list[ViewportFrame] = []

        for i in range(4):
            vp = CADViewport(self.doc, self)
            frame = ViewportFrame(vp, self)
            frame.activated.connect(self._on_frame_activated)
            self.viewports.append(vp)
            self.frames.append(frame)

        self.active_index = 0
        self.frames[0].set_active(True)

        # Wire In-Canvas [-] menu to container layout switching
        for vp in self.viewports:
            self._setup_incanvas_vports_menu(vp)

        # Main Layout container
        self.main_layout = QtWidgets.QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Reusable Splitters
        self.splitter_h1 = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.splitter_h2 = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.splitter_v = QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical)

        # Apply default "single" layout
        self.set_layout("single")

    @property
    def active_viewport(self) -> CADViewport:
        """Returns currently active CADViewport."""
        return self.viewports[self.active_index]

    def _setup_incanvas_vports_menu(self, vp: CADViewport):
        """Adds AutoCAD VPORTS configuration options to in-canvas [-] menu."""
        if not hasattr(vp, "incanvas_menu") or not hasattr(vp.incanvas_menu, "btn_cfg"):
            return

        menu = vp.incanvas_menu.btn_cfg.menu()
        if not menu:
            menu = QtWidgets.QMenu(vp.incanvas_menu.btn_cfg)
            vp.incanvas_menu.btn_cfg.setMenu(menu)

        menu.clear()

        # Viewport Configurations
        act_single = menu.addAction("Single Viewport", lambda: self.set_layout("single"))
        act_two_v = menu.addAction("Two: Vertical", lambda: self.set_layout("two_vertical"))
        act_two_h = menu.addAction("Two: Horizontal", lambda: self.set_layout("two_horizontal"))
        act_four = menu.addAction("Four: Equal", lambda: self.set_layout("four_equal"))

        act_group = QtGui.QActionGroup(menu)
        for act in (act_single, act_two_v, act_two_h, act_four):
            act.setCheckable(True)
            act_group.addAction(act)

        if self.current_layout == "single":
            act_single.setChecked(True)
        elif self.current_layout == "two_vertical":
            act_two_v.setChecked(True)
        elif self.current_layout == "two_horizontal":
            act_two_h.setChecked(True)
        elif self.current_layout == "four_equal":
            act_four.setChecked(True)

        menu.addSeparator()
        menu.addAction("Zoom Extents (Fit All)", vp.frame_all)
        menu.addAction("Reset View (SE Isometric)", lambda: vp.set_named_view("isometric"))

    def _on_frame_activated(self, frame: ViewportFrame):
        """Switches active viewport on user click."""
        idx = self.frames.index(frame)
        self.set_active_viewport_index(idx)

    def set_active_viewport_index(self, idx: int):
        if 0 <= idx < len(self.frames):
            self.active_index = idx
            for i, f in enumerate(self.frames):
                f.set_active(i == idx)
            self.active_viewport_changed.emit(self.active_viewport)

    def set_layout(self, layout_name: str):
        """
        Switches between AutoCAD VPORTS tiling configurations:
        - "single": 1 Viewport
        - "two_vertical": 2 Viewports side-by-side
        - "two_horizontal": 2 Viewports stacked
        - "four_equal": 4 Viewports (Top, Front, Right, SE Iso)
        """
        aliases = {
            "1": "single", "single": "single", "s": "single",
            "2v": "two_vertical", "two_vertical": "two_vertical", "2 vertical": "two_vertical", "2_vertical": "two_vertical", "v": "two_vertical",
            "2h": "two_horizontal", "two_horizontal": "two_horizontal", "2 horizontal": "two_horizontal", "2_horizontal": "two_horizontal", "h": "two_horizontal",
            "4": "four_equal", "four_equal": "four_equal", "4 equal": "four_equal", "four": "four_equal",
        }
        layout_name = aliases.get(str(layout_name).lower().strip(), str(layout_name).lower().strip())
        self.current_layout = layout_name

        # Clear main layout
        while self.main_layout.count() > 0:
            item = self.main_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)

        # Clear splitters
        for s in (self.splitter_h1, self.splitter_h2, self.splitter_v):
            while s.count() > 0:
                s.widget(0).setParent(None)

        for f in self.frames:
            f.hide()

        if layout_name == "single":
            active_frame = self.frames[self.active_index]
            active_frame.show()
            self.main_layout.addWidget(active_frame)

        elif layout_name == "two_vertical":
            # Left (active/top) and Right (SE Iso)
            self.frames[0].show()
            self.frames[1].show()
            self.splitter_h1.setOrientation(QtCore.Qt.Orientation.Horizontal)
            self.splitter_h1.addWidget(self.frames[0])
            self.splitter_h1.addWidget(self.frames[1])
            self.splitter_h1.setSizes([self.width() // 2, self.width() // 2])
            self.main_layout.addWidget(self.splitter_h1)

            # Standard views
            self.viewports[0].set_named_view("top")
            self.viewports[1].set_named_view("isometric")

        elif layout_name == "two_horizontal":
            # Top and Bottom
            self.frames[0].show()
            self.frames[1].show()
            self.splitter_v.setOrientation(QtCore.Qt.Orientation.Vertical)
            self.splitter_v.addWidget(self.frames[0])
            self.splitter_v.addWidget(self.frames[1])
            self.splitter_v.setSizes([self.height() // 2, self.height() // 2])
            self.main_layout.addWidget(self.splitter_v)

            # Standard views
            self.viewports[0].set_named_view("top")
            self.viewports[1].set_named_view("front")

        elif layout_name == "four_equal":
            # 2x2 Grid:
            # Top row: VP0 (Top), VP3 (SE Isometric)
            # Bottom row: VP1 (Front), VP2 (Right)
            for f in self.frames:
                f.show()

            self.splitter_h1.setOrientation(QtCore.Qt.Orientation.Horizontal)
            self.splitter_h1.addWidget(self.frames[0])  # Top-Left: Top
            self.splitter_h1.addWidget(self.frames[3])  # Top-Right: SE Iso

            self.splitter_h2.setOrientation(QtCore.Qt.Orientation.Horizontal)
            self.splitter_h2.addWidget(self.frames[1])  # Bottom-Left: Front
            self.splitter_h2.addWidget(self.frames[2])  # Bottom-Right: Right

            self.splitter_v.setOrientation(QtCore.Qt.Orientation.Vertical)
            self.splitter_v.addWidget(self.splitter_h1)
            self.splitter_v.addWidget(self.splitter_h2)

            w_half = max(100, self.width() // 2)
            h_half = max(100, self.height() // 2)
            self.splitter_h1.setSizes([w_half, w_half])
            self.splitter_h2.setSizes([w_half, w_half])
            self.splitter_v.setSizes([h_half, h_half])

            self.main_layout.addWidget(self.splitter_v)

            # Standard AutoCAD 4-view setup
            self.viewports[0].set_named_view("top")
            self.viewports[1].set_named_view("front")
            self.viewports[2].set_named_view("right")
            self.viewports[3].set_named_view("isometric")

        # Update in-canvas menus
        for vp in self.viewports:
            self._setup_incanvas_vports_menu(vp)

        self.layout_changed.emit(layout_name)

    def frame_all(self):
        """Fits camera to view all objects across all viewports."""
        for vp in self.viewports:
            vp.frame_all()
