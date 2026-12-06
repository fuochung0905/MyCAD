# -*- coding: utf-8 -*-
"""
MyCAD Paper Space / Layout View Widget
Implements AutoCAD's authentic Paper Space (Layout1 / Layout2) drafting & print engine:
- ISO A3/A4 White Paper Sheet with multi-layered realistic drop shadow
- Printable margin dashed boundary (AutoCAD standard)
- Solid engineering drawing frame with ISO/ANSI grid reference rulers (1..8, A..F) & centermarks
- Signature AutoCAD Paper Space Drafting Triangle Icon
- Dynamic Floating CAD Viewport entity with AutoCAD grip markers
- AutoCAD View Title Callout (Detail bubble + Title baseline + View scale)
- ANSI/ISO 7200 Engineering Title Block Table (Zero text overlap, auto-scaling typography)
- Real-time 3D model wireframe projection (Isometric axonometric)
- Interactive canvas Zoom (Wheel) and Pan (Middle Mouse / Drag)
"""

from __future__ import annotations
import math
from typing import TYPE_CHECKING
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

if TYPE_CHECKING:
    from core.document import CADDocument


class PaperSpaceWidget(QtWidgets.QWidget):
    """AutoCAD Paper Space drafting & plot preview canvas with interactive zoom & pan."""

    def __init__(self, doc: CADDocument, layout_name: str = "Layout1", parent=None):
        super().__init__(parent)
        self.doc = doc
        self.layout_name = layout_name

        # Paper sheet geometry (Virtual units: 420mm x 297mm ISO A3 Landscape)
        self.sheet_width_mm = 420.0
        self.sheet_height_mm = 297.0
        self.margin_mm = 10.0

        # Viewport frame on paper (mm coordinates on sheet)
        # Sized nicely to leave room for Title Block and View Title Callout
        self.vp_rect_mm = QtCore.QRectF(25.0, 25.0, 370.0, 195.0)

        # Interactive Canvas Navigation
        self.zoom_level: float = 1.0
        self.pan_offset: QtCore.QPointF = QtCore.QPointF(0.0, 0.0)
        self._is_panning: bool = False
        self._last_mouse_pos: QtCore.QPointF = QtCore.QPointF()

        # Offscreen Bitmap Cache for 2D Model Preview (zero-lag pan/zoom on large models)
        self._preview_bitmap: QtGui.QPixmap | None = None
        self._preview_bitmap_dirty: bool = True
        self._preview_bitmap_size: tuple[int, int] = (0, 0)
        self._preview_regen_timer = QtCore.QTimer(self)
        self._preview_regen_timer.setSingleShot(True)
        self._preview_regen_timer.setInterval(120)
        self._preview_regen_timer.timeout.connect(self._on_preview_regen_timeout)

        self.setStyleSheet("background-color: #16181D;")
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

        # Hook doc changes
        self.doc.add_listener(
            on_doc_changed=self.invalidate_preview_cache,
            on_selection_changed=self.invalidate_preview_cache
        )

    def invalidate_preview_cache(self):
        """Marks the cached 2D preview bitmap dirty and schedules a repaint."""
        self._preview_bitmap_dirty = True
        self.update()

    def _on_preview_regen_timeout(self):
        self._preview_bitmap_dirty = True
        self.update()

    def set_document(self, doc: CADDocument):
        self.doc = doc
        self.doc.add_listener(
            on_doc_changed=self.invalidate_preview_cache,
            on_selection_changed=self.invalidate_preview_cache
        )
        self.invalidate_preview_cache()

    def wheelEvent(self, event: QtGui.QWheelEvent):
        """AutoCAD Canvas Zoom: Zooms smoothly into the paper sheet."""
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else (1.0 / 1.15)
        new_zoom = max(0.25, min(8.0, self.zoom_level * factor))

        # Center zoom on mouse position
        mouse_pos = event.position()
        self.pan_offset = mouse_pos - (mouse_pos - self.pan_offset) * (new_zoom / self.zoom_level)
        self.zoom_level = new_zoom
        # Debounce crisp bitmap re-render while blitting cached bitmap immediately
        self._preview_regen_timer.start()
        self.update()
        event.accept()

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if event.button() in (QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.MouseButton.RightButton):
            self._is_panning = True
            self._last_mouse_pos = event.position()
            self.setCursor(QtCore.Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent):
        if self._is_panning:
            delta = event.position() - self._last_mouse_pos
            self._last_mouse_pos = event.position()
            self.pan_offset += delta
            self.update()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        if event.button() in (QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.MouseButton.RightButton):
            self._is_panning = False
            self.setCursor(QtCore.Qt.CursorShape.ArrowCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent):
        if event.button() == QtCore.Qt.MouseButton.MiddleButton:
            # AutoCAD Zoom Extents (Fit Sheet to window)
            self.zoom_level = 1.0
            self.pan_offset = QtCore.QPointF(0.0, 0.0)
            self.update()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def paintEvent(self, event: QtGui.QPaintEvent):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        w = self.width()
        h = self.height()

        # 1. AutoCAD Dark Drafting Workspace Canvas
        painter.fillRect(0, 0, w, h, QtGui.QColor(22, 24, 29))

        # 2. Scale paper sheet to fit widget with margins and interactive zoom/pan
        pad = 35.0
        base_scale = min(max(10.0, w - pad * 2.0) / self.sheet_width_mm,
                         max(10.0, h - pad * 2.0) / self.sheet_height_mm)
        scale = base_scale * self.zoom_level

        sheet_pixel_w = self.sheet_width_mm * scale
        sheet_pixel_h = self.sheet_height_mm * scale

        sheet_x = (w - sheet_pixel_w) / 2.0 + self.pan_offset.x()
        sheet_y = (h - sheet_pixel_h) / 2.0 + self.pan_offset.y()

        sheet_rect = QtCore.QRectF(sheet_x, sheet_y, sheet_pixel_w, sheet_pixel_h)

        # 3. AutoCAD Realistic Soft Drop Shadow (Multi-pass ambient + contact shadow)
        shadow_ambient = sheet_rect.translated(8.0, 8.0)
        painter.fillRect(shadow_ambient, QtGui.QColor(10, 12, 16, 120))
        shadow_contact = sheet_rect.translated(4.0, 4.0)
        painter.fillRect(shadow_contact, QtGui.QColor(12, 14, 18, 160))

        # 4. Pure Crisp White Paper Sheet (AutoCAD Paper Space Standard)
        painter.fillRect(sheet_rect, QtGui.QColor(255, 255, 255))
        painter.setPen(QtGui.QPen(QtGui.QColor(160, 165, 175), 1.0))
        painter.drawRect(sheet_rect)

        # 5. Printable margin (Delicate dashed boundary line)
        margin_px = self.margin_mm * scale
        margin_rect = sheet_rect.adjusted(margin_px, margin_px, -margin_px, -margin_px)
        dashed_pen = QtGui.QPen(QtGui.QColor(195, 200, 208), 1.0, QtCore.Qt.PenStyle.DashLine)
        painter.setPen(dashed_pen)
        painter.drawRect(margin_rect)

        # 6. Solid Engineering Drawing Border with Grid Reference Rulers (1..8, A..F)
        border_px = (self.margin_mm + 5.0) * scale
        border_rect = sheet_rect.adjusted(border_px, border_px, -border_px, -border_px)
        painter.setPen(QtGui.QPen(QtGui.QColor(25, 28, 35), 1.6))
        painter.drawRect(border_rect)

        # Draw ISO/ANSI Grid Reference Coordinates along Border
        self._draw_border_grid_rulers(painter, border_rect, scale)

        # 7. Model Viewport Frame on Paper
        vp_x = sheet_x + self.vp_rect_mm.x() * scale
        vp_y = sheet_y + self.vp_rect_mm.y() * scale
        vp_w = self.vp_rect_mm.width() * scale
        vp_h = self.vp_rect_mm.height() * scale
        vp_rect = QtCore.QRectF(vp_x, vp_y, vp_w, vp_h)

        # Viewport background (pure drafting white, transparent to paper)
        painter.fillRect(vp_rect, QtGui.QColor(252, 253, 255))

        # Viewport border line (AutoCAD subtle cyan-gray boundary)
        painter.setPen(QtGui.QPen(QtGui.QColor(0, 122, 204), 1.2))
        painter.drawRect(vp_rect)

        # AutoCAD Viewport Corner Grip Points (Blue squares)
        self._draw_viewport_grips(painter, vp_rect)

        # 8. Render 2D Isometric Projection Preview of Scene Objects inside Viewport
        self._draw_paper_objects(painter, vp_rect)

        # 9. Viewport WCS Triad inside Viewport (Bottom-left of viewport)
        self._draw_viewport_ucs(painter, vp_rect)

        # 10. AutoCAD Signature Paper Space Drafting Triangle Icon (Bottom-left of sheet)
        self._draw_paper_space_icon(painter, border_rect, scale)

        # 11. AutoCAD View Title Callout (Detail bubble + Baseline + View name + Scale)
        self._draw_view_title_callout(painter, vp_rect, border_rect, scale)

        # 12. Engineering Title Block Table (ANSI/ISO 7200 compliant, zero text overlap)
        self._draw_title_block(painter, border_rect, scale)

        painter.end()

    def _draw_border_grid_rulers(self, painter: QtGui.QPainter, border_rect: QtCore.QRectF, scale: float):
        """Draws ISO 5457 / AutoCAD standard grid reference zones (1..8 along horizontal, A..F along vertical)."""
        painter.save()
        painter.setPen(QtGui.QPen(QtGui.QColor(120, 128, 140), 1.0))
        font = QtGui.QFont("Segoe UI")
        font.setPointSizeF(max(5.0, min(8.0, 6.0 * scale)))
        font.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font)

        tick_len = max(3.0, 4.0 * scale)

        # Horizontal zones (1 to 8)
        cols = 8
        dx = border_rect.width() / cols
        for i in range(cols):
            x = border_rect.left() + i * dx
            x_mid = x + dx * 0.5
            # Top edge
            painter.drawLine(QtCore.QPointF(x, border_rect.top()), QtCore.QPointF(x, border_rect.top() - tick_len))
            painter.drawText(QtCore.QRectF(x_mid - 15, border_rect.top() - 14.0 * scale, 30, 12.0 * scale),
                             QtCore.Qt.AlignmentFlag.AlignCenter, str(i + 1))
            # Bottom edge
            painter.drawLine(QtCore.QPointF(x, border_rect.bottom()), QtCore.QPointF(x, border_rect.bottom() + tick_len))
            painter.drawText(QtCore.QRectF(x_mid - 15, border_rect.bottom() + 2.0 * scale, 30, 12.0 * scale),
                             QtCore.Qt.AlignmentFlag.AlignCenter, str(i + 1))

        # Vertical zones (A to F)
        rows = 6
        labels_y = ["A", "B", "C", "D", "E", "F"]
        dy = border_rect.height() / rows
        for i in range(rows):
            y = border_rect.top() + i * dy
            y_mid = y + dy * 0.5
            lbl = labels_y[i]
            # Left edge
            painter.drawLine(QtCore.QPointF(border_rect.left(), y), QtCore.QPointF(border_rect.left() - tick_len, y))
            painter.drawText(QtCore.QRectF(border_rect.left() - 16.0 * scale, y_mid - 8, 12.0 * scale, 16),
                             QtCore.Qt.AlignmentFlag.AlignCenter, lbl)
            # Right edge
            painter.drawLine(QtCore.QPointF(border_rect.right(), y), QtCore.QPointF(border_rect.right() + tick_len, y))
            painter.drawText(QtCore.QRectF(border_rect.right() + 4.0 * scale, y_mid - 8, 12.0 * scale, 16),
                             QtCore.Qt.AlignmentFlag.AlignCenter, lbl)

        # Centermarks on all 4 sides (ISO crosshair ticks)
        cm_len = max(5.0, 7.0 * scale)
        mid_x = border_rect.center().x()
        mid_y = border_rect.center().y()
        painter.drawLine(QtCore.QPointF(mid_x, border_rect.top()), QtCore.QPointF(mid_x, border_rect.top() - cm_len))
        painter.drawLine(QtCore.QPointF(mid_x, border_rect.bottom()), QtCore.QPointF(mid_x, border_rect.bottom() + cm_len))
        painter.drawLine(QtCore.QPointF(border_rect.left(), mid_y), QtCore.QPointF(border_rect.left() - cm_len, mid_y))
        painter.drawLine(QtCore.QPointF(border_rect.right(), mid_y), QtCore.QPointF(border_rect.right() + cm_len, mid_y))

        painter.restore()

    def _draw_viewport_grips(self, painter: QtGui.QPainter, vp_rect: QtCore.QRectF):
        """Draws subtle AutoCAD blue rectangular grips at viewport corners."""
        painter.save()
        painter.setBrush(QtGui.QBrush(QtGui.QColor(0, 150, 240)))
        painter.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255), 1.0))
        gs = 5.0
        for pt in [vp_rect.topLeft(), vp_rect.topRight(), vp_rect.bottomLeft(), vp_rect.bottomRight()]:
            painter.drawRect(QtCore.QRectF(pt.x() - gs / 2, pt.y() - gs / 2, gs, gs))
        painter.restore()

    def _draw_view_title_callout(self, painter: QtGui.QPainter, vp_rect: QtCore.QRectF, border_rect: QtCore.QRectF, scale: float):
        """Draws the authentic AutoCAD View Title Callout beneath the viewport."""
        painter.save()
        bx = vp_rect.left() + 32.0 * scale
        by = vp_rect.bottom() + 18.0 * scale

        # 1. Circular Detail Bubble on Left
        r = 9.0 * scale
        center = QtCore.QPointF(bx + r, by)
        painter.setPen(QtGui.QPen(QtGui.QColor(25, 28, 35), 1.4))
        painter.setBrush(QtGui.QBrush(QtGui.QColor(245, 248, 252)))
        painter.drawEllipse(center, r, r)

        # Detail number "1" inside bubble
        font_num = QtGui.QFont("Segoe UI")
        font_num.setPointSizeF(max(6.0, 8.0 * scale))
        font_num.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font_num)
        painter.setPen(QtGui.QColor(20, 25, 35))
        painter.drawText(QtCore.QRectF(center.x() - r, center.y() - r, r * 2, r * 2),
                         QtCore.Qt.AlignmentFlag.AlignCenter, "1")

        # 2. Horizontal Divider Baseline extending rightwards without touching title block
        line_start_x = bx + r * 2.0 + 6.0 * scale
        tb_w = 210.0 * scale
        max_end_x = border_rect.right() - tb_w - 12.0 * scale
        line_end_x = min(max_end_x, line_start_x + 115.0 * scale)
        painter.setPen(QtGui.QPen(QtGui.QColor(30, 35, 45), 1.4))
        painter.drawLine(QtCore.QPointF(line_start_x, by), QtCore.QPointF(line_end_x, by))

        avail_text_w = max(50.0, line_end_x - line_start_x)

        # 3. View Name Above Line
        font_title = QtGui.QFont("Segoe UI")
        font_title.setPointSizeF(max(6.0, 7.5 * scale))
        font_title.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font_title)
        painter.setPen(QtGui.QColor(15, 20, 30))
        painter.drawText(QtCore.QRectF(line_start_x + 2.0, by - 14.0 * scale, avail_text_w, 12.0 * scale),
                         QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignBottom,
                         "SE ISOMETRIC VIEW")

        # 4. View Scale Below Line
        font_scale = QtGui.QFont("Segoe UI")
        font_scale.setPointSizeF(max(5.0, 6.5 * scale))
        font_scale.setWeight(QtGui.QFont.Weight.Medium)
        painter.setFont(font_scale)
        painter.setPen(QtGui.QColor(90, 95, 105))
        painter.drawText(QtCore.QRectF(line_start_x + 2.0, by + 2.0 * scale, avail_text_w, 11.0 * scale),
                         QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop,
                         "SCALE: 1:1")

        painter.restore()

    def _draw_paper_space_icon(self, painter: QtGui.QPainter, border_rect: QtCore.QRectF, scale: float):
        """Draws the iconic AutoCAD Paper Space Drafting Triangle at the bottom-left of paper."""
        painter.save()
        ix = border_rect.left() + 15.0 * scale
        iy = border_rect.bottom() - 15.0 * scale
        tri_w = 18.0 * scale
        tri_h = 24.0 * scale

        tri_path = QtGui.QPainterPath()
        tri_path.moveTo(ix, iy)
        tri_path.lineTo(ix + tri_w, iy)
        tri_path.lineTo(ix, iy - tri_h)
        tri_path.closeSubpath()

        # Crisp AutoCAD Paper Space Triangle fill & outline
        painter.setBrush(QtGui.QBrush(QtGui.QColor(238, 242, 248)))
        painter.setPen(QtGui.QPen(QtGui.QColor(30, 35, 45), 1.5))
        painter.drawPath(tri_path)

        # Small interior drafting hole (classic technical set-square look)
        hole_path = QtGui.QPainterPath()
        hx = ix + 3.0 * scale
        hy = iy - 3.0 * scale
        hole_path.moveTo(hx, hy)
        hole_path.lineTo(hx + tri_w * 0.45, hy)
        hole_path.lineTo(hx, hy - tri_h * 0.45)
        hole_path.closeSubpath()
        painter.setBrush(QtGui.QBrush(QtGui.QColor(255, 255, 255)))
        painter.drawPath(hole_path)

        # "PAPER" label beneath icon
        font = QtGui.QFont("Segoe UI")
        font.setPointSizeF(max(5.0, 6.5 * scale))
        font.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QtGui.QColor(70, 75, 85))
        painter.drawText(QtCore.QRectF(ix - 5.0, iy + 2.0 * scale, tri_w + 10.0, 10.0 * scale),
                         QtCore.Qt.AlignmentFlag.AlignCenter, "PAPER")

        painter.restore()

    def render_preview_bitmap(self, width: int, height: int) -> QtGui.QPixmap:
        """Renders the 2D isometric projection of all visible objects into an offscreen QPixmap bitmap."""
        w = max(16, min(2560, int(width)))
        h = max(16, min(2560, int(height)))
        pixmap = QtGui.QPixmap(w, h)
        pixmap.fill(QtGui.QColor(252, 253, 255))

        objs = [o for o in self.doc.get_all_objects() if o.visible]
        if not objs:
            return pixmap

        cos30 = math.cos(math.radians(30))
        sin30 = math.sin(math.radians(30))

        # Vectorized projection per object for high performance on large models
        proj_batches = []
        min_x = float("inf")
        max_x = float("-inf")
        min_y = float("inf")
        max_y = float("-inf")

        for obj in objs:
            edges = obj.get_world_edges()
            if len(edges) == 0:
                continue
            pts = edges.reshape(-1, 3)
            px = (pts[:, 0] - pts[:, 1]) * cos30
            py = pts[:, 2] - (pts[:, 0] + pts[:, 1]) * sin30
            min_x = min(min_x, float(px.min()))
            max_x = max(max_x, float(px.max()))
            min_y = min(min_y, float(py.min()))
            max_y = max(max_y, float(py.max()))
            proj_batches.append((px.reshape(-1, 2), py.reshape(-1, 2), obj.color))

        if not proj_batches or min_x == float("inf"):
            return pixmap

        range_x = max(1.0, max_x - min_x)
        range_y = max(1.0, max_y - min_y)
        mid_x = (min_x + max_x) * 0.5
        mid_y = (min_y + max_y) * 0.5
        scale_fit = min((w * 0.75) / range_x, (h * 0.75) / range_y)
        cx, cy = w * 0.5, h * 0.5

        p = QtGui.QPainter(pixmap)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        for px2, py2, col in proj_batches:
            if col is None or (col[0] > 0.85 and col[1] > 0.85 and col[2] > 0.85):
                c = QtGui.QColor(30, 45, 65)
            else:
                c = QtGui.QColor(int(col[0] * 255), int(col[1] * 255), int(col[2] * 255))
            p.setPen(QtGui.QPen(c, 1.4))
            sx = cx + (px2 - mid_x) * scale_fit
            sy = cy - (py2 - mid_y) * scale_fit
            lines = [QtCore.QLineF(float(sx[i, 0]), float(sy[i, 0]), float(sx[i, 1]), float(sy[i, 1])) for i in range(len(sx))]
            p.drawLines(lines)
        p.end()
        return pixmap

    def _draw_paper_objects(self, painter: QtGui.QPainter, vp_rect: QtCore.QRectF):
        """Draws cached 2D bitmap preview inside the viewport for zero-lag pan/zoom."""
        target_w = max(16, int(round(vp_rect.width())))
        target_h = max(16, int(round(vp_rect.height())))

        need_regen = (
            self._preview_bitmap is None
            or self._preview_bitmap_dirty
            or (not self._preview_regen_timer.isActive() and self._preview_bitmap_size != (target_w, target_h))
        )
        if need_regen:
            self._preview_bitmap = self.render_preview_bitmap(target_w, target_h)
            self._preview_bitmap_size = (target_w, target_h)
            self._preview_bitmap_dirty = False

        if self._preview_bitmap is not None:
            painter.save()
            painter.setClipRect(vp_rect)
            painter.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.drawPixmap(vp_rect.toRect(), self._preview_bitmap)
            painter.restore()

    def _draw_viewport_ucs(self, painter: QtGui.QPainter, vp_rect: QtCore.QRectF):
        """Draws a mini WCS triad at the bottom-left corner of the viewport."""
        ux = vp_rect.left() + 30.0
        uy = vp_rect.bottom() - 30.0
        arm = 20.0
        cos30 = 0.866
        sin30 = 0.5

        painter.save()
        painter.setClipRect(vp_rect)

        # X: (1, 0, 0)
        painter.setPen(QtGui.QPen(QtGui.QColor(220, 50, 50), 1.8))
        painter.drawLine(QtCore.QPointF(ux, uy), QtCore.QPointF(ux + cos30 * arm, uy + sin30 * arm))
        painter.setFont(QtGui.QFont("Segoe UI", 8, QtGui.QFont.Weight.Bold))
        painter.drawText(QtCore.QPointF(ux + cos30 * arm + 3, uy + sin30 * arm + 4), "X")

        # Y: (0, 1, 0)
        painter.setPen(QtGui.QPen(QtGui.QColor(40, 180, 60), 1.8))
        painter.drawLine(QtCore.QPointF(ux, uy), QtCore.QPointF(ux - cos30 * arm, uy + sin30 * arm))
        painter.drawText(QtCore.QPointF(ux - cos30 * arm - 10, uy + sin30 * arm + 4), "Y")

        # Z: (0, 0, 1) -> UP
        painter.setPen(QtGui.QPen(QtGui.QColor(40, 120, 240), 1.8))
        painter.drawLine(QtCore.QPointF(ux, uy), QtCore.QPointF(ux, uy - arm))
        painter.drawText(QtCore.QPointF(ux - 4, uy - arm - 3), "Z")

        painter.restore()

    def _draw_title_block(self, painter: QtGui.QPainter, border_rect: QtCore.QRectF, scale: float):
        """Draws an authentic ISO 7200 / AutoCAD Engineering Title Block with non-overlapping cells."""
        tb_w = 210.0 * scale
        tb_h = 56.0 * scale
        tb_rect = QtCore.QRectF(border_rect.right() - tb_w, border_rect.bottom() - tb_h, tb_w, tb_h)

        painter.fillRect(tb_rect, QtGui.QColor(255, 255, 255))
        painter.setPen(QtGui.QPen(QtGui.QColor(25, 28, 35), 1.6))
        painter.drawRect(tb_rect)

        # Subdivide into 3 clear rows
        r1_h = tb_h * 0.28
        r2_h = tb_h * 0.40
        r3_h = tb_h - r1_h - r2_h

        y1 = tb_rect.top() + r1_h
        y2 = y1 + r2_h

        painter.setPen(QtGui.QPen(QtGui.QColor(40, 45, 55), 1.0))
        painter.drawLine(QtCore.QPointF(tb_rect.left(), y1), QtCore.QPointF(tb_rect.right(), y1))
        painter.drawLine(QtCore.QPointF(tb_rect.left(), y2), QtCore.QPointF(tb_rect.right(), y2))

        # Row 1: Project Name & Rev
        c_proj = QtCore.QRectF(tb_rect.left(), tb_rect.top(), tb_w * 0.68, r1_h)
        c_rev = QtCore.QRectF(tb_rect.left() + tb_w * 0.68, tb_rect.top(), tb_w * 0.32, r1_h)
        painter.drawLine(QtCore.QPointF(c_rev.left(), tb_rect.top()), QtCore.QPointF(c_rev.left(), y1))
        self._draw_cell(painter, c_proj, "PROJECT", "AUTOCAD 3D MECHANICAL DESIGN", base_sz=7.5)
        self._draw_cell(painter, c_rev, "REV", "A.01 (APPROVED)", base_sz=7.5)

        # Row 2: Drawing Title & DWG No.
        c_title = QtCore.QRectF(tb_rect.left(), y1, tb_w * 0.68, r2_h)
        c_dwg = QtCore.QRectF(tb_rect.left() + tb_w * 0.68, y1, tb_w * 0.32, r2_h)
        painter.drawLine(QtCore.QPointF(c_dwg.left(), y1), QtCore.QPointF(c_dwg.left(), y2))
        self._draw_cell(painter, c_title, "DRAWING TITLE", f"{self.layout_name.upper()} - 3D SOLID ASSEMBLY", bold=True, base_sz=9.0)
        self._draw_cell(painter, c_dwg, "DWG NO.", "DWG-2026-001", base_sz=7.5)

        # Row 3: 4 Columns (Scale, Sheet, Status, Date)
        col_w = tb_w / 4.0
        c_scale = QtCore.QRectF(tb_rect.left(), y2, col_w, r3_h)
        c_sheet = QtCore.QRectF(tb_rect.left() + col_w, y2, col_w, r3_h)
        c_status = QtCore.QRectF(tb_rect.left() + col_w * 2, y2, col_w, r3_h)
        c_date = QtCore.QRectF(tb_rect.left() + col_w * 3, y2, col_w, r3_h)

        painter.drawLine(QtCore.QPointF(c_sheet.left(), y2), QtCore.QPointF(c_sheet.left(), tb_rect.bottom()))
        painter.drawLine(QtCore.QPointF(c_status.left(), y2), QtCore.QPointF(c_status.left(), tb_rect.bottom()))
        painter.drawLine(QtCore.QPointF(c_date.left(), y2), QtCore.QPointF(c_date.left(), tb_rect.bottom()))

        self._draw_cell(painter, c_scale, "SCALE", "1:1", base_sz=7.0)
        self._draw_cell(painter, c_sheet, "SHEET", "1 OF 1", base_sz=7.0)
        self._draw_cell(painter, c_status, "STATUS", "APPROVED", base_sz=7.0)
        self._draw_cell(painter, c_date, "DATE", "2026-11-15", base_sz=7.0)

    def _draw_cell(self, painter: QtGui.QPainter, rect: QtCore.QRectF, label: str, val: str, bold: bool = False, base_sz: float = 7.5):
        """Renders an individual table cell with strict boundary clipping and auto-scaling font to prevent text overlap."""
        painter.save()
        painter.setClipRect(rect)
        pad = 4.0

        scale_ratio = max(0.65, min(1.2, rect.height() / 18.0))
        lbl_sz = max(4.5, 5.5 * scale_ratio)
        val_sz = max(5.0, base_sz * scale_ratio)

        # Label (small uppercase grey header)
        painter.setPen(QtGui.QColor(110, 115, 125))
        font_lbl = QtGui.QFont("Segoe UI")
        font_lbl.setPointSizeF(lbl_sz)
        font_lbl.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font_lbl)
        lbl_rect = QtCore.QRectF(rect.left() + pad, rect.top() + 1.0, rect.width() - pad * 2, rect.height() * 0.38)
        painter.drawText(lbl_rect, QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter, label)

        # Value: auto-fit font size if text is too wide for cell
        font_val = QtGui.QFont("Segoe UI")
        font_val.setPointSizeF(val_sz)
        font_val.setWeight(QtGui.QFont.Weight.Bold if bold else QtGui.QFont.Weight.DemiBold)
        painter.setFont(font_val)

        # Auto-shrink font if needed to fit width
        fm = QtGui.QFontMetricsF(font_val)
        avail_w = rect.width() - pad * 2
        while fm.horizontalAdvance(val) > avail_w and val_sz > 4.5:
            val_sz -= 0.5
            font_val.setPointSizeF(val_sz)
            painter.setFont(font_val)
            fm = QtGui.QFontMetricsF(font_val)

        val_rect = QtCore.QRectF(rect.left() + pad, rect.top() + rect.height() * 0.36, avail_w, rect.height() * 0.60)
        painter.setPen(QtGui.QColor(20, 25, 35))
        painter.drawText(val_rect, QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter, val)

        painter.restore()
