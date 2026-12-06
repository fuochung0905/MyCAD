# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD-Grade Viewport Loading Overlay Widget
Displays a modern, sleek loading progress screen over the CAD viewport when opening
large DWG/DXF drawings.

Features:
- Glassmorphism dark aesthetic (#0D1117 / #161B22) with glowing cyan accent (#00D2FF).
- Animated spinning ring / progress indicator.
- File details: Name, Format, CAD Version, and File Size.
- Real-time Stage status ("Đang đọc cơ sở dữ liệu DXF/DWG...", "Đang phân tích Entities...", "Đang tối ưu hóa GPU Buffers...").
- Hardware-smooth QProgressBar with glowing cyan gradient.
- Live entity counter ("12,450 / 25,000 thực thể").
- Blocks ALL mouse, wheel, and keyboard interaction until loading is 100% complete ("load xong mới cho dùng").
- Smooth completion transition & Auto Zoom Extents trigger.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Callable
from PySide6 import QtCore, QtGui, QtWidgets


class CADSpinnerWidget(QtWidgets.QWidget):
    """Smooth rotating circular spinner with glowing AutoCAD cyan gradient."""

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(52, 52)
        self._angle = 0.0

        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._rotate)
        self._timer.start(16)  # ~60 FPS smooth rotation

    def _rotate(self):
        self._angle = (self._angle + 6.0) % 360.0
        self.update()

    def stop(self):
        self._timer.stop()

    def start(self):
        if not self._timer.isActive():
            self._timer.start(16)

    def paintEvent(self, event: QtGui.QPaintEvent):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        cx = rect.width() / 2.0
        cy = rect.height() / 2.0
        radius = min(cx, cy) - 6.0

        # Background track (dim dark ring)
        pen_track = QtGui.QPen(QtGui.QColor(48, 54, 61, 160))
        pen_track.setWidthF(3.5)
        pen_track.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_track)
        painter.drawEllipse(QtCore.QPointF(cx, cy), radius, radius)

        # Spinning glowing cyan arc
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self._angle)

        pen_arc = QtGui.QPen(QtGui.QColor(0, 210, 255))
        pen_arc.setWidthF(4.0)
        pen_arc.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_arc)

        arc_rect = QtCore.QRectF(-radius, -radius, radius * 2.0, radius * 2.0)
        # Draw 100-degree arc
        painter.drawArc(arc_rect, 0, int(100 * 16))

        # Secondary subtle accent arc
        pen_accent = QtGui.QPen(QtGui.QColor(0, 152, 255, 120))
        pen_accent.setWidthF(2.5)
        pen_accent.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_accent)
        painter.drawArc(arc_rect, int(180 * 16), int(45 * 16))

        painter.restore()
        painter.end()


