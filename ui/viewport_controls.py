# -*- coding: utf-8 -*-
"""
MyCAD In-Canvas Viewport Controls & 3D UCS Icon
Implements AutoCAD's official in-canvas HUD controls:
- Top-Left: [ - ] [ View Name ] [ Visual Style ]
- Bottom-Left: 3D Coordinate System (UCS Triad with X, Y, Z arrows and WCS label)
"""

from __future__ import annotations
import math
from typing import TYPE_CHECKING
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

if TYPE_CHECKING:
    from ui.viewport import CADViewport


class InCanvasViewControls(QtWidgets.QWidget):
    """
    AutoCAD In-Canvas Viewport Controls pinned to the Top-Left corner:
    [ - ] [ SE Isometric ] [ Shaded with Edges ]
    """

    def __init__(self, viewport: CADViewport):
        super().__init__(viewport)
        self.viewport = viewport
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

        self._init_ui()
        self.adjustSize()

    def _init_ui(self):
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        btn_style = """
            QToolButton {
                background-color: rgba(30, 34, 40, 200);
                color: #A0C8F0;
                border: 1px solid rgba(65, 75, 90, 210);
                border-radius: 3px;
                padding: 4px 9px;
                font-family: 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: bold;
            }
            QToolButton:hover {
                background-color: rgba(0, 122, 204, 220);
                color: #FFFFFF;
                border-color: #007ACC;
            }
            QToolButton::menu-indicator {
                image: none;
            }
        """

        # 1. Viewport Config [ - ]
        self.btn_cfg = QtWidgets.QToolButton(self)
        self.btn_cfg.setText("[-]")
        self.btn_cfg.setStyleSheet(btn_style)
        self.btn_cfg.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_cfg.setMouseTracking(True)
        self.btn_cfg.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_cfg = QtWidgets.QMenu(self.btn_cfg)
        self.btn_cfg.setMenu(self.menu_cfg)
        self._build_cfg_menu()
        layout.addWidget(self.btn_cfg)

        # 2. 3D View Selection [ SE Isometric ]
        self.btn_view = QtWidgets.QToolButton(self)
        self.btn_view.setText("[ SE Isometric ]")
        self.btn_view.setStyleSheet(btn_style)
        self.btn_view.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_view.setMouseTracking(True)
        self.btn_view.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_view = QtWidgets.QMenu(self.btn_view)
        self.btn_view.setMenu(self.menu_view)
        self._build_view_menu()
        layout.addWidget(self.btn_view)

        # 3. Visual Style [ Shaded with Edges ]
        self.btn_style = QtWidgets.QToolButton(self)
        self.btn_style.setText("[ Shaded with Edges ]")
        self.btn_style.setStyleSheet(btn_style)
        self.btn_style.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_style.setMouseTracking(True)
        self.btn_style.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_style = QtWidgets.QMenu(self.btn_style)
        self.btn_style.setMenu(self.menu_style)
        self._build_style_menu()
        layout.addWidget(self.btn_style)

        # Ensure buttons have PointingHandCursor
        for b in (self.btn_cfg, self.btn_view, self.btn_style):
            b.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

    def enterEvent(self, event: QtGui.QEnterEvent):
        super().enterEvent(event)
        if hasattr(self, "viewport") and self.viewport:
            if self.viewport.mouse_screen_pos is not None:
                self.viewport.mouse_screen_pos = None
                self.viewport.update()
            self.viewport.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

    def leaveEvent(self, event: QtCore.QEvent):
        super().leaveEvent(event)
        if hasattr(self, "viewport") and self.viewport:
            self.viewport.setCursor(QtCore.Qt.CursorShape.BlankCursor)
            self.viewport.update()

    def _build_cfg_menu(self):
        self.menu_cfg.clear()
        self.menu_cfg.addAction("Single Viewport", lambda: self._set_container_layout("single"))
        self.menu_cfg.addAction("Two: Vertical", lambda: self._set_container_layout("two_vertical"))
        self.menu_cfg.addAction("Two: Horizontal", lambda: self._set_container_layout("two_horizontal"))
        self.menu_cfg.addAction("Four: Equal", lambda: self._set_container_layout("four_equal"))
        self.menu_cfg.addSeparator()
        self.menu_cfg.addAction("Zoom Extents (Fit All)", lambda: self.viewport.zoom_extents(animate=True))
        self.menu_cfg.addAction("Zoom Previous", lambda: self.viewport.zoom_previous())
        self.menu_cfg.addAction("Reset View (SE Isometric)", lambda: self._set_view("isometric", "[ SE Isometric ]"))

    def _build_view_menu(self):
        self.menu_view.clear()
        # Standard Orthographic Views
        self.menu_view.addAction("Top", lambda: self._set_view("top", "[ Top ]"))
        self.menu_view.addAction("Bottom", lambda: self._set_view("bottom", "[ Bottom ]"))
        self.menu_view.addAction("Left", lambda: self._set_view("left", "[ Left ]"))
        self.menu_view.addAction("Right", lambda: self._set_view("right", "[ Right ]"))
        self.menu_view.addAction("Front", lambda: self._set_view("front", "[ Front ]"))
        self.menu_view.addAction("Back", lambda: self._set_view("back", "[ Back ]"))
        self.menu_view.addSeparator()
        # Isometric Views
        self.menu_view.addAction("SW Isometric", lambda: self._set_view("sw_iso", "[ SW Isometric ]"))
        self.menu_view.addAction("SE Isometric", lambda: self._set_view("isometric", "[ SE Isometric ]"))
        self.menu_view.addAction("NE Isometric", lambda: self._set_view("ne_iso", "[ NE Isometric ]"))
        self.menu_view.addAction("NW Isometric", lambda: self._set_view("nw_iso", "[ NW Isometric ]"))
        self.menu_view.addSeparator()
        # Projection Mode (AutoCAD PERSPECTIVE)
        act_persp = self.menu_view.addAction("Perspective", lambda: self._set_perspective(True))
        act_ortho = self.menu_view.addAction("Parallel (Orthographic)", lambda: self._set_perspective(False))
        is_persp = getattr(self.viewport, "perspective", True)
        act_persp.setCheckable(True)
        act_ortho.setCheckable(True)
        act_persp.setChecked(is_persp)
        act_ortho.setChecked(not is_persp)
        self.menu_view.addSeparator()
        self.menu_view.addAction("Plan View (WCS)", lambda: self.viewport.plan_view("wcs"))
        self.menu_view.addAction("UCS: World (WCS)", lambda: self.viewport.set_active_ucs(None))
        self.menu_view.addAction("UCS: View (Align to Screen)", lambda: self.viewport.set_ucs_to_current_view())

        # Saved Named Views Submenu
        if hasattr(self.viewport, "named_views") and self.viewport.named_views:
            sub_named = self.menu_view.addMenu("Saved Views")
            for nv_name in self.viewport.named_views.keys():
                sub_named.addAction(nv_name, lambda n=nv_name: self.viewport.restore_named_view(n))

    def _build_style_menu(self):
        self.menu_style.clear()
        styles = [
            ("2D Wireframe", "2d_wireframe"),
            ("3D Wireframe", "wireframe"),
            ("3D Hidden", "hidden"),
            ("Conceptual", "conceptual"),
            ("Shaded", "shaded"),
            ("Shaded with Edges", "shaded_edges"),
            ("Shades of Gray", "shades_of_gray"),
            ("Sketchy", "sketchy"),
            ("X-Ray", "xray"),
            ("Realistic", "realistic"),
        ]
        curr_style = getattr(self.viewport, "visual_style", "shaded_edges").lower()
        for label, style_id in styles:
            act = self.menu_style.addAction(label, lambda s=style_id, l=label: self._set_style(s, f"[ {l} ]"))
            act.setCheckable(True)
            if curr_style == style_id or (curr_style in ("shade", "shaded") and style_id == "shaded"):
                act.setChecked(True)

    def _set_container_layout(self, layout_name: str):
        main_win = self.window()
        container = getattr(main_win, "viewport_container", None)
        if container and hasattr(container, "set_layout"):
            container.set_layout(layout_name)

    def _set_perspective(self, is_perspective: bool):
        self.viewport.perspective = is_perspective
        self.viewport.update()
        self._build_view_menu()

    def sync_style_name(self):
        """Updates the active visual style button text to match current style."""
        style_labels = {
            "2d_wireframe": "[ 2D Wireframe ]",
            "wireframe": "[ 3D Wireframe ]",
            "hidden": "[ 3D Hidden ]",
            "conceptual": "[ Conceptual ]",
            "shaded": "[ Shaded ]",
            "shaded_edges": "[ Shaded with Edges ]",
            "shades_of_gray": "[ Shades of Gray ]",
            "sketchy": "[ Sketchy ]",
            "xray": "[ X-Ray ]",
            "realistic": "[ Realistic ]",
        }
        lbl = style_labels.get(self.viewport.visual_style.lower(), f"[ {self.viewport.visual_style.capitalize()} ]")
        self.btn_style.setText(lbl)
        self._build_style_menu()
        self.adjustSize()

    def _set_view(self, view_id: str, label: str):
        self.btn_view.setText(label)
        self.adjustSize()
        self.viewport.set_named_view(view_id, zoom_extents=True)
        if hasattr(self.viewport, "viewcube"):
            self.viewport.viewcube.update()
        if hasattr(self.viewport, "ucs_icon"):
            self.viewport.ucs_icon.update()

    def _set_style(self, style_id: str, label: str):
        self.btn_style.setText(label)
        self.adjustSize()
        self.viewport.visual_style = style_id
        self.viewport.update()

    def sync_view_name(self):
        """Updates the active view label based on current camera angles."""
        az = self.viewport.azimuth % 360.0
        el = self.viewport.elevation
        tol = 3.0

        if abs(el - 89.9) <= tol or abs(el - 90.0) <= tol:
            name = "[ Top ]"
        elif abs(el - (-89.9)) <= tol or abs(el - (-90.0)) <= tol:
            name = "[ Bottom ]"
        elif abs(el) <= tol:
            if abs(az - 0.0) <= tol or abs(az - 360.0) <= tol:
                name = "[ Front ]"
            elif abs(az - 180.0) <= tol:
                name = "[ Back ]"
            elif abs(az - 90.0) <= tol:
                name = "[ Right ]"
            elif abs(az - 270.0) <= tol:
                name = "[ Left ]"
            else:
                name = "[ Custom ]"
        elif abs(el - 30.0) <= tol or abs(el - 35.264) <= 4.0:
            if abs(az - 45.0) <= tol:
                name = "[ SE Isometric ]"
            elif abs(az - 315.0) <= tol or abs(az - (-45.0)) <= tol:
                name = "[ SW Isometric ]"
            elif abs(az - 135.0) <= tol:
                name = "[ NE Isometric ]"
            elif abs(az - 225.0) <= tol:
                name = "[ NW Isometric ]"
            else:
                name = "[ Custom ]"
        else:
            name = "[ Custom ]"

        self.btn_view.setText(name)
        self.adjustSize()


