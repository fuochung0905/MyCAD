# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD Properties PaletteSet (AutoCAD Ctrl+1 / PROPERTIES)
Pixel-accurate recreation of Autodesk AutoCAD Properties Palette with dynamic schema switching:
- Supports 3D Solid (Box, Cylinder, Sphere) matching user's reference image pixel-for-pixel:
  * Title: "PROPERTIES", Header: "3D Solid"
  * [-] General: Color, Layer, Linetype, Linetype scale, Plot style, Lineweight, Transparency, Hyperlink
  * [-] Geometry: Solid type (Box), Position X/Y/Z, Length, Width, Height, Rotation
  * [-] 3D Visualization: Material
  * [-] Solid History: History, Show History
- Supports Line (Start X/Y/Z, End X/Y/Z, Delta X/Y/Z, Length, Angle)
- Supports Circle (Center X/Y/Z, Radius, Diameter, Circumference, Area)
- Supports Arc (Center X/Y/Z, Radius, Start angle, End angle, Total angle, Length)
- Live bidirectional two-way synchronization with CADDocument and 3D Viewport.
"""

from __future__ import annotations
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from core.document import CADDocument, CADObject
from commands.command_manager import CommandManager
from commands.modify_commands import TranslateCommand, ChangeColorCommand
from core.geometry import (
    create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
    create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
    create_line_mesh, create_circle_mesh, create_arc_mesh,
    create_polyline_mesh, create_rectangle_mesh, create_polygon_mesh,
    create_ellipse_mesh, create_point_mesh
)


class AutoCADNumberCell(QtWidgets.QLineEdit):
    """
    Authentic AutoCAD numeric cell with fixed decimal formatting and commit triggers.
    Displays values formatted to specified decimal places (e.g. 127.0960, 60.6355, 0.00).
    """
    valueChanged = QtCore.Signal(float)

    def __init__(self, decimals: int = 4, default_val: float = 0.0, parent=None):
        super().__init__(parent)
        self.decimals = decimals
        self._val = float(default_val)
        self.setValidator(QtGui.QDoubleValidator(-999999.0, 999999.0, decimals, self))
        self.setStyleSheet("""
            QLineEdit {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                padding: 2px 6px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
            }
            QLineEdit:focus {
                background-color: #262B33;
                border: 1px solid #007ACC;
            }
            QLineEdit:read-only {
                color: #A0AEC0;
            }
        """)
        self.setText(f"{self._val:.{self.decimals}f}")
        self.editingFinished.connect(self._on_commit)

    def setValue(self, val: float):
        self._val = float(val)
        self.setText(f"{self._val:.{self.decimals}f}")

    def value(self) -> float:
        try:
            return float(self.text())
        except ValueError:
            return self._val

    def _on_commit(self):
        try:
            v = float(self.text())
            self._val = v
            self.setText(f"{self._val:.{self.decimals}f}")
            self.valueChanged.emit(self._val)
        except ValueError:
            self.setText(f"{self._val:.{self.decimals}f}")


class AutoCADPropertyRow(QtWidgets.QWidget):
    """
    Renders an authentic AutoCAD 2-column Property Row:
    Left cell: Label with subtle dark background and crisp vertical divider.
    Right cell: Value editor (Cell, ComboBox, or LineEdit) with seamless border.
    """

    def __init__(self, label: str, editor: QtWidgets.QWidget, parent=None):
        super().__init__(parent)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Left label cell (fixed 118px width)
        self.lbl_widget = QtWidgets.QLabel(label, self)
        self.lbl_widget.setFixedWidth(118)
        self.lbl_widget.setStyleSheet("""
            QLabel {
                background-color: #1F2329;
                color: #A0AEC0;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
                padding: 3px 6px;
                border-right: 1px solid #2B3038;
                border-bottom: 1px solid #272C34;
            }
        """)

        # Right editor container
        editor_container = QtWidgets.QFrame(self)
        editor_container.setStyleSheet("""
            QFrame {
                background-color: #16181C;
                border-bottom: 1px solid #272C34;
            }
        """)
        e_layout = QtWidgets.QHBoxLayout(editor_container)
        e_layout.setContentsMargins(0, 0, 0, 0)
        e_layout.setSpacing(0)
        e_layout.addWidget(editor)

        layout.addWidget(self.lbl_widget)
        layout.addWidget(editor_container, stretch=1)
        self.setFixedHeight(23)


class CollapsibleSection(QtWidgets.QWidget):
    """
    AutoCAD-style collapsible section header with [-] / [+] indicator box.
    Matches AutoCAD's dark title bar styling with bold white category name.
    """

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.is_expanded = True
        self._title = title

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header button with [-] box
        self.toggle_btn = QtWidgets.QToolButton(self)
        self.toggle_btn.setStyleSheet("""
            QToolButton {
                border: none;
                background-color: #2B3038;
                color: #FFFFFF;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-weight: bold;
                font-size: 11px;
                text-align: left;
                padding: 4px 6px;
                border-top: 1px solid #383E48;
                border-bottom: 1px solid #1A1D22;
            }
            QToolButton:hover {
                background-color: #353B44;
            }
        """)
        self.toggle_btn.setText(f" -  {title}")
        self.toggle_btn.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Fixed)
        self.toggle_btn.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.toggle_btn.clicked.connect(self.toggle)
        main_layout.addWidget(self.toggle_btn)

        # Content rows container
        self.content_widget = QtWidgets.QWidget(self)
        self.rows_layout = QtWidgets.QVBoxLayout(self.content_widget)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(0)
        main_layout.addWidget(self.content_widget)

    def toggle(self):
        self.is_expanded = not self.is_expanded
        self.content_widget.setVisible(self.is_expanded)
        indicator = " - " if self.is_expanded else " + "
        self.toggle_btn.setText(f"{indicator} {self._title}")

    def add_row(self, label: str, field: QtWidgets.QWidget) -> AutoCADPropertyRow:
        row = AutoCADPropertyRow(label, field, self.content_widget)
        self.rows_layout.addWidget(row)
        return row


class PropertiesPaletteSet(QtWidgets.QWidget):
    """
    Authentic AutoCAD Properties Palette with dynamic entity schema switching.
    Matches AutoCAD's UI hierarchy, typography, colors, and live updates.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.cmd_mgr = cmd_mgr
        self.auto_hide = False
        self._syncing = False

        self._init_ui()

        # Connect document and selection events
        self.doc.add_listener(
            on_selection_changed=self.sync_from_selection,
            on_doc_changed=self.sync_from_selection
        )
        self.sync_from_selection()

    def set_document(self, doc: CADDocument, cmd_mgr: CommandManager):
        """Switches active CADDocument and CommandManager when changing drawing tabs."""
        self.doc = doc
        self.cmd_mgr = cmd_mgr
        self.doc.add_listener(
            on_selection_changed=self.sync_from_selection,
            on_doc_changed=self.sync_from_selection
        )
        self.sync_from_selection()

    def _init_ui(self):
        root_layout = QtWidgets.QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setStyleSheet("background-color: #1B1E23;")

        # 1. AutoCAD Properties Palette Title Bar
        title_bar = QtWidgets.QFrame(self)
        title_bar.setStyleSheet("background-color: #1F2329; border-bottom: 1px solid #14171A; padding: 2px 4px;")
        tb_layout = QtWidgets.QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(6, 2, 4, 2)
        tb_layout.setSpacing(4)

        title_text = QtWidgets.QLabel("PROPERTIES")
        title_text.setStyleSheet("color: #CBD5E1; font-weight: bold; font-family: 'Segoe UI'; font-size: 11px; letter-spacing: 0.5px;")

        self.btn_pin = QtWidgets.QToolButton()
        self.btn_pin.setText("📌")
        self.btn_pin.setToolTip("Auto-Hide Toggle (Ctrl+Shift+P)")
        self.btn_pin.setStyleSheet("QToolButton { border: none; background: transparent; color: #A0AEC0; font-size: 10px; } QToolButton:hover { color: #FFFFFF; }")
        self.btn_pin.clicked.connect(self._toggle_auto_hide)

        btn_close = QtWidgets.QToolButton()
        btn_close.setText("✕")
        btn_close.setToolTip("Close Properties (Ctrl+1)")
        btn_close.setStyleSheet("QToolButton { border: none; background: transparent; color: #A0AEC0; font-size: 10px; } QToolButton:hover { color: #FF4D4F; }")
        btn_close.clicked.connect(self.hide)

        tb_layout.addWidget(title_text)
        tb_layout.addStretch()
        tb_layout.addWidget(self.btn_pin)
        tb_layout.addWidget(btn_close)
        root_layout.addWidget(title_bar)

        # 2. AutoCAD Object Selection Filter Header
        sel_bar = QtWidgets.QFrame(self)
        sel_bar.setStyleSheet("background-color: #252A31; border-bottom: 1px solid #1C2025; padding: 4px 6px;")
        sb_layout = QtWidgets.QVBoxLayout(sel_bar)
        sb_layout.setContentsMargins(4, 4, 4, 4)
        sb_layout.setSpacing(3)

        self.combo_filter = QtWidgets.QComboBox()
        self.combo_filter.setStyleSheet("""
            QComboBox {
                background-color: #16181C;
                color: #FFFFFF;
                border: 1px solid #333942;
                border-radius: 2px;
                padding: 3px 6px;
                font-family: 'Segoe UI';
                font-size: 11px;
                font-weight: 500;
            }
            QComboBox::drop-down { border: none; width: 16px; }
            QComboBox QAbstractItemView {
                background-color: #1F2329;
                color: #FFFFFF;
                selection-background-color: #007ACC;
            }
        """)
        sb_layout.addWidget(self.combo_filter)

        # Quick Select & Pickadd Icons Bar
        tools_row = QtWidgets.QHBoxLayout()
        tools_row.setContentsMargins(0, 0, 0, 0)
        tools_row.setSpacing(4)
        btn_qselect = QtWidgets.QToolButton()
        btn_qselect.setText("🔍")
        btn_qselect.setToolTip("Quick Select (QSELECT)")
        btn_qselect.setStyleSheet("QToolButton { border: 1px solid #2D333C; background: #1F2329; color: #CBD5E1; padding: 1px 4px; font-size: 10px; border-radius: 2px; } QToolButton:hover { border-color: #007ACC; }")

        btn_pickadd = QtWidgets.QToolButton()
        btn_pickadd.setText("📑")
        btn_pickadd.setToolTip("Toggle PICKADD (Cumulative Selection)")
        btn_pickadd.setStyleSheet("QToolButton { border: 1px solid #2D333C; background: #1F2329; color: #CBD5E1; padding: 1px 4px; font-size: 10px; border-radius: 2px; } QToolButton:hover { border-color: #007ACC; }")

        tools_row.addWidget(btn_qselect)
        tools_row.addWidget(btn_pickadd)
        tools_row.addStretch()
        sb_layout.addLayout(tools_row)

        root_layout.addWidget(sel_bar)

        # 3. Scrollable Properties Rollout Body
        scroll = QtWidgets.QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background-color: #1A1D22; border: none; }")

        scroll_content = QtWidgets.QWidget()
        self.sections_layout = QtWidgets.QVBoxLayout(scroll_content)
        self.sections_layout.setContentsMargins(0, 0, 0, 0)
        self.sections_layout.setSpacing(0)

        # ==========================================
        # SECTION 1: General (AutoCAD Exact Format)
        # ==========================================
        self.sec_general = CollapsibleSection("General", scroll_content)

        # 1. Color with Color Swatch Icon
        self.combo_color = QtWidgets.QComboBox()
        self._style_combo(self.combo_color)
        self._init_color_combo_items()
        self.combo_color.currentIndexChanged.connect(self._on_color_combo_changed)
        self.sec_general.add_row("Color", self.combo_color)

        # 2. Layer
        self.combo_layer = QtWidgets.QComboBox()
        self._style_combo(self.combo_layer)
        self.combo_layer.currentTextChanged.connect(self._on_layer_combo_changed)
        self.sec_general.add_row("Layer", self.combo_layer)

        # 3. Linetype
        self.combo_ltype = QtWidgets.QComboBox()
        self._style_combo(self.combo_ltype)
        self.combo_ltype.addItems(["ByLayer", "ByBlock", "Continuous", "DASHED", "CENTER", "HIDDEN"])
        self.sec_general.add_row("Linetype", self.combo_ltype)

        # 4. Linetype scale
        self.spin_ltscale = AutoCADNumberCell(decimals=4, default_val=1.0000)
        self.sec_general.add_row("Linetype scale", self.spin_ltscale)

        # 5. Plot style
        self.combo_plotstyle = QtWidgets.QComboBox()
        self._style_combo(self.combo_plotstyle)
        self.combo_plotstyle.addItems(["ByLayer", "ByBlock", "Normal"])
        self.sec_general.add_row("Plot style", self.combo_plotstyle)

        # 6. Lineweight
        self.combo_lweight = QtWidgets.QComboBox()
        self._style_combo(self.combo_lweight)
        self.combo_lweight.addItems(["ByLayer", "ByBlock", "Default", "0.00 mm", "0.05 mm", "0.15 mm", "0.25 mm", "0.50 mm"])
        self.sec_general.add_row("Lineweight", self.combo_lweight)

        # 7. Transparency
        self.combo_transparency = QtWidgets.QComboBox()
        self._style_combo(self.combo_transparency)
        self.combo_transparency.addItems(["ByLayer", "ByBlock", "0", "25", "50", "75", "90"])
        self.sec_general.add_row("Transparency", self.combo_transparency)

        # 8. Hyperlink
        self.edit_hyperlink = QtWidgets.QLineEdit()
        self._style_input(self.edit_hyperlink)
        self.sec_general.add_row("Hyperlink", self.edit_hyperlink)

        self.sections_layout.addWidget(self.sec_general)

        # ==========================================
        # SECTION 2: Geometry (AutoCAD Dynamic Entity Properties)
        # ==========================================
        self.sec_geom = CollapsibleSection("Geometry", scroll_content)

        # A. 3D Solid Rows (Box, Cylinder, Sphere)
        self.edit_solid_type = QtWidgets.QLineEdit()
        self._style_input(self.edit_solid_type)
        self.edit_solid_type.setReadOnly(True)
        self.row_solid_type = self.sec_geom.add_row("Solid type", self.edit_solid_type)

        self.spin_pos_x = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_pos_x.valueChanged.connect(self._on_pos_changed)
        self.row_pos_x = self.sec_geom.add_row("Position X", self.spin_pos_x)

        self.spin_pos_y = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_pos_y.valueChanged.connect(self._on_pos_changed)
        self.row_pos_y = self.sec_geom.add_row("Position Y", self.spin_pos_y)

        self.spin_pos_z = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_pos_z.valueChanged.connect(self._on_pos_changed)
        self.row_pos_z = self.sec_geom.add_row("Position Z", self.spin_pos_z)

        # Box dimensions: Length (dx), Width (dy), Height (dz)
        self.spin_length = AutoCADNumberCell(decimals=4, default_val=10.0)
        self.spin_length.valueChanged.connect(self._on_dim_changed)
        self.row_length = self.sec_geom.add_row("Length", self.spin_length)

        self.spin_width = AutoCADNumberCell(decimals=4, default_val=10.0)
        self.spin_width.valueChanged.connect(self._on_dim_changed)
        self.row_width = self.sec_geom.add_row("Width", self.spin_width)

        self.spin_height = AutoCADNumberCell(decimals=4, default_val=10.0)
        self.spin_height.valueChanged.connect(self._on_dim_changed)
        self.row_height = self.sec_geom.add_row("Height", self.spin_height)

        self.spin_rotation = AutoCADNumberCell(decimals=2, default_val=0.00)
        self.row_rotation = self.sec_geom.add_row("Rotation", self.spin_rotation)

        # B. 2D Line Rows
        self.spin_line_sx = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_sx.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_sx = self.sec_geom.add_row("Start X", self.spin_line_sx)

        self.spin_line_sy = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_sy.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_sy = self.sec_geom.add_row("Start Y", self.spin_line_sy)

        self.spin_line_sz = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_sz.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_sz = self.sec_geom.add_row("Start Z", self.spin_line_sz)

        self.spin_line_ex = AutoCADNumberCell(decimals=4, default_val=100.0)
        self.spin_line_ex.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_ex = self.sec_geom.add_row("End X", self.spin_line_ex)

        self.spin_line_ey = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_ey.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_ey = self.sec_geom.add_row("End Y", self.spin_line_ey)

        self.spin_line_ez = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_ez.valueChanged.connect(self._on_line_geom_changed)
        self.row_line_ez = self.sec_geom.add_row("End Z", self.spin_line_ez)

        self.spin_line_dx = AutoCADNumberCell(decimals=4, default_val=100.0)
        self.spin_line_dx.setReadOnly(True)
        self.row_line_dx = self.sec_geom.add_row("Delta X", self.spin_line_dx)

        self.spin_line_dy = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_dy.setReadOnly(True)
        self.row_line_dy = self.sec_geom.add_row("Delta Y", self.spin_line_dy)

        self.spin_line_dz = AutoCADNumberCell(decimals=4, default_val=0.0)
        self.spin_line_dz.setReadOnly(True)
        self.row_line_dz = self.sec_geom.add_row("Delta Z", self.spin_line_dz)

        self.spin_line_len = AutoCADNumberCell(decimals=4, default_val=100.0)
        self.spin_line_len.setReadOnly(True)
        self.row_line_len = self.sec_geom.add_row("Length", self.spin_line_len)

        self.spin_line_ang = AutoCADNumberCell(decimals=2, default_val=0.00)
        self.spin_line_ang.setReadOnly(True)
        self.row_line_ang = self.sec_geom.add_row("Angle", self.spin_line_ang)

        # C. 2D Circle Rows
        self.spin_circ_r = AutoCADNumberCell(decimals=4, default_val=25.0)
        self.spin_circ_r.valueChanged.connect(self._on_circle_geom_changed)
        self.row_circ_r = self.sec_geom.add_row("Radius", self.spin_circ_r)

        self.spin_circ_dia = AutoCADNumberCell(decimals=4, default_val=50.0)
        self.spin_circ_dia.valueChanged.connect(self._on_circle_dia_changed)
        self.row_circ_dia = self.sec_geom.add_row("Diameter", self.spin_circ_dia)

        self.spin_circ_circum = AutoCADNumberCell(decimals=4, default_val=157.0796)
        self.spin_circ_circum.setReadOnly(True)
        self.row_circ_circum = self.sec_geom.add_row("Circumference", self.spin_circ_circum)

        self.spin_circ_area = AutoCADNumberCell(decimals=4, default_val=1963.4954)
        self.spin_circ_area.setReadOnly(True)
        self.row_circ_area = self.sec_geom.add_row("Area", self.spin_circ_area)

        # D. 2D Arc Rows
        self.spin_arc_sa = AutoCADNumberCell(decimals=2, default_val=0.00)
        self.spin_arc_sa.valueChanged.connect(self._on_arc_geom_changed)
        self.row_arc_sa = self.sec_geom.add_row("Start angle", self.spin_arc_sa)

        self.spin_arc_ea = AutoCADNumberCell(decimals=2, default_val=180.00)
        self.spin_arc_ea.valueChanged.connect(self._on_arc_geom_changed)
        self.row_arc_ea = self.sec_geom.add_row("End angle", self.spin_arc_ea)

        self.spin_arc_tot = AutoCADNumberCell(decimals=2, default_val=180.00)
        self.spin_arc_tot.setReadOnly(True)
        self.row_arc_tot = self.sec_geom.add_row("Total angle", self.spin_arc_tot)

        self.spin_arc_len = AutoCADNumberCell(decimals=4, default_val=78.5398)
        self.spin_arc_len.setReadOnly(True)
        self.row_arc_len = self.sec_geom.add_row("Arc length", self.spin_arc_len)

        self.sections_layout.addWidget(self.sec_geom)

        # ==========================================
        # SECTION 3: 3D Visualization (AutoCAD 3D Solid only)
        # ==========================================
        self.sec_vis = CollapsibleSection("3D Visualization", scroll_content)

        self.combo_material = QtWidgets.QComboBox()
        self._style_combo(self.combo_material)
        self.combo_material.addItems(["ByLayer", "Global", "Steel (Mild)", "Aluminum 6061", "Polished Chrome", "Cast Iron", "Glass", "Wood (Oak)"])
        self.sec_vis.add_row("Material", self.combo_material)

        self.sections_layout.addWidget(self.sec_vis)

        # ==========================================
        # SECTION 4: Solid History (AutoCAD 3D Solid only)
        # ==========================================
        self.sec_history = CollapsibleSection("Solid History", scroll_content)

        self.combo_history = QtWidgets.QComboBox()
        self._style_combo(self.combo_history)
        self.combo_history.addItems(["None", "Record"])
        self.sec_history.add_row("History", self.combo_history)

        self.combo_show_hist = QtWidgets.QComboBox()
        self._style_combo(self.combo_show_hist)
        self.combo_show_hist.addItems(["No", "Yes"])
        self.sec_history.add_row("Show History", self.combo_show_hist)

        self.sections_layout.addWidget(self.sec_history)

        self.sections_layout.addStretch()
        scroll.setWidget(scroll_content)
        root_layout.addWidget(scroll)

    # --- Styling Helpers ---

    def _style_input(self, widget: QtWidgets.QLineEdit):
        widget.setStyleSheet("""
            QLineEdit {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                padding: 2px 6px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
            }
            QLineEdit:read-only {
                color: #CBD5E1;
            }
        """)

    def _style_combo(self, widget: QtWidgets.QComboBox):
        widget.setStyleSheet("""
            QComboBox {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                padding: 1px 4px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
            }
            QComboBox::drop-down {
                border: none;
                width: 14px;
            }
            QComboBox:hover {
                background-color: #22262D;
            }
            QComboBox QAbstractItemView {
                background-color: #1F2329;
                color: #FFFFFF;
                border: 1px solid #383E48;
                selection-background-color: #007ACC;
            }
        """)

    def _init_color_combo_items(self):
        """Initializes color combo items with AutoCAD square color icons."""
        self.combo_color.clear()
        colors = [
            ("ByLayer", QtGui.QColor(255, 255, 255)),
            ("ByBlock", QtGui.QColor(255, 255, 255)),
            ("Red", QtGui.QColor(255, 0, 0)),
            ("Yellow", QtGui.QColor(255, 255, 0)),
            ("Green", QtGui.QColor(0, 255, 0)),
            ("Cyan", QtGui.QColor(0, 255, 255)),
            ("Blue", QtGui.QColor(0, 0, 255)),
            ("Magenta", QtGui.QColor(255, 0, 255)),
            ("White", QtGui.QColor(255, 255, 255)),
            ("Select Color...", QtGui.QColor(180, 180, 180))
        ]
        for name, qcol in colors:
            pix = QtGui.QPixmap(11, 11)
            pix.fill(qcol)
            icon = QtGui.QIcon(pix)
            self.combo_color.addItem(icon, name)

    def _toggle_auto_hide(self):
        self.auto_hide = not self.auto_hide
        self.btn_pin.setText("📍" if self.auto_hide else "📌")

    def _hide_all_geometry_rows(self):
        """Hides all geometry rows before showing entity-specific rows."""
        # Solid rows
        self.row_solid_type.setVisible(False)
        self.row_pos_x.setVisible(False)
        self.row_pos_y.setVisible(False)
        self.row_pos_z.setVisible(False)
        self.row_length.setVisible(False)
        self.row_width.setVisible(False)
        self.row_height.setVisible(False)
        self.row_rotation.setVisible(False)

        # Line rows
        self.row_line_sx.setVisible(False)
        self.row_line_sy.setVisible(False)
        self.row_line_sz.setVisible(False)
        self.row_line_ex.setVisible(False)
        self.row_line_ey.setVisible(False)
        self.row_line_ez.setVisible(False)
        self.row_line_dx.setVisible(False)
        self.row_line_dy.setVisible(False)
        self.row_line_dz.setVisible(False)
        self.row_line_len.setVisible(False)
        self.row_line_ang.setVisible(False)

        # Circle rows
        self.row_circ_r.setVisible(False)
        self.row_circ_dia.setVisible(False)
        self.row_circ_circum.setVisible(False)
        self.row_circ_area.setVisible(False)

        # Arc rows
        self.row_arc_sa.setVisible(False)
        self.row_arc_ea.setVisible(False)
        self.row_arc_tot.setVisible(False)
        self.row_arc_len.setVisible(False)

        # 3D Sections
        self.sec_vis.setVisible(False)
        self.sec_history.setVisible(False)

    # --- Live Data Synchronization ---

    def sync_from_selection(self):
        """Synchronizes UI fields from the currently selected CAD objects with AutoCAD dynamic schema."""
        if self._syncing:
            return

        self._syncing = True
        try:
            selected = self.doc.get_selected_objects()
            self.combo_filter.blockSignals(True)
            self.combo_filter.clear()
            self._hide_all_geometry_rows()

            if not selected:
                self.combo_filter.addItem("No selection")
                self.setEnabled(False)
            else:
                self.setEnabled(True)
                if len(selected) == 1:
                    obj = selected[0]
                    kind_lower = obj.kind.lower()

                    # Sync General (Common)
                    self.combo_layer.blockSignals(True)
                    self.combo_layer.clear()
                    for l_name in self.doc.layers.keys():
                        self.combo_layer.addItem(l_name)
                    if obj.layer in self.doc.layers:
                        self.combo_layer.setCurrentText(obj.layer)
                    self.combo_layer.blockSignals(False)

                    params = obj.parameters

                    # 1. 3D SOLIDS (Box, Cylinder, Sphere, Cone, Pyramid, Wedge, Torus, Solid)
                    if kind_lower in ("box", "cylinder", "sphere", "cone", "pyramid", "wedge", "torus", "solid", "solid3d", "mesh"):
                        self.combo_filter.addItem("3D Solid")
                        self.sec_vis.setVisible(True)
                        self.sec_history.setVisible(True)

                        self.row_solid_type.setVisible(True)
                        self.edit_solid_type.setText(obj.kind.capitalize())

                        self.row_pos_x.lbl_widget.setText("Position X")
                        self.row_pos_y.lbl_widget.setText("Position Y")
                        self.row_pos_z.lbl_widget.setText("Position Z")
                        self.row_pos_x.setVisible(True)
                        self.row_pos_y.setVisible(True)
                        self.row_pos_z.setVisible(True)
                        self.spin_pos_x.setValue(float(obj.position[0]))
                        self.spin_pos_y.setValue(float(obj.position[1]))
                        self.spin_pos_z.setValue(float(obj.position[2]))

                        if kind_lower == "box":
                            self.row_length.lbl_widget.setText("Length")
                            self.row_width.lbl_widget.setText("Width")
                            self.row_height.lbl_widget.setText("Height")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(True)
                            self.spin_length.setValue(float(params.get("dx", 10.0)))
                            self.spin_width.setValue(float(params.get("dy", 10.0)))
                            self.spin_height.setValue(float(params.get("dz", 10.0)))
                        elif kind_lower == "cylinder":
                            self.row_length.lbl_widget.setText("Radius")
                            self.row_width.lbl_widget.setText("Height")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(False)
                            self.spin_length.setValue(float(params.get("radius", 5.0)))
                            self.spin_width.setValue(float(params.get("height", 20.0)))
                        elif kind_lower == "sphere":
                            self.row_length.lbl_widget.setText("Radius")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(False)
                            self.row_height.setVisible(False)
                            self.spin_length.setValue(float(params.get("radius", 10.0)))
                        elif kind_lower == "cone":
                            self.row_length.lbl_widget.setText("Base Radius")
                            self.row_width.lbl_widget.setText("Top Radius")
                            self.row_height.lbl_widget.setText("Height")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(True)
                            self.spin_length.setValue(float(params.get("radius_base", 10.0)))
                            self.spin_width.setValue(float(params.get("radius_top", 0.0)))
                            self.spin_height.setValue(float(params.get("height", 20.0)))
                        elif kind_lower == "pyramid":
                            self.row_length.lbl_widget.setText("Sides")
                            self.row_width.lbl_widget.setText("Radius")
                            self.row_height.lbl_widget.setText("Height")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(True)
                            self.spin_length.setValue(float(params.get("sides", 4.0)))
                            self.spin_width.setValue(float(params.get("radius", 15.0)))
                            self.spin_height.setValue(float(params.get("height", 25.0)))
                        elif kind_lower == "wedge":
                            self.row_length.lbl_widget.setText("Length")
                            self.row_width.lbl_widget.setText("Width")
                            self.row_height.lbl_widget.setText("Height")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(True)
                            self.spin_length.setValue(float(params.get("dx", 20.0)))
                            self.spin_width.setValue(float(params.get("dy", 10.0)))
                            self.spin_height.setValue(float(params.get("dz", 15.0)))
                        elif kind_lower == "torus":
                            self.row_length.lbl_widget.setText("Torus Radius")
                            self.row_width.lbl_widget.setText("Tube Radius")
                            self.row_length.setVisible(True)
                            self.row_width.setVisible(True)
                            self.row_height.setVisible(False)
                            self.spin_length.setValue(float(params.get("radius_major", 25.0)))
                            self.spin_width.setValue(float(params.get("radius_minor", 6.0)))
                        else:
                            self.row_length.setVisible(False)
                            self.row_width.setVisible(False)
                            self.row_height.setVisible(False)

                        self.row_rotation.setVisible(True)
                        rot_z = float(getattr(obj, "rotation", [0, 0, 0])[2] if hasattr(obj, "rotation") else 0.0)
                        self.spin_rotation.setValue(rot_z)

                    # 2. LINE
                    elif kind_lower == "line":
                        self.combo_filter.addItem("Line")
                        self.row_line_sx.setVisible(True)
                        self.row_line_sy.setVisible(True)
                        self.row_line_sz.setVisible(True)
                        self.row_line_ex.setVisible(True)
                        self.row_line_ey.setVisible(True)
                        self.row_line_ez.setVisible(True)
                        self.row_line_dx.setVisible(True)
                        self.row_line_dy.setVisible(True)
                        self.row_line_dz.setVisible(True)
                        self.row_line_len.setVisible(True)
                        self.row_line_ang.setVisible(True)

                        start = params.get("start", (0.0, 0.0, 0.0))
                        end = params.get("end", (100.0, 0.0, 0.0))
                        if len(obj.mesh.edges) > 0 and "start" not in params:
                            w_edges = obj.get_world_edges()
                            start = tuple(float(x) for x in w_edges[0][0])
                            end = tuple(float(x) for x in w_edges[0][1])

                        dx = float(end[0] - start[0])
                        dy = float(end[1] - start[1])
                        dz = float(end[2] - start[2])
                        length = float(np.linalg.norm([dx, dy, dz]))
                        angle = float(np.degrees(np.arctan2(dy, dx))) % 360.0

                        self.spin_line_sx.setValue(float(start[0]))
                        self.spin_line_sy.setValue(float(start[1]))
                        self.spin_line_sz.setValue(float(start[2]))
                        self.spin_line_ex.setValue(float(end[0]))
                        self.spin_line_ey.setValue(float(end[1]))
                        self.spin_line_ez.setValue(float(end[2]))
                        self.spin_line_dx.setValue(dx)
                        self.spin_line_dy.setValue(dy)
                        self.spin_line_dz.setValue(dz)
                        self.spin_line_len.setValue(length)
                        self.spin_line_ang.setValue(angle)

                    # 3. CIRCLE
                    elif kind_lower == "circle":
                        self.combo_filter.addItem("Circle")
                        self.row_pos_x.lbl_widget.setText("Center X")
                        self.row_pos_y.lbl_widget.setText("Center Y")
                        self.row_pos_z.lbl_widget.setText("Center Z")
                        self.row_pos_x.setVisible(True)
                        self.row_pos_y.setVisible(True)
                        self.row_pos_z.setVisible(True)
                        self.spin_pos_x.setValue(float(obj.position[0]))
                        self.spin_pos_y.setValue(float(obj.position[1]))
                        self.spin_pos_z.setValue(float(obj.position[2]))

                        r = float(params.get("radius", 25.0))
                        circ = float(params.get("circumference", 2.0 * np.pi * r))
                        area = float(params.get("area", np.pi * (r ** 2)))

                        self.row_circ_r.setVisible(True)
                        self.row_circ_dia.setVisible(True)
                        self.row_circ_circum.setVisible(True)
                        self.row_circ_area.setVisible(True)

                        self.spin_circ_r.setValue(r)
                        self.spin_circ_dia.setValue(r * 2.0)
                        self.spin_circ_circum.setValue(circ)
                        self.spin_circ_area.setValue(area)

                    # 4. ARC
                    elif kind_lower == "arc":
                        self.combo_filter.addItem("Arc")
                        self.row_pos_x.lbl_widget.setText("Center X")
                        self.row_pos_y.lbl_widget.setText("Center Y")
                        self.row_pos_z.lbl_widget.setText("Center Z")
                        self.row_pos_x.setVisible(True)
                        self.row_pos_y.setVisible(True)
                        self.row_pos_z.setVisible(True)
                        self.spin_pos_x.setValue(float(obj.position[0]))
                        self.spin_pos_y.setValue(float(obj.position[1]))
                        self.spin_pos_z.setValue(float(obj.position[2]))

                        r = float(params.get("radius", 25.0))
                        sa = float(params.get("start_angle", 0.0))
                        ea = float(params.get("end_angle", 180.0))
                        tot = float(params.get("total_angle", (ea - sa) % 360.0))
                        if tot <= 0:
                            tot += 360.0
                        arc_len = float(params.get("length", np.radians(tot) * r))

                        self.row_circ_r.setVisible(True)
                        self.row_arc_sa.setVisible(True)
                        self.row_arc_ea.setVisible(True)
                        self.row_arc_tot.setVisible(True)
                        self.row_arc_len.setVisible(True)

                        self.spin_circ_r.setValue(r)
                        self.spin_arc_sa.setValue(sa)
                        self.spin_arc_ea.setValue(ea)
                        self.spin_arc_tot.setValue(tot)
                        self.spin_arc_len.setValue(arc_len)

                    else:
                        self.combo_filter.addItem(obj.kind.capitalize())
                        self.row_pos_x.lbl_widget.setText("Position X")
                        self.row_pos_y.lbl_widget.setText("Position Y")
                        self.row_pos_z.lbl_widget.setText("Position Z")
                        self.row_pos_x.setVisible(True)
                        self.row_pos_y.setVisible(True)
                        self.row_pos_z.setVisible(True)
                        self.spin_pos_x.setValue(float(obj.position[0]))
                        self.spin_pos_y.setValue(float(obj.position[1]))
                        self.spin_pos_z.setValue(float(obj.position[2]))

                else:
                    self.combo_filter.addItem(f"All ({len(selected)})")
                    self.row_pos_x.lbl_widget.setText("Position X")
                    self.row_pos_y.lbl_widget.setText("Position Y")
                    self.row_pos_z.lbl_widget.setText("Position Z")
                    self.row_pos_x.setVisible(True)
                    self.row_pos_y.setVisible(True)
                    self.row_pos_z.setVisible(True)
                    mean_pos = np.mean([o.position for o in selected], axis=0)
                    self.spin_pos_x.setValue(float(mean_pos[0]))
                    self.spin_pos_y.setValue(float(mean_pos[1]))
                    self.spin_pos_z.setValue(float(mean_pos[2]))

            self.combo_filter.blockSignals(False)
        finally:
            self._syncing = False

    def _on_pos_changed(self):
        if self._syncing:
            return
        selected = self.doc.get_selected_objects()
        if not selected:
            return
        new_x = self.spin_pos_x.value()
        new_y = self.spin_pos_y.value()
        new_z = self.spin_pos_z.value()

        if len(selected) == 1:
            obj = selected[0]
            dx = new_x - obj.position[0]
            dy = new_y - obj.position[1]
            dz = new_z - obj.position[2]
            if abs(dx) > 1e-4 or abs(dy) > 1e-4 or abs(dz) > 1e-4:
                self.cmd_mgr.execute(TranslateCommand(self.doc, obj.obj_id, dx, dy, dz))

    def _on_dim_changed(self):
        if self._syncing:
            return
        selected = self.doc.get_selected_objects()
        if len(selected) != 1:
            return
        obj = selected[0]
        val1 = self.spin_length.value()
        val2 = self.spin_width.value()
        val3 = self.spin_height.value()

        if obj.kind.lower() == "box":
            obj.mesh = create_box_mesh(val1, val2, val3)
            obj.parameters["dx"] = val1
            obj.parameters["dy"] = val2
            obj.parameters["dz"] = val3
        elif obj.kind.lower() == "cylinder":
            obj.mesh = create_cylinder_mesh(val1, val2)
            obj.parameters["radius"] = val1
            obj.parameters["height"] = val2
        elif obj.kind.lower() == "sphere":
            obj.mesh = create_sphere_mesh(val1)
            obj.parameters["radius"] = val1
        elif obj.kind.lower() == "cone":
            obj.mesh = create_cone_mesh(val1, val2, val3)
            obj.parameters["radius_base"] = val1
            obj.parameters["radius_top"] = val2
            obj.parameters["height"] = val3
        elif obj.kind.lower() == "pyramid":
            obj.mesh = create_pyramid_mesh(int(val1), val2, val3)
            obj.parameters["sides"] = int(val1)
            obj.parameters["radius"] = val2
            obj.parameters["height"] = val3
        elif obj.kind.lower() == "wedge":
            obj.mesh = create_wedge_mesh(val1, val2, val3)
            obj.parameters["dx"] = val1
            obj.parameters["dy"] = val2
            obj.parameters["dz"] = val3
        elif obj.kind.lower() == "torus":
            obj.mesh = create_torus_mesh(val1, val2)
            obj.parameters["radius_major"] = val1
            obj.parameters["radius_minor"] = val2

        self.doc.notify_doc_changed()

    def _on_line_geom_changed(self):
        if self._syncing:
            return
        selected = self.doc.get_selected_objects()
        if len(selected) != 1 or selected[0].kind.lower() != "line":
            return
        obj = selected[0]
        p1 = np.array([self.spin_line_sx.value(), self.spin_line_sy.value(), self.spin_line_sz.value()], dtype=np.float32)
        p2 = np.array([self.spin_line_ex.value(), self.spin_line_ey.value(), self.spin_line_ez.value()], dtype=np.float32)
        dx = float(p2[0] - p1[0])
        dy = float(p2[1] - p1[1])
        dz = float(p2[2] - p1[2])
        length = float(np.linalg.norm([dx, dy, dz]))
        angle = float(np.degrees(np.arctan2(dy, dx))) % 360.0

        obj.mesh = create_line_mesh(p1, p2)
        obj.parameters["start"] = (float(p1[0]), float(p1[1]), float(p1[2]))
        obj.parameters["end"] = (float(p2[0]), float(p2[1]), float(p2[2]))
        obj.parameters["delta_x"] = dx
        obj.parameters["delta_y"] = dy
        obj.parameters["delta_z"] = dz
        obj.parameters["length"] = length
        obj.parameters["angle"] = angle

        self.spin_line_dx.setValue(dx)
        self.spin_line_dy.setValue(dy)
        self.spin_line_dz.setValue(dz)
        self.spin_line_len.setValue(length)
        self.spin_line_ang.setValue(angle)
        self.doc.notify_doc_changed()

    def _on_circle_geom_changed(self):
        if self._syncing:
            return
        selected = self.doc.get_selected_objects()
        if len(selected) != 1 or selected[0].kind.lower() != "circle":
            return
        obj = selected[0]
        r = max(0.001, self.spin_circ_r.value())
        circ = float(2.0 * np.pi * r)
        area = float(np.pi * (r ** 2))
        normal = tuple(float(x) for x in obj.parameters.get("normal", (0.0, 0.0, 1.0)))

        obj.mesh = create_circle_mesh(r, normal=normal)
        obj.parameters["radius"] = r
        obj.parameters["diameter"] = r * 2.0
        obj.parameters["circumference"] = circ
        obj.parameters["area"] = area
        obj.parameters["normal"] = normal

        self.spin_circ_dia.setValue(r * 2.0)
        self.spin_circ_circum.setValue(circ)
        self.spin_circ_area.setValue(area)
        self.doc.notify_doc_changed()

    def _on_circle_dia_changed(self):
        if self._syncing:
            return
        dia = max(0.002, self.spin_circ_dia.value())
        self.spin_circ_r.setValue(dia * 0.5)
        self._on_circle_geom_changed()

    def _on_arc_geom_changed(self):
        if self._syncing:
            return
        selected = self.doc.get_selected_objects()
        if len(selected) != 1 or selected[0].kind.lower() != "arc":
            return
        obj = selected[0]
        r = max(0.001, self.spin_circ_r.value())
        sa = self.spin_arc_sa.value()
        ea = self.spin_arc_ea.value()
        tot = (ea - sa) % 360.0
        if tot <= 0:
            tot += 360.0
        arc_len = float(np.radians(tot) * r)
        normal = tuple(float(x) for x in obj.parameters.get("normal", (0.0, 0.0, 1.0)))

        obj.mesh = create_arc_mesh(r, sa, ea, normal=normal)
        obj.parameters["radius"] = r
        obj.parameters["start_angle"] = sa
        obj.parameters["end_angle"] = ea
        obj.parameters["total_angle"] = tot
        obj.parameters["length"] = arc_len
        obj.parameters["normal"] = normal

        self.spin_arc_tot.setValue(tot)
        self.spin_arc_len.setValue(arc_len)
        self.doc.notify_doc_changed()

    def _on_color_combo_changed(self, idx: int):
        if self._syncing:
            return
        acad_colors = {
            0: (1.0, 1.0, 1.0, 1.0), # ByLayer
            1: (1.0, 1.0, 1.0, 1.0), # ByBlock
            2: (1.0, 0.0, 0.0, 1.0), # Red
            3: (1.0, 1.0, 0.0, 1.0), # Yellow
            4: (0.0, 1.0, 0.0, 1.0), # Green
            5: (0.0, 1.0, 1.0, 1.0), # Cyan
            6: (0.0, 0.0, 1.0, 1.0), # Blue
            7: (1.0, 0.0, 1.0, 1.0), # Magenta
            8: (1.0, 1.0, 1.0, 1.0), # White
        }
        if idx in acad_colors:
            selected = self.doc.get_selected_objects()
            for o in selected:
                self.cmd_mgr.execute(ChangeColorCommand(self.doc, o.obj_id, acad_colors[idx]))
        elif idx == 9:  # Select Color...
            color = QtWidgets.QColorDialog.getColor(parent=self)
            if color.isValid():
                rgba = (color.redF(), color.greenF(), color.blueF(), color.alphaF())
                selected = self.doc.get_selected_objects()
                for o in selected:
                    self.cmd_mgr.execute(ChangeColorCommand(self.doc, o.obj_id, rgba))

    def _on_layer_combo_changed(self, new_layer: str):
        if self._syncing or not new_layer:
            return
        selected = self.doc.get_selected_objects()
        for o in selected:
            o.layer = new_layer
            if new_layer in self.doc.layers:
                o.color = self.doc.layers[new_layer].color
        self.doc.notify_doc_changed()