class CADLoadingOverlay(QtWidgets.QWidget):
    """
    AutoCAD-Grade Viewport Loading Overlay.
    Completely covers the viewport container during drawing load operations,
    intercepts all user inputs, and displays real-time loading metrics.
    """

    finished = QtCore.Signal()

    def __init__(self, parent_viewport_container: QtWidgets.QWidget):
        super().__init__(parent_viewport_container)
        self.container = parent_viewport_container

        # Fill parent container completely
        self.setGeometry(parent_viewport_container.rect())
        self.setAutoFillBackground(False)

        # Intercept and block all input events
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)

        # Install event filter to track parent container resizes
        parent_viewport_container.installEventFilter(self)

        self._init_ui()
        self.hide()

    def _init_ui(self):
        # Semi-transparent dark background over the entire viewport
        layout = QtWidgets.QVBoxLayout(self)
        layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(20, 20, 20, 20)

        # Central Card Container
        self.card = QtWidgets.QFrame(self)
        self.card.setObjectName("loadingCard")
        self.card.setFixedWidth(440)
        self.card.setStyleSheet("""
            QFrame#loadingCard {
                background-color: rgba(22, 27, 34, 0.95);
                border: 1.5px solid #00D2FF;
                border-radius: 12px;
            }
        """)

        card_layout = QtWidgets.QVBoxLayout(self.card)
        card_layout.setContentsMargins(28, 24, 28, 24)
        card_layout.setSpacing(14)

        # 1. Header with DWG Badge & File Name
        header_layout = QtWidgets.QHBoxLayout()
        header_layout.setSpacing(12)

        # File format badge (AutoCAD Red / Cyan)
        self.lbl_badge = QtWidgets.QLabel("DWG", self.card)
        self.lbl_badge.setFixedSize(46, 26)
        self.lbl_badge.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.lbl_badge.setStyleSheet("""
            background-color: #E63946;
            color: #FFFFFF;
            font-size: 11px;
            font-weight: bold;
            border-radius: 4px;
            letter-spacing: 1px;
        """)
        header_layout.addWidget(self.lbl_badge)

        # File Name & Version Info
        info_vbox = QtWidgets.QVBoxLayout()
        info_vbox.setSpacing(2)

        self.lbl_filename = QtWidgets.QLabel("Drawing.dwg", self.card)
        self.lbl_filename.setStyleSheet("color: #F0F6FC; font-size: 15px; font-weight: bold;")
        info_vbox.addWidget(self.lbl_filename)

        self.lbl_format_info = QtWidgets.QLabel("AutoCAD Drawing Database", self.card)
        self.lbl_format_info.setStyleSheet("color: #8B949E; font-size: 11px;")
        info_vbox.addWidget(self.lbl_format_info)

        header_layout.addLayout(info_vbox, stretch=1)
        card_layout.addLayout(header_layout)

        # Subtle separator line
        sep = QtWidgets.QFrame(self.card)
        sep.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #30363D; max-height: 1px;")
        card_layout.addWidget(sep)

        # 2. Spinner & Stage Status
        mid_layout = QtWidgets.QHBoxLayout()
        mid_layout.setSpacing(16)

        self.spinner = CADSpinnerWidget(self.card)
        mid_layout.addWidget(self.spinner, alignment=QtCore.Qt.AlignmentFlag.AlignCenter)

        status_vbox = QtWidgets.QVBoxLayout()
        status_vbox.setSpacing(4)

        self.lbl_status = QtWidgets.QLabel("Đang đọc cơ sở dữ liệu bản vẽ...", self.card)
        self.lbl_status.setStyleSheet("color: #E6EDF3; font-size: 13px; font-weight: 500;")
        self.lbl_status.setWordWrap(True)
        status_vbox.addWidget(self.lbl_status)

        self.lbl_entities = QtWidgets.QLabel("Khởi tạo cấu trúc hình học...", self.card)
        self.lbl_entities.setStyleSheet("color: #00D2FF; font-size: 12px; font-family: monospace;")
        status_vbox.addWidget(self.lbl_entities)

        mid_layout.addLayout(status_vbox, stretch=1)
        card_layout.addLayout(mid_layout)

        # 3. Modern Progress Bar with Percentage
        bar_layout = QtWidgets.QVBoxLayout()
        bar_layout.setSpacing(6)

        pct_row = QtWidgets.QHBoxLayout()
        self.lbl_stage = QtWidgets.QLabel("Tiến trình nạp mô hình", self.card)
        self.lbl_stage.setStyleSheet("color: #8B949E; font-size: 11px;")
        pct_row.addWidget(self.lbl_stage)

        self.lbl_pct = QtWidgets.QLabel("0%", self.card)
        self.lbl_pct.setStyleSheet("color: #00E5FF; font-size: 13px; font-weight: bold; font-family: monospace;")
        self.lbl_pct.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        pct_row.addWidget(self.lbl_pct)
        bar_layout.addLayout(pct_row)

        self.progress_bar = QtWidgets.QProgressBar(self.card)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #21262D;
                border: 1px solid #30363D;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0077B6, stop:0.5 #00B4D8, stop:1 #00E5FF);
                border-radius: 3px;
            }
        """)
        bar_layout.addWidget(self.progress_bar)
        card_layout.addLayout(bar_layout)

        # 4. Footer Note
        self.lbl_footer = QtWidgets.QLabel(
            "🔒 Chế độ khóa thao tác trong khi nạp dữ liệu hình học...",
            self.card
        )
        self.lbl_footer.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.lbl_footer.setStyleSheet("color: #6E7681; font-size: 11px; font-style: italic;")
        card_layout.addWidget(self.lbl_footer)

        layout.addWidget(self.card)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Keep overlay sized to exact parent viewport bounds."""
        if watched == self.container and event.type() == QtCore.QEvent.Type.Resize:
            self.setGeometry(self.container.rect())
        return super().eventFilter(watched, event)

    def paintEvent(self, event: QtGui.QPaintEvent):
        """Render semi-transparent frosted dark backdrop over viewport canvas."""
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor(13, 17, 23, 215))
        painter.end()

    # --- Mouse & Keyboard Event Blocking ("Load xong mới cho dùng") ---

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        event.accept()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent):
        event.accept()

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        event.accept()

    def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent):
        event.accept()

    def wheelEvent(self, event: QtGui.QWheelEvent):
        event.accept()

    def keyPressEvent(self, event: QtGui.QKeyEvent):
        event.accept()

    def keyReleaseEvent(self, event: QtGui.QKeyEvent):
        event.accept()

    # --- Public Control API ---

    def show_loading(self, filepath: str, acad_ver: str = ""):
        """Initializes and displays the loading overlay for a drawing file."""
        fname = os.path.basename(filepath)
        ext = os.path.splitext(filepath)[1].upper().replace(".", "")
        if not ext:
            ext = "DWG"

        self.lbl_filename.setText(fname)
        self.lbl_badge.setText(ext)
        if ext == "DXF":
            self.lbl_badge.setStyleSheet("""
                background-color: #0077B6;
                color: #FFFFFF;
                font-size: 11px;
                font-weight: bold;
                border-radius: 4px;
                letter-spacing: 1px;
            """)
        else:
            self.lbl_badge.setStyleSheet("""
                background-color: #E63946;
                color: #FFFFFF;
                font-size: 11px;
                font-weight: bold;
                border-radius: 4px;
                letter-spacing: 1px;
            """)

        # File size display
        size_str = ""
        try:
            sz = os.path.getsize(filepath)
            if sz > 1024 * 1024:
                size_str = f" | {sz / (1024 * 1024):.1f} MB"
            elif sz > 1024:
                size_str = f" | {sz / 1024:.1f} KB"
        except Exception:
            pass

        ver_str = f"{acad_ver}{size_str}" if acad_ver else f"AutoCAD Drawing{size_str}"
        self.lbl_format_info.setText(ver_str)

        self.lbl_status.setText("Đang khởi tạo bộ giải mã DWG/DXF...")
        self.lbl_entities.setText("Đang chuẩn bị luồng đọc Worker Thread...")
        self.progress_bar.setValue(5)
        self.lbl_pct.setText("5%")
        self.lbl_footer.setText("🔒 Chế độ khóa thao tác trong khi nạp dữ liệu hình học...")

        self.spinner.start()
        self.setGeometry(self.container.rect())
        self.show()
        self.raise_()
        self.setFocus()
        QtWidgets.QApplication.processEvents()

    def set_progress(self, pct: float, status_text: str = ""):
        """Updates progress bar, status message and percentage."""
        val = int(max(0, min(100, pct)))
        self.progress_bar.setValue(val)
        self.lbl_pct.setText(f"{val}%")
        if status_text:
            self.lbl_status.setText(status_text)
        QtWidgets.QApplication.processEvents()

    def set_chunk_progress(self, chunk_idx: int, total_count: int, pct: float):
        """Updates live entity count and chunk streaming stats."""
        val = int(max(0, min(100, pct)))
        self.progress_bar.setValue(val)
        self.lbl_pct.setText(f"{val}%")

        cur_count = min(total_count, (chunk_idx + 1) * 1000)
        if total_count > 0:
            self.lbl_entities.setText(f"Đã xử lý: {cur_count:,} / {total_count:,} thực thể")
            self.lbl_status.setText("Đang giải mã và phân mảnh Entities vào VRAM...")
        else:
            self.lbl_entities.setText(f"Đã nạp {cur_count:,} thực thể...")
        QtWidgets.QApplication.processEvents()

    def finish_loading(self, total_entities: int, duration_sec: float, callback: Optional[Callable] = None):
        """
        Transitions to complete state, shows success message,
        and smoothly dismisses overlay after 400ms.
        """
        self.progress_bar.setValue(100)
        self.lbl_pct.setText("100%")
        self.lbl_status.setText("✓ Tải mô hình hoàn tất! Sẵn sàng tương tác.")
        self.lbl_entities.setText(f"Tổng số: {total_entities:,} thực thể ({duration_sec:.2f} giây)")
        self.lbl_footer.setText("🔓 Mở khóa thao tác Viewport...")
        self.spinner.stop()

        # Green accent border on completion
        self.card.setStyleSheet("""
            QFrame#loadingCard {
                background-color: rgba(22, 27, 34, 0.96);
                border: 1.5px solid #2EA043;
                border-radius: 12px;
            }
        """)

        def _do_close():
            self.hide()
            self.finished.emit()
            if callback:
                callback()

        # Hold success card briefly so user sees 100% completion
        QtCore.QTimer.singleShot(350, _do_close)

    def show_error(self, error_message: str):
        """Displays error state if file failed to load."""
        self.spinner.stop()
        self.lbl_status.setText("✕ Tải bản vẽ thất bại")
        self.lbl_entities.setText(error_message[:60])
        self.lbl_footer.setText("Nhấn phím bất kỳ hoặc đóng tab để tiếp tục.")
        self.card.setStyleSheet("""
            QFrame#loadingCard {
                background-color: rgba(22, 27, 34, 0.96);
                border: 1.5px solid #F85149;
                border-radius: 12px;
            }
        """)
        QtCore.QTimer.singleShot(2500, self.hide)
