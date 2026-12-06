# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD Selection & Drafting HUD Overlay Widget
Implements official AutoCAD visual feedback:
1. Window & Crossing Selection Box (Solid Blue / Dashed Green)
2. Window Polygon (WP) & Crossing Polygon (CP) Selection Overlay
3. Fence Selection (F) Line Overlay
4. Geometric OSNAP Glyphs:
   - Endpoint: Green Square
   - Midpoint: Green Triangle
   - Center: Green Circle
   - Intersection: Green Cross
   - Nearest: Green Hourglass
   - With official tooltip badges ("Endpoint", "Midpoint", "Center"...)
5. Polar Tracking Alignment Ray & Angle Tooltip (e.g. "Polar: 25.40 < 45°")
6. Dynamic Input HUD (DYNMODE / F12): Floating coordinate & dimension box
"""

from __future__ import annotations
import math
from typing import Optional, List, Tuple
from PySide6 import QtCore, QtGui, QtWidgets


class SelectionBoxOverlay(QtWidgets.QWidget):
    """Transparent overlay child widget rendering AutoCAD selection & drafting aids."""

    def __init__(self, parent: QtWidgets.QWidget):
        super().__init__(parent)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        # 1. Drag / Click-Move-Click Rect Selection
        self.start_pt: QtCore.QPoint | None = None
        self.current_pt: QtCore.QPoint | None = None
        self.is_active = False

        # 2. Polygon & Fence Selection (WP, CP, F)
        self.polygon_pts: List[QtCore.QPoint] = []
        self.is_polygon_active = False
        self.polygon_is_window = True  # True = WP (Blue), False = CP (Green)

        self.fence_pts: List[QtCore.QPoint] = []
        self.is_fence_active = False

        # 3. OSNAP Visual Feedback
        self.snap_type: str = "NONE"
        self.snap_screen_pt: Optional[QtCore.QPoint] = None
        self.snap_label: str = ""

        # 4. Polar Tracking Visual Feedback
        self.polar_active: bool = False
        self.polar_start_pt: Optional[QtCore.QPoint] = None
        self.polar_current_pt: Optional[QtCore.QPoint] = None
        self.polar_text: str = ""

        # 5. Dynamic Input (DYNMODE / F12)
        self.dyn_text: str = ""
        self.dyn_pos: Optional[QtCore.QPoint] = None

        self.hide()

    def update_geometry(self):
        """Ensures overlay covers the parent viewport entirely."""
        if self.parent():
            self.setGeometry(0, 0, self.parent().width(), self.parent().height())

    # -----------------------------------------------------------------------
    # 1. Standard Rectangular Selection (Window / Crossing)
    # -----------------------------------------------------------------------

    def start_selection(self, pos: QtCore.QPoint):
        """Starts dynamic drag selection at screen position."""
        self.start_pt = pos
        self.current_pt = pos
        self.is_active = True
        self.update_geometry()
        self.show()
        self.raise_()
        self.update()

    def update_selection(self, pos: QtCore.QPoint):
        """Updates selection box with current mouse position."""
        if not self.is_active:
            return
        self.current_pt = pos
        self.update_geometry()
        self.update()

    def finish_selection(self) -> tuple[QtCore.QRect, bool] | None:
        """
        Finishes selection.
        Returns (rect, is_window_selection) or None if selection was too small.
        """
        if not self.is_active or not self.start_pt or not self.current_pt:
            self.cancel_selection()
            return None

        p1 = self.start_pt
        p2 = self.current_pt
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()

        self.cancel_selection()

        if abs(dx) < 3 and abs(dy) < 3:
            return None  # Regular single click, not a drag box

        rect = QtCore.QRect(
            min(p1.x(), p2.x()),
            min(p1.y(), p2.y()),
            abs(dx),
            abs(dy)
        )
        is_window = (dx >= 0)
        return rect, is_window

    def cancel_selection(self):
        """Cancels and hides the selection box."""
        self.is_active = False
        self.start_pt = None
        self.current_pt = None
        self._check_visibility()

    # -----------------------------------------------------------------------
    # 2. Polygon & Fence Selection (WP, CP, F)
    # -----------------------------------------------------------------------

    def start_polygon_selection(self, is_window: bool = True):
        """Starts AutoCAD Window Polygon (WP) or Crossing Polygon (CP) selection."""
        self.is_polygon_active = True
        self.polygon_is_window = is_window
        self.polygon_pts.clear()
        self.update_geometry()
        self.show()
        self.raise_()
        self.update()

    def add_polygon_vertex(self, pt: QtCore.QPoint):
        """Adds a polygon vertex point."""
        self.polygon_pts.append(pt)
        self.update()

    def update_polygon_cursor(self, pt: QtCore.QPoint):
        """Updates the rubber-band cursor point for polygon."""
        if not self.is_polygon_active or not self.polygon_pts:
            return
        self.current_pt = pt
        self.update()

    def finish_polygon_selection(self) -> Tuple[List[QtCore.QPoint], bool]:
        """Finalizes polygon selection and returns (pts, is_window)."""
        pts = list(self.polygon_pts)
        is_win = self.polygon_is_window
        self.is_polygon_active = False
        self.polygon_pts.clear()
        self._check_visibility()
        return pts, is_win

    def cancel_polygon_selection(self):
        self.is_polygon_active = False
        self.polygon_pts.clear()
        self._check_visibility()

    def start_fence_selection(self):
        """Starts AutoCAD Fence (F) selection."""
        self.is_fence_active = True
        self.fence_pts.clear()
        self.update_geometry()
        self.show()
        self.raise_()
        self.update()

    def add_fence_vertex(self, pt: QtCore.QPoint):
        self.fence_pts.append(pt)
        self.update()

    def update_fence_cursor(self, pt: QtCore.QPoint):
        if not self.is_fence_active or not self.fence_pts:
            return
        self.current_pt = pt
        self.update()

    def finish_fence_selection(self) -> List[QtCore.QPoint]:
        pts = list(self.fence_pts)
        self.is_fence_active = False
        self.fence_pts.clear()
        self._check_visibility()
        return pts

    def cancel_fence_selection(self):
        self.is_fence_active = False
        self.fence_pts.clear()
        self._check_visibility()

    # -----------------------------------------------------------------------
    # 3. OSNAP Visual Feedback
    # -----------------------------------------------------------------------

    def set_active_osnap(self, snap_name: str, screen_pt: Optional[QtCore.QPoint], description: str = ""):
        """Sets the active OSNAP glyph to render over the viewport."""
        self.snap_type = snap_name.upper()
        self.snap_screen_pt = screen_pt
        self.snap_label = description or snap_name.capitalize()
        self._check_visibility()
        self.update()

    def clear_osnap(self):
        self.snap_type = "NONE"
        self.snap_screen_pt = None
        self.snap_label = ""
        self._check_visibility()
        self.update()

    # -----------------------------------------------------------------------
    # 4. Polar Tracking Visual Feedback
    # -----------------------------------------------------------------------

    def set_polar_guide(self, start_pt: QtCore.QPoint, current_pt: QtCore.QPoint, angle_deg: float, distance: float):
        """Sets polar tracking guide ray and tooltip text."""
        self.polar_active = True
        self.polar_start_pt = start_pt
        self.polar_current_pt = current_pt
        self.polar_text = f"Polar: {distance:.2f} < {angle_deg:.0f}°"
        self._check_visibility()
        self.update()

    def clear_polar_guide(self):
        self.polar_active = False
        self.polar_start_pt = None
        self.polar_current_pt = None
        self.polar_text = ""
        self._check_visibility()
        self.update()

    # -----------------------------------------------------------------------
    # 5. Dynamic Input (DYNMODE / F12)
    # -----------------------------------------------------------------------

    def set_dynamic_input(self, text: str, screen_pos: Optional[QtCore.QPoint]):
        """Sets floating Dynamic Input text near the cursor."""
        self.dyn_text = text
        self.dyn_pos = screen_pos
        self._check_visibility()
        self.update()

    def clear_dynamic_input(self):
        self.dyn_text = ""
        self.dyn_pos = None
        self._check_visibility()
        self.update()

    def _check_visibility(self):
        """Shows or hides overlay based on whether any visual item is active."""
        has_any = (
            self.is_active or
            self.is_polygon_active or
            self.is_fence_active or
            (self.snap_screen_pt is not None) or
            self.polar_active or
            bool(self.dyn_text and self.dyn_pos)
        )
        if has_any:
            self.update_geometry()
            self.show()
            parent = self.parent()
            if parent and hasattr(parent, "incanvas_menu") and parent.incanvas_menu:
                self.stackUnder(parent.incanvas_menu)
            elif parent and hasattr(parent, "viewcube") and parent.viewcube:
                self.stackUnder(parent.viewcube)
            else:
                self.raise_()
        else:
            self.hide()

    # -----------------------------------------------------------------------
    # Paint Event: Antialiased 2D CAD Overlays
    # -----------------------------------------------------------------------

    def paintEvent(self, event: QtGui.QPaintEvent):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)

        # 1. Polar Tracking Alignment Guideline
        if self.polar_active and self.polar_start_pt and self.polar_current_pt:
            p0 = self.polar_start_pt
            p1 = self.polar_current_pt
            # Extend ray across viewport
            dx = p1.x() - p0.x()
            dy = p1.y() - p0.y()
            length = math.hypot(dx, dy)
            if length > 1:
                scale = 2000.0 / length
                far_pt = QtCore.QPoint(int(p0.x() + dx * scale), int(p0.y() + dy * scale))

                polar_pen = QtGui.QPen(QtGui.QColor(0, 230, 118, 200), 1.2, QtCore.Qt.PenStyle.DashLine)
                p.setPen(polar_pen)
                p.drawLine(p0, far_pt)

                # Tooltip Badge
                badge_rect = QtCore.QRect(p1.x() + 15, p1.y() - 25, 140, 22)
                p.setBrush(QtGui.QBrush(QtGui.QColor(25, 25, 25, 220)))
                p.setPen(QtGui.QPen(QtGui.QColor(0, 230, 118, 240), 1.0))
                p.drawRoundedRect(badge_rect, 3, 3)

                p.setFont(QtGui.QFont("Segoe UI", 9, QtGui.QFont.Weight.Bold))
                p.setPen(QtGui.QColor(255, 255, 255))
                p.drawText(badge_rect, QtCore.Qt.AlignmentFlag.AlignCenter, self.polar_text)

        # 2. Rectangular Selection Box (Window / Crossing)
        if self.is_active and self.start_pt and self.current_pt:
            p1 = self.start_pt
            p2 = self.current_pt
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            # Only render visual box when cursor has moved at least 4 pixels (avoid single-click ghost artifact)
            if abs(dx) >= 4 or abs(dy) >= 4:
                rect = QtCore.QRect(
                    min(p1.x(), p2.x()),
                    min(p1.y(), p2.y()),
                    abs(dx),
                    abs(dy)
                )
                if dx >= 0:
                    # Window Selection (Blue)
                    bg_color = QtGui.QColor(24, 116, 205, 50)
                    border_pen = QtGui.QPen(QtGui.QColor(30, 144, 255, 230), 1.2, QtCore.Qt.PenStyle.SolidLine)
                else:
                    # Crossing Selection (Green)
                    bg_color = QtGui.QColor(46, 139, 87, 50)
                    border_pen = QtGui.QPen(QtGui.QColor(60, 200, 100, 230), 1.2, QtCore.Qt.PenStyle.DashLine)

                p.setBrush(QtGui.QBrush(bg_color))
                p.setPen(border_pen)
                p.drawRect(rect)

        # 3. Polygon Selection (WP / CP)
        if self.is_polygon_active and len(self.polygon_pts) >= 1:
            poly_pts = list(self.polygon_pts)
            if self.current_pt:
                poly_pts.append(self.current_pt)

            if len(poly_pts) >= 2:
                qpoly = QtGui.QPolygon(poly_pts)
                if self.polygon_is_window:
                    bg_color = QtGui.QColor(24, 116, 205, 45)
                    border_pen = QtGui.QPen(QtGui.QColor(30, 144, 255, 230), 1.2, QtCore.Qt.PenStyle.SolidLine)
                else:
                    bg_color = QtGui.QColor(46, 139, 87, 45)
                    border_pen = QtGui.QPen(QtGui.QColor(60, 200, 100, 230), 1.2, QtCore.Qt.PenStyle.DashLine)

                p.setBrush(QtGui.QBrush(bg_color))
                p.setPen(border_pen)
                p.drawPolygon(qpoly)

                # Draw vertex dots
                p.setBrush(QtGui.QBrush(QtGui.QColor(255, 255, 255)))
                p.setPen(QtCore.Qt.PenStyle.NoPen)
                for pt in self.polygon_pts:
                    p.drawEllipse(pt, 3, 3)

        # 4. Fence Selection (F)
        if self.is_fence_active and len(self.fence_pts) >= 1:
            f_pts = list(self.fence_pts)
            if self.current_pt:
                f_pts.append(self.current_pt)

            if len(f_pts) >= 2:
                fence_pen = QtGui.QPen(QtGui.QColor(255, 170, 0, 230), 1.8, QtCore.Qt.PenStyle.DashDotLine)
                p.setPen(fence_pen)
                p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
                for i in range(len(f_pts) - 1):
                    p.drawLine(f_pts[i], f_pts[i + 1])

                p.setBrush(QtGui.QBrush(QtGui.QColor(255, 200, 50)))
                p.setPen(QtCore.Qt.PenStyle.NoPen)
                for pt in self.fence_pts:
                    p.drawRect(pt.x() - 3, pt.y() - 3, 6, 6)

        # 5. OSNAP Geometric Snap Markers
        if self.snap_screen_pt is not None and self.snap_type != "NONE":
            cx, cy = self.snap_screen_pt.x(), self.snap_screen_pt.y()
            snap_pen = QtGui.QPen(QtGui.QColor(0, 255, 100, 255), 2.0, QtCore.Qt.PenStyle.SolidLine)
            p.setPen(snap_pen)
            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)

            size = 6
            st = self.snap_type
            if "ENDPOINT" in st:
                # Square
                p.drawRect(cx - size, cy - size, size * 2, size * 2)
            elif "MIDPOINT" in st:
                # Triangle
                tri = QtGui.QPolygon([
                    QtCore.QPoint(cx, cy - size),
                    QtCore.QPoint(cx - size, cy + size),
                    QtCore.QPoint(cx + size, cy + size),
                ])
                p.drawPolygon(tri)
            elif "CENTER" in st:
                # Circle
                p.drawEllipse(QtCore.QPoint(cx, cy), size + 1, size + 1)
            elif "NEAREST" in st:
                # Hourglass
                poly = QtGui.QPolygon([
                    QtCore.QPoint(cx - size, cy - size),
                    QtCore.QPoint(cx + size, cy - size),
                    QtCore.QPoint(cx - size, cy + size),
                    QtCore.QPoint(cx + size, cy + size),
                ])
                p.drawPolygon(poly)
            else:
                # Cross / Intersection
                p.drawLine(cx - size, cy - size, cx + size, cy + size)
                p.drawLine(cx - size, cy + size, cx + size, cy - size)

            # Snap Description Label Badge
            if self.snap_label:
                p.setFont(QtGui.QFont("Segoe UI", 8, QtGui.QFont.Weight.Bold))
                fm = p.fontMetrics()
                w = fm.horizontalAdvance(self.snap_label) + 12
                lbl_rect = QtCore.QRect(cx + 12, cy - 20, w, 18)
                p.setBrush(QtGui.QBrush(QtGui.QColor(20, 20, 20, 210)))
                p.setPen(QtGui.QPen(QtGui.QColor(0, 255, 100, 200), 1.0))
                p.drawRoundedRect(lbl_rect, 2, 2)
                p.setPen(QtGui.QColor(240, 240, 240))
                p.drawText(lbl_rect, QtCore.Qt.AlignmentFlag.AlignCenter, self.snap_label)

        # 6. Dynamic Input Box (DYNMODE / F12)
        if self.dyn_text and self.dyn_pos:
            x, y = self.dyn_pos.x() + 18, self.dyn_pos.y() + 18
            p.setFont(QtGui.QFont("Consolas", 9, QtGui.QFont.Weight.Normal))
            fm = p.fontMetrics()
            lines = self.dyn_text.split("\n")
            w = max(fm.horizontalAdvance(ln) for ln in lines) + 14
            h = len(lines) * 16 + 8
            dyn_rect = QtCore.QRect(x, y, w, h)

            p.setBrush(QtGui.QBrush(QtGui.QColor(18, 22, 28, 235)))
            p.setPen(QtGui.QPen(QtGui.QColor(70, 130, 180, 220), 1.2))
            p.drawRoundedRect(dyn_rect, 3, 3)

            p.setPen(QtGui.QColor(230, 235, 245))
            for idx, ln in enumerate(lines):
                p.drawText(x + 7, y + 16 + idx * 16, ln)

        p.end()
