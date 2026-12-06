# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD Ribbon UI System
Pixel-accurate recreation of Autodesk AutoCAD's modern Ribbon Bar:
- High-definition vector icons generated via QPainter (Resolution-independent, anti-aliased)
- Multi-Tab Ribbon architecture: Home, Solid (3D Modeling), Visualize, View & Palettes, Manage & Output
- Ribbon Panels with AutoCAD dark-theme styling (#1F2228 / #282D36) and footer labels
- RibbonLargeButton (32x32 icon + 2-line title) and RibbonSmallButton (16x16 icon + text)
- Built-in Quick Access Toolbar (QAT), Layers dropdown, Visual Styles selector, Viewports presets, and Ribbon Minimize toggle.
"""

from __future__ import annotations
import math
from typing import Optional, Callable
from PySide6 import QtCore, QtGui, QtWidgets


class AutoCADIcons:
    """
    Procedural Vector Icon Factory for Autodesk AutoCAD Ribbon Commands.
    Renders high-DPI, pixel-perfect AutoCAD-grade icons directly into QIcon.
    """
    _cache: dict[str, QtGui.QIcon] = {}

    @classmethod
    def get(cls, name: str, size: int = 32) -> QtGui.QIcon:
        key = f"{name}_{size}"
        if key in cls._cache:
            return cls._cache[key]
        pix = QtGui.QPixmap(size, size)
        pix.fill(QtCore.Qt.GlobalColor.transparent)
        p = QtGui.QPainter(pix)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)

        try:
            draw_fn = getattr(cls, f"_draw_{name}", None)
            if draw_fn:
                draw_fn(p, size)
            else:
                cls._draw_fallback(p, size, name)
        finally:
            p.end()

        icon = QtGui.QIcon(pix)
        cls._cache[key] = icon
        return icon

    # --- Draw Command Icons ---

    @staticmethod
    def _draw_line(p: QtGui.QPainter, s: int):
        m = s * 0.18
        p1 = QtCore.QPointF(m, s - m)
        p2 = QtCore.QPointF(s - m, m)
        pen = QtGui.QPen(QtGui.QColor("#FFFFFF"), max(1.8, s * 0.08), QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(p1, p2)
        # Red end grips
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#EF4444"))
        r = max(2.5, s * 0.12)
        p.drawRect(QtCore.QRectF(p1.x() - r * 0.5, p1.y() - r * 0.5, r, r))
        p.drawRect(QtCore.QRectF(p2.x() - r * 0.5, p2.y() - r * 0.5, r, r))

    @staticmethod
    def _draw_polyline(p: QtGui.QPainter, s: int):
        pts = [
            QtCore.QPointF(s * 0.15, s * 0.80),
            QtCore.QPointF(s * 0.45, s * 0.25),
            QtCore.QPointF(s * 0.70, s * 0.70),
            QtCore.QPointF(s * 0.88, s * 0.35)
        ]
        pen = QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.6, s * 0.07))
        p.setPen(pen)
        for i in range(len(pts) - 1):
            p.drawLine(pts[i], pts[i + 1])
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#FFFFFF"))
        for pt in pts:
            p.drawEllipse(pt, max(2.0, s * 0.08), max(2.0, s * 0.08))

    @staticmethod
    def _draw_circle(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        r = s * 0.36
        pen = QtGui.QPen(QtGui.QColor("#00E5FF"), max(1.8, s * 0.08))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, r, r)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#EF4444"))
        p.drawEllipse(c, max(2.0, s * 0.08), max(2.0, s * 0.08))

    @staticmethod
    def _draw_arc(p: QtGui.QPainter, s: int):
        rect = QtCore.QRectF(s * 0.12, s * 0.15, s * 0.76, s * 0.76)
        pen = QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.0, s * 0.08))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawArc(rect, 30 * 16, 120 * 16)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#FFFFFF"))
        g = max(2.2, s * 0.08)
        p.drawRect(QtCore.QRectF(s * 0.15, s * 0.55, g, g))
        p.drawRect(QtCore.QRectF(s * 0.50, s * 0.15, g, g))
        p.drawRect(QtCore.QRectF(s * 0.82, s * 0.55, g, g))

    # --- 3D Primitives Icons ---

    @staticmethod
    def _draw_box(p: QtGui.QPainter, s: int):
        top = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.15),
            QtCore.QPointF(s * 0.85, s * 0.32),
            QtCore.QPointF(s * 0.50, s * 0.50),
            QtCore.QPointF(s * 0.15, s * 0.32),
        ])
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        p.drawPolygon(top)

        left = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.15, s * 0.32),
            QtCore.QPointF(s * 0.50, s * 0.50),
            QtCore.QPointF(s * 0.50, s * 0.85),
            QtCore.QPointF(s * 0.15, s * 0.67),
        ])
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawPolygon(left)

        right = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.50),
            QtCore.QPointF(s * 0.85, s * 0.32),
            QtCore.QPointF(s * 0.85, s * 0.67),
            QtCore.QPointF(s * 0.50, s * 0.85),
        ])
        p.setBrush(QtGui.QColor("#075985"))
        p.drawPolygon(right)

    @staticmethod
    def _draw_cylinder(p: QtGui.QPainter, s: int):
        rx = s * 0.30
        ry = s * 0.14
        cy_bot = s * 0.72
        cy_top = s * 0.30

        body = QtGui.QPainterPath()
        body.moveTo(s * 0.5 - rx, cy_top)
        body.lineTo(s * 0.5 - rx, cy_bot)
        body.arcTo(QtCore.QRectF(s * 0.5 - rx, cy_bot - ry, rx * 2, ry * 2), 180, -180)
        body.lineTo(s * 0.5 + rx, cy_top)
        body.closeSubpath()

        p.setPen(QtGui.QPen(QtGui.QColor("#00E5FF"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0E7490"))
        p.drawPath(body)

        p.setBrush(QtGui.QColor("#06B6D4"))
        p.drawEllipse(QtCore.QRectF(s * 0.5 - rx, cy_top - ry, rx * 2, ry * 2))

    @staticmethod
    def _draw_sphere(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        r = s * 0.35
        grad = QtGui.QRadialGradient(c.x() - r * 0.3, c.y() - r * 0.3, r * 1.3)
        grad.setColorAt(0.0, QtGui.QColor("#67E8F9"))
        grad.setColorAt(0.6, QtGui.QColor("#0891B2"))
        grad.setColorAt(1.0, QtGui.QColor("#164E63"))

        p.setPen(QtGui.QPen(QtGui.QColor("#A5F3FC"), max(1.2, s * 0.05)))
        p.setBrush(grad)
        p.drawEllipse(c, r, r)

        p.setPen(QtGui.QPen(QtGui.QColor("#CFFAFE"), 1.0, QtCore.Qt.PenStyle.DashLine))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(QtCore.QRectF(c.x() - r, c.y() - r * 0.35, r * 2, r * 0.7))

    @staticmethod
    def _draw_cone(p: QtGui.QPainter, s: int):
        rx = s * 0.32
        ry = s * 0.14
        bot_y = s * 0.75
        apex = QtCore.QPointF(s * 0.5, s * 0.20)
        body = QtGui.QPainterPath()
        body.moveTo(s * 0.5 - rx, bot_y)
        body.lineTo(apex.x(), apex.y())
        body.lineTo(s * 0.5 + rx, bot_y)
        body.arcTo(QtCore.QRectF(s * 0.5 - rx, bot_y - ry, rx * 2, ry * 2), 0, -180)
        body.closeSubpath()
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        p.drawPath(body)
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawEllipse(QtCore.QRectF(s * 0.5 - rx, bot_y - ry, rx * 2, ry * 2))

    @staticmethod
    def _draw_pyramid(p: QtGui.QPainter, s: int):
        apex = QtCore.QPointF(s * 0.5, s * 0.18)
        p_left = QtCore.QPointF(s * 0.15, s * 0.75)
        p_mid = QtCore.QPointF(s * 0.50, s * 0.85)
        p_right = QtCore.QPointF(s * 0.85, s * 0.70)
        # Left face
        p.setPen(QtGui.QPen(QtGui.QColor("#FBBF24"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#D97706"))
        p.drawPolygon([apex, p_left, p_mid])
        # Right face
        p.setBrush(QtGui.QColor("#B45309"))
        p.drawPolygon([apex, p_mid, p_right])

    @staticmethod
    def _draw_wedge(p: QtGui.QPainter, s: int):
        p0 = QtCore.QPointF(s * 0.18, s * 0.80)
        p1 = QtCore.QPointF(s * 0.82, s * 0.80)
        p2 = QtCore.QPointF(s * 0.82, s * 0.60)
        p3 = QtCore.QPointF(s * 0.18, s * 0.30)
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        p.drawPolygon([p0, p1, p2, p3])

    @staticmethod
    def _draw_torus(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        p.setPen(QtGui.QPen(QtGui.QColor("#00E5FF"), max(1.4, s * 0.06)))
        p.setBrush(QtGui.QColor("#0E7490"))
        p.drawEllipse(c, s * 0.38, s * 0.22)
        p.setBrush(QtGui.QColor("#1E2227"))
        p.drawEllipse(c, s * 0.16, s * 0.09)

    @staticmethod
    def _draw_rectangle(p: QtGui.QPainter, s: int):
        rect = QtCore.QRectF(s * 0.15, s * 0.25, s * 0.70, s * 0.50)
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.8, s * 0.08)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawRect(rect)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#EF4444"))
        g = max(2.5, s * 0.09)
        p.drawRect(QtCore.QRectF(rect.left() - g*0.5, rect.top() - g*0.5, g, g))
        p.drawRect(QtCore.QRectF(rect.right() - g*0.5, rect.bottom() - g*0.5, g, g))

    @staticmethod
    def _draw_polygon(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        r = s * 0.35
        poly = QtGui.QPolygonF()
        for i in range(6):
            th = 2.0 * math.pi * i / 6
            poly.append(QtCore.QPointF(c.x() + r * math.cos(th), c.y() + r * math.sin(th)))
        p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), max(1.8, s * 0.08)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawPolygon(poly)

    @staticmethod
    def _draw_ellipse(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.8, s * 0.08)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, s * 0.38, s * 0.22)

    @staticmethod
    def _draw_revolve(p: QtGui.QPainter, s: int):
        # Axis
        p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), 1.2, QtCore.Qt.PenStyle.DashLine))
        p.drawLine(QtCore.QPointF(s * 0.30, s * 0.15), QtCore.QPointF(s * 0.30, s * 0.85))
        # Revolve arc
        rect = QtCore.QRectF(s * 0.25, s * 0.25, s * 0.55, s * 0.50)
        p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), max(2.0, s * 0.08)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawArc(rect, 45 * 16, 260 * 16)
        # Arrowhead
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#10B981"))
        tip = QtCore.QPointF(s * 0.80, s * 0.50)
        p.drawPolygon([tip, QtCore.QPointF(tip.x() - s * 0.10, tip.y() - s * 0.08), QtCore.QPointF(tip.x() - s * 0.10, tip.y() + s * 0.08)])

    # --- Modify & Transform Icons ---

    @staticmethod
    def _draw_move(p: QtGui.QPainter, s: int):
        c = s * 0.5
        arm = s * 0.35
        pen = QtGui.QPen(QtGui.QColor("#FFFFFF"), max(1.8, s * 0.08))
        p.setPen(pen)
        p.drawLine(QtCore.QPointF(c - arm, c), QtCore.QPointF(c + arm, c))
        p.drawLine(QtCore.QPointF(c, c - arm), QtCore.QPointF(c, c + arm))
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#EF4444"))
        p.drawPolygon([QtCore.QPointF(c + arm + s * 0.08, c), QtCore.QPointF(c + arm - s * 0.05, c - s * 0.08), QtCore.QPointF(c + arm - s * 0.05, c + s * 0.08)])
        p.setBrush(QtGui.QColor("#10B981"))
        p.drawPolygon([QtCore.QPointF(c, c - arm - s * 0.08), QtCore.QPointF(c - s * 0.08, c - arm + s * 0.05), QtCore.QPointF(c + s * 0.08, c - arm + s * 0.05)])
        p.setBrush(QtGui.QColor("#3B82F6"))
        p.drawPolygon([QtCore.QPointF(c - arm - s * 0.08, c), QtCore.QPointF(c - arm + s * 0.05, c - s * 0.08), QtCore.QPointF(c - arm + s * 0.05, c + s * 0.08)])
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawPolygon([QtCore.QPointF(c, c + arm + s * 0.08), QtCore.QPointF(c - s * 0.08, c + arm - s * 0.05), QtCore.QPointF(c + s * 0.08, c + arm - s * 0.05)])

    @staticmethod
    def _draw_rotate(p: QtGui.QPainter, s: int):
        rect = QtCore.QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64)
        pen = QtGui.QPen(QtGui.QColor("#10B981"), max(2.2, s * 0.08))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawArc(rect, 45 * 16, 270 * 16)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#10B981"))
        tip = QtCore.QPointF(s * 0.82, s * 0.50)
        p.drawPolygon([tip, QtCore.QPointF(tip.x() - s * 0.12, tip.y() - s * 0.08), QtCore.QPointF(tip.x() - s * 0.04, tip.y() + s * 0.10)])

    @staticmethod
    def _draw_scale(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), 1.2, QtCore.Qt.PenStyle.DashLine))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawRect(QtCore.QRectF(s * 0.15, s * 0.15, s * 0.70, s * 0.70))
        p.setPen(QtGui.QPen(QtGui.QColor("#00E5FF"), max(1.6, s * 0.06)))
        p.setBrush(QtGui.QColor("#0284C7"))
        p.drawRect(QtCore.QRectF(s * 0.15, s * 0.50, s * 0.35, s * 0.35))

    # --- Layers & Properties ---

    @staticmethod
    def _draw_layers(p: QtGui.QPainter, s: int):
        def draw_plate(y_off: float, col: str):
            poly = QtGui.QPolygonF([
                QtCore.QPointF(s * 0.50, y_off),
                QtCore.QPointF(s * 0.85, y_off + s * 0.16),
                QtCore.QPointF(s * 0.50, y_off + s * 0.32),
                QtCore.QPointF(s * 0.15, y_off + s * 0.16),
            ])
            p.setPen(QtGui.QPen(QtGui.QColor("#E2E8F0"), 1.0))
            p.setBrush(QtGui.QColor(col))
            p.drawPolygon(poly)

        draw_plate(s * 0.44, "#0284C7")
        draw_plate(s * 0.28, "#10B981")
        draw_plate(s * 0.12, "#F59E0B")

    @staticmethod
    def _draw_layer_props(p: QtGui.QPainter, s: int):
        AutoCADIcons._draw_layers(p, s)
        p.setPen(QtGui.QPen(QtGui.QColor("#1E293B"), 1.0))
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawEllipse(QtCore.QRectF(s * 0.55, s * 0.55, s * 0.40, s * 0.40))

    # --- Clipboard & Edit ---

    @staticmethod
    def _draw_undo(p: QtGui.QPainter, s: int):
        pen = QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.2, s * 0.08))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        rect = QtCore.QRectF(s * 0.20, s * 0.25, s * 0.60, s * 0.50)
        p.drawArc(rect, 0 * 16, 180 * 16)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#F59E0B"))
        tip = QtCore.QPointF(s * 0.20, s * 0.50)
        p.drawPolygon([tip, QtCore.QPointF(tip.x() + s * 0.12, tip.y() - s * 0.08), QtCore.QPointF(tip.x() + s * 0.12, tip.y() + s * 0.08)])

    @staticmethod
    def _draw_redo(p: QtGui.QPainter, s: int):
        pen = QtGui.QPen(QtGui.QColor("#38BDF8"), max(2.2, s * 0.08))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        rect = QtCore.QRectF(s * 0.20, s * 0.25, s * 0.60, s * 0.50)
        p.drawArc(rect, 0 * 16, 180 * 16)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#38BDF8"))
        tip = QtCore.QPointF(s * 0.80, s * 0.50)
        p.drawPolygon([tip, QtCore.QPointF(tip.x() - s * 0.12, tip.y() - s * 0.08), QtCore.QPointF(tip.x() - s * 0.12, tip.y() + s * 0.08)])

    @staticmethod
    def _draw_delete(p: QtGui.QPainter, s: int):
        pen = QtGui.QPen(QtGui.QColor("#EF4444"), max(2.8, s * 0.11), QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        m = s * 0.22
        p.drawLine(QtCore.QPointF(m, m), QtCore.QPointF(s - m, s - m))
        p.drawLine(QtCore.QPointF(s - m, m), QtCore.QPointF(m, s - m))

    # --- Camera & Views ---

    @staticmethod
    def _draw_view_iso(p: QtGui.QPainter, s: int):
        AutoCADIcons._draw_box(p, s)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.8, s * 0.07)))
        p.drawLine(QtCore.QPointF(s * 0.85, s * 0.15), QtCore.QPointF(s * 0.60, s * 0.32))

    @staticmethod
    def _draw_view_top(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.6, s * 0.06)))
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawRect(QtCore.QRectF(s * 0.20, s * 0.20, s * 0.60, s * 0.60))
        p.setPen(QtGui.QColor("#FFFFFF"))
        font = QtGui.QFont("Segoe UI", max(6, int(s * 0.28)), QtGui.QFont.Weight.Bold)
        p.setFont(font)
        p.drawText(QtCore.QRectF(0, 0, s, s), QtCore.Qt.AlignmentFlag.AlignCenter, "TOP")

    @staticmethod
    def _draw_view_front(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), max(1.6, s * 0.06)))
        p.setBrush(QtGui.QColor("#065F46"))
        p.drawRect(QtCore.QRectF(s * 0.20, s * 0.20, s * 0.60, s * 0.60))
        p.setPen(QtGui.QColor("#FFFFFF"))
        font = QtGui.QFont("Segoe UI", max(6, int(s * 0.24)), QtGui.QFont.Weight.Bold)
        p.setFont(font)
        p.drawText(QtCore.QRectF(0, 0, s, s), QtCore.Qt.AlignmentFlag.AlignCenter, "FRONT")

    @staticmethod
    def _draw_view_right(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.6, s * 0.06)))
        p.setBrush(QtGui.QColor("#78350F"))
        p.drawRect(QtCore.QRectF(s * 0.20, s * 0.20, s * 0.60, s * 0.60))
        p.setPen(QtGui.QColor("#FFFFFF"))
        font = QtGui.QFont("Segoe UI", max(6, int(s * 0.24)), QtGui.QFont.Weight.Bold)
        p.setFont(font)
        p.drawText(QtCore.QRectF(0, 0, s, s), QtCore.Qt.AlignmentFlag.AlignCenter, "RIGHT")

    @staticmethod
    def _draw_zoom_extents(p: QtGui.QPainter, s: int):
        pen = QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.8, s * 0.07))
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        m = s * 0.15
        arm = s * 0.20
        p.drawLine(QtCore.QPointF(m, m), QtCore.QPointF(m + arm, m))
        p.drawLine(QtCore.QPointF(m, m), QtCore.QPointF(m, m + arm))
        p.drawLine(QtCore.QPointF(s - m, m), QtCore.QPointF(s - m - arm, m))
        p.drawLine(QtCore.QPointF(s - m, m), QtCore.QPointF(s - m, m + arm))
        p.drawLine(QtCore.QPointF(m, s - m), QtCore.QPointF(m + arm, s - m))
        p.drawLine(QtCore.QPointF(m, s - m), QtCore.QPointF(m, s - m - arm))
        p.drawLine(QtCore.QPointF(s - m, s - m), QtCore.QPointF(s - m - arm, s - m))
        p.drawLine(QtCore.QPointF(s - m, s - m), QtCore.QPointF(s - m, s - m - arm))
        p.setBrush(QtGui.QColor("#00E5FF"))
        p.drawEllipse(QtCore.QPointF(s * 0.5, s * 0.5), max(2.5, s * 0.08), max(2.5, s * 0.08))

    @staticmethod
    def _draw_visual_styles(p: QtGui.QPainter, s: int):
        AutoCADIcons._draw_box(p, s)
        p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 1.0))
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawEllipse(QtCore.QRectF(s * 0.40, s * 0.40, s * 0.35, s * 0.35))

    @staticmethod
    def _draw_viewports(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), 1.2))
        p.setBrush(QtGui.QColor("#1E293B"))
        p.drawRect(QtCore.QRectF(s * 0.15, s * 0.15, s * 0.70, s * 0.70))
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.4, s * 0.06)))
        p.drawLine(QtCore.QPointF(s * 0.5, s * 0.15), QtCore.QPointF(s * 0.5, s * 0.85))
        p.drawLine(QtCore.QPointF(s * 0.15, s * 0.5), QtCore.QPointF(s * 0.85, s * 0.5))

    # --- Manage, Plugins & Files ---

    @staticmethod
    def _draw_appload(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.4, s * 0.06)))
        p.setBrush(QtGui.QColor("#0284C7"))
        poly = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.20, s * 0.20),
            QtCore.QPointF(s * 0.45, s * 0.20),
            QtCore.QPointF(s * 0.45, s * 0.10),
            QtCore.QPointF(s * 0.60, s * 0.10),
            QtCore.QPointF(s * 0.60, s * 0.20),
            QtCore.QPointF(s * 0.80, s * 0.20),
            QtCore.QPointF(s * 0.80, s * 0.80),
            QtCore.QPointF(s * 0.20, s * 0.80),
        ])
        p.drawPolygon(poly)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawEllipse(QtCore.QPointF(s * 0.50, s * 0.50), max(3.0, s * 0.15), max(3.0, s * 0.15))

    @staticmethod
    def _draw_new_dwg(p: QtGui.QPainter, s: int):
        poly = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.22, s * 0.12),
            QtCore.QPointF(s * 0.62, s * 0.12),
            QtCore.QPointF(s * 0.78, s * 0.28),
            QtCore.QPointF(s * 0.78, s * 0.88),
            QtCore.QPointF(s * 0.22, s * 0.88),
        ])
        p.setPen(QtGui.QPen(QtGui.QColor("#94A3B8"), 1.2))
        p.setBrush(QtGui.QColor("#F8FAFC"))
        p.drawPolygon(poly)
        fold = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.62, s * 0.12),
            QtCore.QPointF(s * 0.62, s * 0.28),
            QtCore.QPointF(s * 0.78, s * 0.28),
        ])
        p.setBrush(QtGui.QColor("#CBD5E1"))
        p.drawPolygon(fold)

    @staticmethod
    def _draw_open_dwg(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#CA8A04"), 1.2))
        p.setBrush(QtGui.QColor("#EAB308"))
        p.drawRect(QtCore.QRectF(s * 0.15, s * 0.22, s * 0.35, s * 0.15))
        poly = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.12, s * 0.35),
            QtCore.QPointF(s * 0.88, s * 0.35),
            QtCore.QPointF(s * 0.76, s * 0.82),
            QtCore.QPointF(s * 0.12, s * 0.82),
        ])
        p.setBrush(QtGui.QColor("#FACC15"))
        p.drawPolygon(poly)

    @staticmethod
    def _draw_save_dwg(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#0284C7"), 1.2))
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawRect(QtCore.QRectF(s * 0.18, s * 0.16, s * 0.64, s * 0.68))
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#FFFFFF"))
        p.drawRect(QtCore.QRectF(s * 0.28, s * 0.18, s * 0.44, s * 0.28))
        p.setBrush(QtGui.QColor("#EF4444"))
        p.drawRect(QtCore.QRectF(s * 0.28, s * 0.58, s * 0.44, s * 0.20))

    @staticmethod
    def _draw_props(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#94A3B8"), 1.2))
        p.setBrush(QtGui.QColor("#334155"))
        p.drawRect(QtCore.QRectF(s * 0.20, s * 0.15, s * 0.60, s * 0.72))
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.drawLine(QtCore.QPointF(s * 0.28, s * 0.35), QtCore.QPointF(s * 0.72, s * 0.35))
        p.drawLine(QtCore.QPointF(s * 0.28, s * 0.50), QtCore.QPointF(s * 0.72, s * 0.50))
        p.drawLine(QtCore.QPointF(s * 0.28, s * 0.65), QtCore.QPointF(s * 0.72, s * 0.65))

    @staticmethod
    def _draw_extrude(p: QtGui.QPainter, s: int):
        base = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.20, s * 0.75),
            QtCore.QPointF(s * 0.80, s * 0.75),
            QtCore.QPointF(s * 0.65, s * 0.90),
            QtCore.QPointF(s * 0.10, s * 0.90),
        ])
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), 1.2))
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawPolygon(base)
        pen = QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.2, s * 0.08))
        p.setPen(pen)
        p.drawLine(QtCore.QPointF(s * 0.50, s * 0.75), QtCore.QPointF(s * 0.50, s * 0.25))
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawPolygon([
            QtCore.QPointF(s * 0.50, s * 0.12),
            QtCore.QPointF(s * 0.35, s * 0.30),
            QtCore.QPointF(s * 0.65, s * 0.30)
        ])

    @staticmethod
    def _draw_boolean(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), 1.4))
        p.setBrush(QtGui.QColor(2, 132, 199, 160))
        p.drawEllipse(QtCore.QPointF(s * 0.40, s * 0.50), s * 0.28, s * 0.28)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), 1.4))
        p.setBrush(QtGui.QColor(245, 158, 11, 160))
        p.drawEllipse(QtCore.QPointF(s * 0.62, s * 0.50), s * 0.28, s * 0.28)

    @staticmethod
    def _draw_sweep(p: QtGui.QPainter, s: int):
        path = QtGui.QPainterPath()
        path.moveTo(s * 0.15, s * 0.85)
        path.cubicTo(s * 0.15, s * 0.35, s * 0.85, s * 0.65, s * 0.85, s * 0.20)
        p.setPen(QtGui.QPen(QtGui.QColor("#0284C7"), max(3.5, s * 0.16), QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap))
        p.drawPath(path)
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.8, s * 0.08), QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap))
        p.drawPath(path)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.4, s * 0.06)))
        p.setBrush(QtGui.QColor("#FBBF24"))
        p.drawEllipse(QtCore.QPointF(s * 0.15, s * 0.85), s * 0.12, s * 0.08)

    @staticmethod
    def _draw_loft(p: QtGui.QPainter, s: int):
        top_rect = QtCore.QRectF(s * 0.30, s * 0.15, s * 0.40, s * 0.18)
        bot_rect = QtCore.QRectF(s * 0.12, s * 0.68, s * 0.76, s * 0.22)
        body = QtGui.QPainterPath()
        body.moveTo(top_rect.left(), top_rect.center().y())
        body.lineTo(bot_rect.left(), bot_rect.center().y())
        body.arcTo(bot_rect, 180, 180)
        body.lineTo(top_rect.right(), top_rect.center().y())
        body.arcTo(top_rect, 0, -180)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#0369A1"))
        p.drawPath(body)
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.4, s * 0.06)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(top_rect)
        p.drawEllipse(bot_rect)
        p.drawLine(QtCore.QPointF(top_rect.left(), top_rect.center().y()), QtCore.QPointF(bot_rect.left(), bot_rect.center().y()))
        p.drawLine(QtCore.QPointF(top_rect.right(), top_rect.center().y()), QtCore.QPointF(bot_rect.right(), bot_rect.center().y()))

    @staticmethod
    def _draw_presspull(p: QtGui.QPainter, s: int):
        top = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.35),
            QtCore.QPointF(s * 0.82, s * 0.50),
            QtCore.QPointF(s * 0.50, s * 0.65),
            QtCore.QPointF(s * 0.18, s * 0.50),
        ])
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        p.drawPolygon(top)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.0, s * 0.08), QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap))
        p.drawLine(QtCore.QPointF(s * 0.50, s * 0.48), QtCore.QPointF(s * 0.50, s * 0.14))
        p.setBrush(QtGui.QColor("#F59E0B"))
        arrow = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.08),
            QtCore.QPointF(s * 0.38, s * 0.22),
            QtCore.QPointF(s * 0.62, s * 0.22),
        ])
        p.drawPolygon(arrow)

    @staticmethod
    def _draw_fillet(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.5, s * 0.06)))
        p.setBrush(QtGui.QColor("#0369A1"))
        path = QtGui.QPainterPath()
        path.moveTo(s * 0.2, s * 0.8)
        path.lineTo(s * 0.2, s * 0.45)
        path.quadTo(s * 0.2, s * 0.2, s * 0.45, s * 0.2)
        path.lineTo(s * 0.8, s * 0.2)
        path.lineTo(s * 0.8, s * 0.8)
        path.closeSubpath()
        p.drawPath(path)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.4, s * 0.06), QtCore.Qt.PenStyle.DashLine))
        p.drawLine(QtCore.QPointF(s * 0.45, s * 0.45), QtCore.QPointF(s * 0.28, s * 0.28))

    @staticmethod
    def _draw_chamfer(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.5, s * 0.06)))
        p.setBrush(QtGui.QColor("#0369A1"))
        poly = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.2, s * 0.8),
            QtCore.QPointF(s * 0.2, s * 0.45),
            QtCore.QPointF(s * 0.45, s * 0.2),
            QtCore.QPointF(s * 0.8, s * 0.2),
            QtCore.QPointF(s * 0.8, s * 0.8),
        ])
        p.drawPolygon(poly)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.0, s * 0.08)))
        p.drawLine(QtCore.QPointF(s * 0.2, s * 0.45), QtCore.QPointF(s * 0.45, s * 0.2))

    @staticmethod
    def _draw_slice(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        box_pts = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.15),
            QtCore.QPointF(s * 0.85, s * 0.32),
            QtCore.QPointF(s * 0.85, s * 0.67),
            QtCore.QPointF(s * 0.50, s * 0.85),
            QtCore.QPointF(s * 0.15, s * 0.67),
            QtCore.QPointF(s * 0.15, s * 0.32),
        ])
        p.drawPolygon(box_pts)
        pen = QtGui.QPen(QtGui.QColor("#F59E0B"), max(2.0, s * 0.08), QtCore.Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawLine(QtCore.QPointF(s * 0.05, s * 0.50), QtCore.QPointF(s * 0.95, s * 0.50))

    @staticmethod
    def _draw_section(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.2, s * 0.05)))
        p.setBrush(QtGui.QColor("#0284C7"))
        box_pts = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.50, s * 0.15),
            QtCore.QPointF(s * 0.85, s * 0.32),
            QtCore.QPointF(s * 0.85, s * 0.67),
            QtCore.QPointF(s * 0.50, s * 0.85),
            QtCore.QPointF(s * 0.15, s * 0.67),
            QtCore.QPointF(s * 0.15, s * 0.32),
        ])
        p.drawPolygon(box_pts)
        plane = QtGui.QPolygonF([
            QtCore.QPointF(s * 0.05, s * 0.50),
            QtCore.QPointF(s * 0.65, s * 0.35),
            QtCore.QPointF(s * 0.95, s * 0.55),
            QtCore.QPointF(s * 0.35, s * 0.70),
        ])
        p.setPen(QtGui.QPen(QtGui.QColor("#EF4444"), max(1.8, s * 0.07)))
        p.setBrush(QtGui.QColor(239, 68, 68, 120))
        p.drawPolygon(plane)

    @staticmethod
    def _draw_union(p: QtGui.QPainter, s: int):
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawEllipse(QtCore.QPointF(s * 0.38, s * 0.5), s * 0.28, s * 0.28)
        p.drawEllipse(QtCore.QPointF(s * 0.62, s * 0.5), s * 0.28, s * 0.28)
        p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), max(1.5, s * 0.06)))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(QtCore.QPointF(s * 0.38, s * 0.5), s * 0.28, s * 0.28)
        p.drawEllipse(QtCore.QPointF(s * 0.62, s * 0.5), s * 0.28, s * 0.28)

    @staticmethod
    def _draw_subtract(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), max(1.5, s * 0.06)))
        p.setBrush(QtGui.QColor("#F59E0B"))
        path = QtGui.QPainterPath()
        path.addEllipse(QtCore.QPointF(s * 0.40, s * 0.5), s * 0.28, s * 0.28)
        cut = QtGui.QPainterPath()
        cut.addEllipse(QtCore.QPointF(s * 0.65, s * 0.5), s * 0.22, s * 0.22)
        res = path.subtracted(cut)
        p.drawPath(res)
        p.setPen(QtGui.QPen(QtGui.QColor("#EF4444"), max(1.2, s * 0.05), QtCore.Qt.PenStyle.DashLine))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(QtCore.QPointF(s * 0.65, s * 0.5), s * 0.22, s * 0.22)

    @staticmethod
    def _draw_intersect(p: QtGui.QPainter, s: int):
        p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), max(1.2, s * 0.05), QtCore.Qt.PenStyle.DashLine))
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(QtCore.QPointF(s * 0.38, s * 0.5), s * 0.28, s * 0.28)
        p.drawEllipse(QtCore.QPointF(s * 0.62, s * 0.5), s * 0.28, s * 0.28)
        path1 = QtGui.QPainterPath()
        path1.addEllipse(QtCore.QPointF(s * 0.38, s * 0.5), s * 0.28, s * 0.28)
        path2 = QtGui.QPainterPath()
        path2.addEllipse(QtCore.QPointF(s * 0.62, s * 0.5), s * 0.28, s * 0.28)
        inter = path1.intersected(path2)
        p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), max(1.5, s * 0.06)))
        p.setBrush(QtGui.QColor("#F59E0B"))
        p.drawPath(inter)

    @staticmethod
    def _draw_3dmove(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.48, s * 0.55)
        p.setPen(QtGui.QPen(QtGui.QColor("#EF4444"), max(2.2, s * 0.09)))
        p.drawLine(c, QtCore.QPointF(s * 0.88, s * 0.55))
        p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), max(2.2, s * 0.09)))
        p.drawLine(c, QtCore.QPointF(s * 0.22, s * 0.82))
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(2.2, s * 0.09)))
        p.drawLine(c, QtCore.QPointF(s * 0.48, s * 0.15))

    @staticmethod
    def _draw_3drotate(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.5)
        r = s * 0.35
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.setPen(QtGui.QPen(QtGui.QColor("#EF4444"), max(1.8, s * 0.07)))
        p.drawEllipse(c, r * 0.8, r)
        p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), max(1.8, s * 0.07)))
        p.drawEllipse(c, r, r * 0.6)
        p.setPen(QtGui.QPen(QtGui.QColor("#38BDF8"), max(1.8, s * 0.07)))
        p.drawEllipse(c, r, r)

    @staticmethod
    def _draw_3dscale(p: QtGui.QPainter, s: int):
        c = QtCore.QPointF(s * 0.5, s * 0.55)
        p.setPen(QtGui.QPen(QtGui.QColor("#F59E0B"), max(1.8, s * 0.07)))
        p.drawLine(c, QtCore.QPointF(s * 0.82, s * 0.55))
        p.drawLine(c, QtCore.QPointF(s * 0.28, s * 0.80))
        p.drawLine(c, QtCore.QPointF(s * 0.5, s * 0.18))
        p.setBrush(QtGui.QColor("#F59E0B"))
        sz = max(3.0, s * 0.12)
        p.drawRect(QtCore.QRectF(s * 0.82 - sz * 0.5, s * 0.55 - sz * 0.5, sz, sz))
        p.drawRect(QtCore.QRectF(s * 0.28 - sz * 0.5, s * 0.80 - sz * 0.5, sz, sz))
        p.drawRect(QtCore.QRectF(s * 0.5 - sz * 0.5, s * 0.18 - sz * 0.5, sz, sz))

    @staticmethod
    def _draw_fallback(p: QtGui.QPainter, s: int, name: str):
        p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), 1.0))
        p.setBrush(QtGui.QColor("#1E293B"))
        p.drawRoundedRect(QtCore.QRectF(2, 2, s - 4, s - 4), 3, 3)
        p.setPen(QtGui.QColor("#F1F5F9"))
        font = QtGui.QFont("Segoe UI", max(6, int(s * 0.28)), QtGui.QFont.Weight.Bold)
        p.setFont(font)
        txt = name[:2].upper()
        p.drawText(QtCore.QRectF(0, 0, s, s), QtCore.Qt.AlignmentFlag.AlignCenter, txt)


# =========================================================================
# Ribbon UI Components (Large Button, Small Button, Ribbon Panel)
# =========================================================================

class RibbonLargeButton(QtWidgets.QToolButton):
    """
    Standard AutoCAD Ribbon Large Command Button:
    - 32x32 px anti-aliased vector icon centered on top
    - 2-line title underneath with crisp typography
    - Rich AutoCAD hover & active state highlight
    """

    def __init__(self, action: QtGui.QAction, icon_name: str = "", label: str = "", parent=None):
        super().__init__(parent)
        self.setDefaultAction(action)
        self.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setFixedSize(54, 70)
        self.setIconSize(QtCore.QSize(30, 30))

        if label:
            self.setText(label)
        if icon_name:
            self.setIcon(AutoCADIcons.get(icon_name, 32))

        self.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                color: #D1D5DB;
                border: 1px solid transparent;
                border-radius: 3px;
                padding: 3px 2px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10px;
                font-weight: 500;
            }
            QToolButton:hover {
                background-color: #353C47;
                border: 1px solid #4C5564;
                color: #FFFFFF;
            }
            QToolButton:pressed {
                background-color: #007ACC;
                border: 1px solid #0098FF;
                color: #FFFFFF;
            }
            QToolButton:checked {
                background-color: #005999;
                border: 1px solid #007ACC;
                color: #38BDF8;
            }
        """)