class UCSIconWidget(QtWidgets.QWidget):
    """
    AutoCAD 3D UCS Icon pinned to the Bottom-Left corner:
    Dynamic rotating 3D triad with Origin Box, Red X, Green Y, Blue Z arrows, and WCS badge.
    Passes all mouse clicks through to the underlying viewport.
    """

    def __init__(self, viewport: CADViewport):
        super().__init__(viewport)
        self.viewport = viewport
        self.setFixedSize(95, 85)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event: QtGui.QPaintEvent):
        if not getattr(self.viewport, "show_ucs_icon", True):
            return

        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        cx = 40
        cy = 50
        arm_len = 34.0

        azimuth = getattr(self.viewport, "azimuth", 45.0)
        elevation = getattr(self.viewport, "elevation", 30.0)

        rad_az = math.radians(azimuth)
        rad_el = math.radians(elevation)

        # AutoCAD WCS standard: +Z is UP, X and Y form the ground plane
        vfwd = -np.array([
            math.cos(rad_el) * math.sin(rad_az),
            -math.cos(rad_el) * math.cos(rad_az),
            math.sin(rad_el)
        ], dtype=np.float32)

        vup = np.array([
            -math.sin(rad_el) * math.sin(rad_az),
            math.sin(rad_el) * math.cos(rad_az),
            math.cos(rad_el)
        ], dtype=np.float32)
        vup_len = np.linalg.norm(vup)
        if vup_len > 1e-4:
            vup /= vup_len
        else:
            vup = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        vright = np.cross(vfwd, vup)
        vright /= (np.linalg.norm(vright) + 1e-6)

        ucs = getattr(self.viewport, "active_ucs", None)
        if ucs and getattr(ucs, "is_active", False):
            axes = [
                ("X", ucs.u_axis, QtGui.QColor(235, 60, 60)),    # Red local X
                ("Y", ucs.v_axis, QtGui.QColor(40, 210, 80)),    # Green local Y
                ("Z", ucs.normal, QtGui.QColor(50, 140, 245)),   # Blue local Z
            ]
        else:
            axes = [
                ("X", np.array([1, 0, 0], dtype=np.float32), QtGui.QColor(235, 60, 60)),    # Red X
                ("Y", np.array([0, 1, 0], dtype=np.float32), QtGui.QColor(40, 210, 80)),    # Green Y
                ("Z", np.array([0, 0, 1], dtype=np.float32), QtGui.QColor(50, 140, 245)),   # Blue Z (World Up)
            ]

        p.save()

        # Origin box (AutoCAD 2D/3D square)
        p.setBrush(QtGui.QBrush(QtGui.QColor(30, 35, 42, 210)))
        p.setPen(QtGui.QPen(QtGui.QColor(160, 175, 190), 1.2))
        p.drawRect(QtCore.QRectF(cx - 4, cy - 4, 8, 8))

        font = QtGui.QFont("Segoe UI", 9, QtGui.QFont.Weight.Bold)
        p.setFont(font)

        for label, axis_vec, col in axes:
            px = float(np.dot(axis_vec, vright))
            py = float(np.dot(axis_vec, vup))

            end_x = cx + px * arm_len
            end_y = cy - py * arm_len

            # Axis line
            p.setPen(QtGui.QPen(col, 2.4))
            p.drawLine(QtCore.QPointF(cx, cy), QtCore.QPointF(end_x, end_y))

            # Arrow head
            angle = math.atan2(end_y - cy, end_x - cx)
            arrow_size = 6.5
            p1 = QtCore.QPointF(end_x - arrow_size * math.cos(angle - 0.5), end_y - arrow_size * math.sin(angle - 0.5))
            p2 = QtCore.QPointF(end_x - arrow_size * math.cos(angle + 0.5), end_y - arrow_size * math.sin(angle + 0.5))
            arrow_poly = QtGui.QPolygonF([QtCore.QPointF(end_x, end_y), p1, p2])
            p.setBrush(QtGui.QBrush(col))
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.drawPolygon(arrow_poly)

            # Label (X, Y, Z)
            lbl_x = end_x + 9 * math.cos(angle)
            lbl_y = end_y + 9 * math.sin(angle)
            p.setPen(col)
            p.drawText(QtCore.QRectF(lbl_x - 10, lbl_y - 8, 20, 16),
                       QtCore.Qt.AlignmentFlag.AlignCenter, label)

        # WCS / UCS Label
        is_custom_ucs = bool(getattr(self.viewport, "active_ucs", None) and self.viewport.active_ucs.is_active)
        badge_text = "UCS" if is_custom_ucs else "WCS"
        badge_col = QtGui.QColor(0, 210, 255) if is_custom_ucs else QtGui.QColor(160, 175, 190)
        p.setPen(badge_col)
        p.setFont(QtGui.QFont("Segoe UI", 7, QtGui.QFont.Weight.Bold))
        p.drawText(QtCore.QRectF(cx - 20, cy + 18, 40, 14), QtCore.Qt.AlignmentFlag.AlignCenter, badge_text)

        p.restore()
        p.end()


# Backwards compatibility alias
ViewportOverlayControls = InCanvasViewControls