class RibbonSmallButton(QtWidgets.QToolButton):
    """
    AutoCAD Stacked Ribbon Small Command Button:
    - 16x16 px vector icon on left, title on right
    - Stacked 2 or 3 high per column in Ribbon Panel
    """

    def __init__(self, action: QtGui.QAction, icon_name: str = "", label: str = "", parent=None):
        super().__init__(parent)
        self.setDefaultAction(action)
        self.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setFixedHeight(22)
        self.setIconSize(QtCore.QSize(16, 16))

        if label:
            self.setText(label)
        if icon_name:
            self.setIcon(AutoCADIcons.get(icon_name, 16))

        self.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                color: #CBD5E1;
                border: 1px solid transparent;
                border-radius: 2px;
                padding: 1px 6px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
                text-align: left;
            }
            QToolButton:hover {
                background-color: #353C47;
                border: 1px solid #4C5564;
                color: #FFFFFF;
            }
            QToolButton:pressed {
                background-color: #007ACC;
                border: 1px solid #0098FF;
                color: #FFFFFF;
            }
        """)


class RibbonPanel(QtWidgets.QFrame):
    """
    Authentic AutoCAD Ribbon Panel:
    - Upper Content Area: Large buttons or stacked small buttons
    - Bottom Footer Bar: Panel Title (e.g. "Draw", "Modify", "Layers") with subtle dark divider
    """

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.panel_title = title

        outer_layout = QtWidgets.QVBoxLayout(self)
        outer_layout.setContentsMargins(4, 3, 4, 2)
        outer_layout.setSpacing(1)

        # Content Row
        self.content_widget = QtWidgets.QWidget(self)
        self.content_layout = QtWidgets.QHBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(4)
        outer_layout.addWidget(self.content_widget, stretch=1)

        # Footer Title Label
        self.lbl_title = QtWidgets.QLabel(title.upper(), self)
        self.lbl_title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.lbl_title.setFixedHeight(15)
        self.lbl_title.setStyleSheet("""
            QLabel {
                color: #8C99A8;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9px;
                font-weight: 600;
                letter-spacing: 0.5px;
                padding-top: 1px;
            }
        """)
        outer_layout.addWidget(self.lbl_title)

        self.setStyleSheet("""
            RibbonPanel {
                background-color: transparent;
                border-right: 1px solid #2D333B;
            }
        """)

    def add_large_button(self, action: QtGui.QAction, icon_name: str = "", label: str = "") -> RibbonLargeButton:
        btn = RibbonLargeButton(action, icon_name, label, self)
        self.content_layout.addWidget(btn)
        return btn

    def add_small_stack(self, items: list[tuple[QtGui.QAction, str, str]]) -> list[RibbonSmallButton]:
        stack_widget = QtWidgets.QWidget(self)
        stack_layout = QtWidgets.QVBoxLayout(stack_widget)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.setSpacing(2)
        stack_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter)

        buttons = []
        for item in items:
            act = item[0]
            ico = item[1] if len(item) > 1 else ""
            lbl = item[2] if len(item) > 2 else ""
            btn = RibbonSmallButton(act, ico, lbl, stack_widget)
            stack_layout.addWidget(btn)
            buttons.append(btn)

        self.content_layout.addWidget(stack_widget)
        return buttons

    def add_widget(self, widget: QtWidgets.QWidget):
        self.content_layout.addWidget(widget)


# =========================================================================
# Main AutoCAD Ribbon Widget (Tab Bar + QAT + Panels Container)
# =========================================================================

class AutoCADRibbon(QtWidgets.QWidget):
    """
    Main Autodesk AutoCAD Ribbon Control:
    Hosts Quick Access Toolbar (QAT), tabs ('Home', 'Solid', 'Visualize', 'View', 'Manage'),
    rich panels and buttons. Includes minimize toggle button (Full Ribbon / Tabs Only).
    """

    def __init__(self, main_win, parent=None):
        super().__init__(parent)
        self.main_win = main_win
        self.is_minimized = False

        self.root_layout = QtWidgets.QVBoxLayout(self)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)

        # 1. Top Ribbon Tab Bar & Quick Access Toolbar (QAT)
        self.tab_header_widget = QtWidgets.QWidget(self)
        self.tab_header_widget.setFixedHeight(32)
        self.tab_header_widget.setStyleSheet("background-color: #171A1E; border-bottom: 1px solid #23272E;")
        header_layout = QtWidgets.QHBoxLayout(self.tab_header_widget)
        header_layout.setContentsMargins(6, 0, 6, 0)
        header_layout.setSpacing(2)

        # Application Big Red CAD Badge
        self.btn_app_menu = QtWidgets.QToolButton(self.tab_header_widget)
        self.btn_app_menu.setText(" A ")
        self.btn_app_menu.setToolTip("AutoCAD / MyCAD Application Menu")
        self.btn_app_menu.setStyleSheet("""
            QToolButton {
                background-color: #DC2626;
                color: #FFFFFF;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-weight: 900;
                font-size: 12px;
                border-radius: 3px;
                padding: 2px 7px;
                border: 1px solid #EF4444;
            }
            QToolButton:hover {
                background-color: #EF4444;
            }
        """)
        header_layout.addWidget(self.btn_app_menu)

        # Quick Access Toolbar (QAT) Buttons
        def add_qat_btn(action: QtGui.QAction, icon_name: str, tip: str):
            btn = QtWidgets.QToolButton(self.tab_header_widget)
            btn.setDefaultAction(action)
            btn.setIcon(AutoCADIcons.get(icon_name, 16))
            btn.setIconSize(QtCore.QSize(16, 16))
            btn.setToolTip(tip)
            btn.setFixedSize(26, 26)
            btn.setStyleSheet("""
                QToolButton {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 2px;
                    padding: 2px;
                }
                QToolButton:hover {
                    background-color: #2D333B;
                    border: 1px solid #3F4754;
                }
                QToolButton:pressed {
                    background-color: #007ACC;
                }
            """)
            header_layout.addWidget(btn)
            return btn

        add_qat_btn(self.main_win.act_new_dwg, "new_dwg", "QNEW: New Drawing (Ctrl+N)")
        add_qat_btn(self.main_win.act_open_dwg, "open_dwg", "OPEN: Open AutoCAD File (Ctrl+O)")
        add_qat_btn(self.main_win.act_save_dwg, "save_dwg", "QSAVE: Save Drawing (Ctrl+S)")
        add_qat_btn(self.main_win.act_undo, "undo", "UNDO: Undo (Ctrl+Z)")
        add_qat_btn(self.main_win.act_redo, "redo", "REDO: Redo (Ctrl+Y)")

        # Vertical separator between QAT and Ribbon Tabs
        sep = QtWidgets.QFrame(self.tab_header_widget)
        sep.setFrameShape(QtWidgets.QFrame.Shape.VLine)
        sep.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        sep.setFixedHeight(18)
        sep.setStyleSheet("color: #384252; margin: 0 4px;")
        header_layout.addWidget(sep)

        # Tabs Bar
        self.tab_bar = QtWidgets.QTabBar(self.tab_header_widget)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.setStyleSheet("""
            QTabBar::tab {
                background-color: transparent;
                color: #94A3B8;
                border-top-left-radius: 3px;
                border-top-right-radius: 3px;
                padding: 6px 16px;
                margin-right: 2px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
                font-weight: 600;
            }
            QTabBar::tab:hover {
                background-color: #23272F;
                color: #F1F5F9;
            }
            QTabBar::tab:selected {
                background-color: #22262D;
                color: #38BDF8;
                border-top: 2px solid #0098FF;
            }
        """)
        header_layout.addWidget(self.tab_bar)
        header_layout.addStretch()

        # Ribbon Minimize / Cycle Button
        self.btn_minimize = QtWidgets.QToolButton(self.tab_header_widget)
        self.btn_minimize.setText("▲")
        self.btn_minimize.setToolTip("Minimize / Restore Ribbon (AutoCAD RIBBONCLOSE / RIBBON)")
        self.btn_minimize.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                color: #8C99A8;
                border: none;
                border-radius: 2px;
                font-size: 10px;
                padding: 4px;
            }
            QToolButton:hover {
                background-color: #2D333B;
                color: #FFFFFF;
            }
        """)
        self.btn_minimize.clicked.connect(self.toggle_minimize)
        header_layout.addWidget(self.btn_minimize)

        self.root_layout.addWidget(self.tab_header_widget)

        # 2. Ribbon Panels Stack Container
        self.panels_stack = QtWidgets.QStackedWidget(self)
        self.panels_stack.setFixedHeight(94)
        self.panels_stack.setStyleSheet("background-color: #22262D; border-bottom: 1px solid #14171A;")
        self.root_layout.addWidget(self.panels_stack)

        self.tab_bar.currentChanged.connect(self._on_tab_changed)

        # Build Default Tabs & Panels
        self._build_tabs()

    def toggle_minimize(self):
        """Toggles between Full Ribbon and Minimized (Tabs Only) modes."""
        self.is_minimized = not self.is_minimized
        if self.is_minimized:
            self.panels_stack.setVisible(False)
            self.btn_minimize.setText("▼")
            self.btn_minimize.setToolTip("Restore Full Ribbon")
        else:
            self.panels_stack.setVisible(True)
            self.btn_minimize.setText("▲")
            self.btn_minimize.setToolTip("Minimize to Tabs")

    def _on_tab_changed(self, idx: int):
        self.panels_stack.setCurrentIndex(idx)
        if self.is_minimized:
            self.panels_stack.setVisible(True)

    def _create_tab_scroll_page(self) -> tuple[QtWidgets.QWidget, QtWidgets.QHBoxLayout]:
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { background-color: #22262D; border: none; }
            QScrollBar:horizontal {
                background-color: #171A1E;
                height: 4px;
            }
            QScrollBar::handle:horizontal {
                background-color: #384252;
                border-radius: 2px;
            }
        """)

        page_widget = QtWidgets.QWidget()
        page_layout = QtWidgets.QHBoxLayout(page_widget)
        page_layout.setContentsMargins(6, 0, 6, 0)
        page_layout.setSpacing(0)
        page_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)

        scroll.setWidget(page_widget)
        return scroll, page_layout

    def _build_tabs(self):
        w = self.main_win

        # ==========================================
        # TAB 1: HOME (Standard 2D & 3D Drafting)
        # ==========================================
        self.tab_bar.addTab("Home")
        scroll_home, p_home = self._create_tab_scroll_page()

        # Panel 1: Draw
        pan_draw = RibbonPanel("Draw", self)
        pan_draw.add_large_button(w.act_new_line, "line", "Line")
        pan_draw.add_small_stack([
            (w.act_new_polyline, "polyline", "Polyline"),
            (w.act_new_circle, "circle", "Circle"),
            (w.act_new_arc, "arc", "Arc"),
        ])
        pan_draw.add_small_stack([
            (w.act_new_rect, "rectangle", "Rectangle"),
            (w.act_new_polygon, "polygon", "Polygon"),
            (w.act_new_ellipse, "ellipse", "Ellipse"),
        ])
        p_home.addWidget(pan_draw)

        # Panel 2: 3D Primitives
        pan_3d = RibbonPanel("3D Primitives", self)
        pan_3d.add_large_button(w.act_jig_box, "box", "Box")
        pan_3d.add_small_stack([
            (w.act_jig_cyl, "cylinder", "Cylinder"),
            (w.act_new_sphere, "sphere", "Sphere"),
            (w.act_new_cone, "cone", "Cone"),
        ])
        pan_3d.add_small_stack([
            (w.act_new_pyramid, "pyramid", "Pyramid"),
            (w.act_new_wedge, "wedge", "Wedge"),
            (w.act_new_torus, "torus", "Torus"),
        ])
        p_home.addWidget(pan_3d)

        # Panel 3: Modify
        act_copy = QtGui.QAction("Copy", self)
        act_copy.triggered.connect(lambda: w.console.execute_command("copy"))
        act_mirror = QtGui.QAction("Mirror", self)
        act_mirror.triggered.connect(lambda: w.console.execute_command("mirror"))

        pan_mod = RibbonPanel("Modify", self)
        pan_mod.add_large_button(w.act_jig_move, "move", "Move")
        pan_mod.add_small_stack([
            (act_copy, "copy", "Copy"),
            (act_mirror, "mirror", "Mirror"),
            (w.act_delete, "delete", "Erase"),
        ])
        pan_mod.add_small_stack([
            (w.act_undo, "undo", "Undo"),
            (w.act_redo, "redo", "Redo"),
        ])
        p_home.addWidget(pan_mod)

        # Panel 4: Layers (AutoCAD CLAYER & Properties)
        pan_lay = RibbonPanel("Layers", self)
        lay_container = QtWidgets.QWidget(pan_lay)
        lay_vbox = QtWidgets.QVBoxLayout(lay_container)
        lay_vbox.setContentsMargins(2, 4, 4, 4)
        lay_vbox.setSpacing(4)

        # Layer ComboBox
        self.ribbon_cb_layer = QtWidgets.QComboBox(lay_container)
        self.ribbon_cb_layer.setMinimumWidth(140)
        self.ribbon_cb_layer.setStyleSheet("""
            QComboBox {
                background-color: #171A1E;
                color: #FFFFFF;
                border: 1px solid #384252;
                border-radius: 3px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 500;
            }
            QComboBox:hover { border-color: #007ACC; }
            QComboBox QAbstractItemView {
                background-color: #1E2227;
                color: #FFFFFF;
                selection-background-color: #007ACC;
            }
        """)
        self.ribbon_cb_layer.currentTextChanged.connect(w._on_toolbar_layer_changed)
        lay_vbox.addWidget(self.ribbon_cb_layer)

        # Layer Properties Quick Button
        btn_layer_props = QtWidgets.QToolButton(lay_container)
        btn_layer_props.setText("Layer Properties")
        btn_layer_props.setIcon(AutoCADIcons.get("layer_props", 16))
        btn_layer_props.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        btn_layer_props.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                color: #38BDF8;
                border: 1px solid transparent;
                font-size: 11px;
                text-align: left;
            }
            QToolButton:hover {
                background-color: #353C47;
                border: 1px solid #4C5564;
            }
        """)
        lay_vbox.addWidget(btn_layer_props)

        pan_lay.add_widget(lay_container)
        p_home.addWidget(pan_lay)

        # Panel 5: Clipboard
        pan_clip = RibbonPanel("Clipboard", self)
        pan_clip.add_small_stack([
            (w.act_undo, "undo", "Undo"),
            (w.act_redo, "redo", "Redo"),
            (w.act_select_all, "new_dwg", "Select All"),
        ])
        p_home.addWidget(pan_clip)

        self.panels_stack.addWidget(scroll_home)

        # ==========================================
        # TAB 2: SOLID (3D Modeling & Primitives)
        # ==========================================
        self.tab_bar.addTab("Solid")
        scroll_solid, p_solid = self._create_tab_scroll_page()

        # Panel 1: Primitives
        pan_prim = RibbonPanel("Primitives", self)
        pan_prim.add_large_button(w.act_jig_box, "box", "Box")
        pan_prim.add_small_stack([
            (w.act_jig_cyl, "cylinder", "Cylinder"),
            (w.act_new_sphere, "sphere", "Sphere"),
            (w.act_new_cone, "cone", "Cone"),
        ])
        pan_prim.add_small_stack([
            (w.act_new_pyramid, "pyramid", "Pyramid"),
            (w.act_new_wedge, "wedge", "Wedge"),
            (w.act_new_torus, "torus", "Torus"),
        ])
        p_solid.addWidget(pan_prim)

        # Panel 2: Solid Editing (Boolean, Sweeps & Blends)
        pan_edit = RibbonPanel("Solid Editing", self)
        act_extrude = QtGui.QAction("Extrude", self)
        act_extrude.setToolTip("Extrude 2D curve or face into 3D Solid (AutoCAD EXTRUDE)")
        act_extrude.triggered.connect(lambda: w.console.execute_command("extrude"))
        pan_edit.add_large_button(act_extrude, "extrude", "Extrude")

        act_revolve = QtGui.QAction("Revolve", self)
        act_revolve.setToolTip("Revolve 2D profile around axis (AutoCAD REVOLVE)")
        act_revolve.triggered.connect(lambda: w.console.execute_command("revolve"))
        pan_edit.add_large_button(act_revolve, "revolve", "Revolve")

        act_presspull = QtGui.QAction("Presspull", self)
        act_presspull.setToolTip("Dynamically press or pull planar face/solid (AutoCAD PRESSPULL)")
        act_presspull.triggered.connect(lambda: w.console.execute_command("presspull"))
        pan_edit.add_large_button(act_presspull, "presspull", "Presspull")

        act_union = QtGui.QAction("Union", self)
        act_union.setToolTip("Combine multiple solids into one (AutoCAD UNION)")
        act_union.triggered.connect(lambda: w.console.execute_command("union"))

        act_sub = QtGui.QAction("Subtract", self)
        act_sub.setToolTip("Subtract solid volume from another (AutoCAD SUBTRACT)")
        act_sub.triggered.connect(lambda: w.console.execute_command("subtract"))

        act_inter = QtGui.QAction("Intersect", self)
        act_inter.setToolTip("Keep common overlapping volume (AutoCAD INTERSECT)")
        act_inter.triggered.connect(lambda: w.console.execute_command("intersect"))

        act_sweep = QtGui.QAction("Sweep", self)
        act_sweep.setToolTip("Sweep 2D profile along 3D path curve (AutoCAD SWEEP)")
        act_sweep.triggered.connect(lambda: w.console.execute_command("sweep"))

        act_loft = QtGui.QAction("Loft", self)
        act_loft.setToolTip("Loft smoothly across cross-sections (AutoCAD LOFT)")
        act_loft.triggered.connect(lambda: w.console.execute_command("loft"))

        act_section = QtGui.QAction("Section", self)
        act_section.setToolTip("Cut solid with plane to create 2D cross-section (AutoCAD SECTION)")
        act_section.triggered.connect(lambda: w.console.execute_command("section"))

        act_fillet = QtGui.QAction("Fillet Edge", self)
        act_fillet.setToolTip("Round edges of 3D solid (AutoCAD FILLETEDGE)")
        act_fillet.triggered.connect(lambda: w.console.execute_command("filletedge"))

        act_chamfer = QtGui.QAction("Chamfer Edge", self)
        act_chamfer.setToolTip("Bevel edges of a 3D solid (AutoCAD CHAMFEREDGE)")
        act_chamfer.triggered.connect(lambda: w.console.execute_command("chamferedge"))

        act_slice = QtGui.QAction("Slice", self)
        act_slice.setToolTip("Slice 3D solid with a cutting plane (AutoCAD SLICE)")
        act_slice.triggered.connect(lambda: w.console.execute_command("slice"))

        pan_edit.add_small_stack([
            (act_union, "union", "Union"),
            (act_sub, "subtract", "Subtract"),
            (act_inter, "intersect", "Intersect")
        ])
        pan_edit.add_small_stack([
            (act_sweep, "sweep", "Sweep"),
            (act_loft, "loft", "Loft"),
            (act_section, "section", "Section"),
        ])
        pan_edit.add_small_stack([
            (act_fillet, "fillet", "Fillet Edge"),
            (act_chamfer, "chamfer", "Chamfer"),
            (act_slice, "slice", "Slice"),
        ])
        p_solid.addWidget(pan_edit)

        # Panel 3: 3D Transform
        pan_tf3d = RibbonPanel("3D Transform", self)
        pan_tf3d.add_large_button(w.act_jig_move, "3dmove", "3D Move")
        pan_tf3d.add_small_stack([
            (w.act_jig_rotate3d, "3drotate", "3D Rotate"),
            (w.act_jig_scale3d, "3dscale", "3D Scale"),
        ])
        p_solid.addWidget(pan_tf3d)

        self.panels_stack.addWidget(scroll_solid)

        # ==========================================
        # TAB 3: VISUALIZE (Visual Styles, Views & Cameras)
        # ==========================================
        self.tab_bar.addTab("Visualize")
        scroll_vis, p_vis = self._create_tab_scroll_page()

        # Panel 1: Visual Styles
        pan_vstyles = RibbonPanel("Visual Styles", self)
        vs_container = QtWidgets.QWidget(pan_vstyles)
        vs_vbox = QtWidgets.QVBoxLayout(vs_container)
        vs_vbox.setContentsMargins(2, 4, 4, 4)
        vs_vbox.setSpacing(4)

        self.combo_ribbon_vstyle = QtWidgets.QComboBox(vs_container)
        self.combo_ribbon_vstyle.setMinimumWidth(150)
        self.combo_ribbon_vstyle.addItems([
            "Shaded with Edges",
            "Conceptual",
            "Hidden",
            "Realistic",
            "Shaded",
            "Shades of Gray",
            "Sketchy",
            "Wireframe",
            "X-Ray",
            "2D Wireframe"
        ])
        self.combo_ribbon_vstyle.setStyleSheet("""
            QComboBox {
                background-color: #171A1E;
                color: #FFFFFF;
                border: 1px solid #384252;
                border-radius: 3px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 500;
            }
            QComboBox:hover { border-color: #007ACC; }
        """)
        self.combo_ribbon_vstyle.currentTextChanged.connect(self._on_visual_style_changed)
        vs_vbox.addWidget(self.combo_ribbon_vstyle)

        # LOD Toggles
        btn_lod = QtWidgets.QToolButton(vs_container)
        btn_lod.setDefaultAction(w.act_lod_toggle)
        btn_lod.setStyleSheet("color: #94A3B8; font-size: 10px; border: none; text-align: left;")
        vs_vbox.addWidget(btn_lod)

        pan_vstyles.add_widget(vs_container)
        p_vis.addWidget(pan_vstyles)

        # Panel 2: Views & Orientation
        pan_views = RibbonPanel("Views", self)
        pan_views.add_large_button(w.act_view_iso, "view_iso", "SE Iso")
        pan_views.add_small_stack([
            (w.act_view_top, "view_top", "Top"),
            (w.act_view_front, "view_front", "Front"),
            (w.act_view_right, "view_right", "Right")
        ])
        pan_views.add_small_stack([
            (w.act_view_frame, "zoom_extents", "Extents"),
            (w.act_zoom_in, "undo", "Zoom In"),
            (w.act_zoom_out, "redo", "Zoom Out")
        ])
        p_vis.addWidget(pan_views)

        # Panel 3: Viewports (VPORTS)
        pan_vp = RibbonPanel("Viewports", self)
        pan_vp.add_large_button(w.act_vports_single, "viewports", "Single")
        pan_vp.add_small_stack([
            (w.act_vports_2v, "viewports", "Two: Vert"),
            (w.act_vports_2h, "viewports", "Two: Horiz"),
            (w.act_vports_4, "viewports", "Four Equal")
        ])
        p_vis.addWidget(pan_vp)

        self.panels_stack.addWidget(scroll_vis)

        # ==========================================
        # TAB 4: VIEW & PALETTES
        # ==========================================
        self.tab_bar.addTab("View")
        scroll_view, p_view = self._create_tab_scroll_page()

        # Panel 1: Palettes
        pan_palettes = RibbonPanel("Palettes", self)
        pan_palettes.add_large_button(w.act_props_palette, "props", "Properties")
        p_view.addWidget(pan_palettes)

        # Panel 2: Visibility
        pan_isol = RibbonPanel("Visibility", self)
        pan_isol.add_large_button(w.act_isolate, "view_iso", "Isolate")
        pan_isol.add_small_stack([
            (w.act_hide, "delete", "Hide"),
            (w.act_unisolate, "view_top", "Unisolate")
        ])
        p_view.addWidget(pan_isol)

        # Panel 3: Selection
        pan_sel = RibbonPanel("Selection", self)
        pan_sel.add_small_stack([
            (w.act_select_all, "new_dwg", "Select All"),
            (w.act_deselect_all, "delete", "Deselect"),
            (w.act_pickadd, "move", "PICKADD")
        ])
        p_view.addWidget(pan_sel)

        self.panels_stack.addWidget(scroll_view)

        # ==========================================
        # TAB 5: MANAGE & OUTPUT
        # ==========================================
        self.tab_bar.addTab("Manage")
        scroll_man, p_man = self._create_tab_scroll_page()

        # Panel 1: Applications (APPLOAD)
        pan_app = RibbonPanel("Applications", self)
        pan_app.add_large_button(w.act_appload, "appload", "APPLOAD")
        p_man.addWidget(pan_app)

        # Panel 2: Files & Drawing
        pan_file = RibbonPanel("Drawing & File", self)
        pan_file.add_large_button(w.act_new_dwg, "new_dwg", "New")
        pan_file.add_large_button(w.act_open_dwg, "open_dwg", "Open")
        pan_file.add_large_button(w.act_save_dwg, "save_dwg", "Save DXF")
        p_man.addWidget(pan_file)

        # Panel 3: OpenUSD B-Rep & Exchange
        pan_brep = RibbonPanel("B-Rep Exchange", self)
        act_brepout = QtGui.QAction("BREPOUT", self)
        act_brepout.setToolTip("Export B-Rep solids to OpenUSD (.usda / .usd)")
        act_brepout.triggered.connect(lambda: w.console.execute_command("brepout"))
        act_brepin = QtGui.QAction("BREPIN", self)
        act_brepin.setToolTip("Import OpenUSD (.usda / .usd) B-Rep solids into drawing")
        act_brepin.triggered.connect(lambda: w.console.execute_command("brepin drawing_brep.usda"))
        pan_brep.add_large_button(act_brepout, "save_dwg", "BREPOUT")
        pan_brep.add_large_button(act_brepin, "open_dwg", "BREPIN")
        p_man.addWidget(pan_brep)

        self.panels_stack.addWidget(scroll_man)

    def _on_visual_style_changed(self, style_name: str):
        mapping = {
            "Shaded with Edges": "shaded_edges",
            "Conceptual": "conceptual",
            "Hidden": "hidden",
            "Realistic": "realistic",
            "Shaded": "shaded",
            "Shades of Gray": "gray",
            "Sketchy": "sketchy",
            "Wireframe": "wireframe",
            "X-Ray": "xray",
            "2D Wireframe": "2d_wireframe"
        }
        cmd = mapping.get(style_name, "shaded_edges")
        if hasattr(self.main_win, "viewport"):
            self.main_win.viewport.set_visual_style(cmd)

    def refresh_layers(self):
        """Syncs Ribbon Layer Dropdown with active document's layer table."""
        if not hasattr(self, "ribbon_cb_layer"):
            return
        doc = self.main_win.doc
        curr = getattr(doc, "current_layer", "0")

        self.ribbon_cb_layer.blockSignals(True)
        self.ribbon_cb_layer.clear()
        for lname in doc.layers.keys():
            self.ribbon_cb_layer.addItem(lname)
        if curr in doc.layers:
            self.ribbon_cb_layer.setCurrentText(curr)
        self.ribbon_cb_layer.blockSignals(False)
