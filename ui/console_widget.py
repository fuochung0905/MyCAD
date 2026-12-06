# -*- coding: utf-8 -*-
"""
MyCAD Command Line Console
Provides AutoCAD/Rhino style interactive command prompt, APPLOAD/NETLOAD triggers, and Jig interaction.
"""

from __future__ import annotations
import math
from typing import Callable, Optional
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
try:
    from ..core.document import CADDocument
    from ..commands.command_manager import CommandManager
    from ..commands import (
        CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
        CreateConeCommand, CreatePyramidCommand, CreateWedgeCommand, CreateTorusCommand,
        CreateLineCommand, CreatePolylineCommand, CreateCircleCommand, CreateArcCommand,
        CreateRectangleCommand, CreatePolygonCommand, CreateEllipseCommand, CreatePointCommand,
        DeleteObjectCommand,
        TranslateCommand, RotateCommand, ScaleCommand,
        Rotate3DCommand, Scale3DCommand, Mirror3DCommand,
        UnionCommand, SubtractCommand, IntersectCommand,
        ExtrudeCommand, RevolveCommand, ChamferEdgeCommand,
        CopyObjectCommand, MirrorCommand,
        FilletEdgeCommand, PresspullCommand, SweepCommand, LoftCommand, SectionCommand,
        SliceCommand, ShellCommand,
        CreatePlaneSurfaceCommand, CreateExtrudedSurfaceCommand, CreateRevolvedSurfaceCommand,
        CreateSweptSurfaceCommand, CreateLoftedSurfaceCommand,
        ConvertToSolidCommand, ConvertToSurfaceCommand, ThickenSurfaceCommand,
        OffsetCommand, ExplodeCommand, JoinCommand, TrimCommand, ExtendCommand, BreakCommand,
        ArrayRectCommand, ArrayPolarCommand,
        CreateRayCommand, CreateXlineCommand, CreateSplineCommand, CreateHelixCommand, CreateMlineCommand,
        Create3dPolylineCommand, CreateFaceCommand, CreateSubDMeshCommand,
        CreateHatchCommand, CreateRegionCommand, CreateSolid2dCommand, CreateTraceCommand, CreateWipeoutCommand,
        CreateTextCommand, CreateMTextCommand, CreateDimensionCommand,
        CreateLeaderCommand, CreateMLeaderCommand, CreateToleranceCommand,
        CreateBlockCommand, InsertBlockCommand, CreateMInsertBlockCommand, CreateAttributeDefCommand,
        CreateViewportCommand, CreateCameraCommand, AttachImageCommand, AttachUnderlayCommand,
        CreateTableCommand, CreateLightCommand,
        ExportBrepCommand, ImportBrepCommand
    )
    from ..core.jig import (
        BoxJig, CylinderJig, MoveJig, LineJig, CircleJig, ArcJig, SphereJig,
        ConeJig, PyramidJig, WedgeJig, TorusJig, RectangleJig, PolygonJig, EllipseJig, PolylineJig,
        Rotate3DJig, Scale3DJig, Mirror3DJig,
        ExtrudeJig, PresspullJig, FilletEdgeJig, ChamferEdgeJig, CommandSelectionJig
    )
    from ..core.computation_engine import ComputationEngine
    from ..core.autocad_loader import AutoCADLoader
except (ImportError, ValueError):
    from core.document import CADDocument
    from commands.command_manager import CommandManager
    from commands import (
        CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
        CreateConeCommand, CreatePyramidCommand, CreateWedgeCommand, CreateTorusCommand,
        CreateLineCommand, CreatePolylineCommand, CreateCircleCommand, CreateArcCommand,
        CreateRectangleCommand, CreatePolygonCommand, CreateEllipseCommand, CreatePointCommand,
        DeleteObjectCommand,
        TranslateCommand, RotateCommand, ScaleCommand,
        Rotate3DCommand, Scale3DCommand, Mirror3DCommand,
        UnionCommand, SubtractCommand, IntersectCommand,
        ExtrudeCommand, RevolveCommand, ChamferEdgeCommand,
        CopyObjectCommand, MirrorCommand,
        FilletEdgeCommand, PresspullCommand, SweepCommand, LoftCommand, SectionCommand,
        SliceCommand, ShellCommand,
        CreatePlaneSurfaceCommand, CreateExtrudedSurfaceCommand, CreateRevolvedSurfaceCommand,
        CreateSweptSurfaceCommand, CreateLoftedSurfaceCommand,
        ConvertToSolidCommand, ConvertToSurfaceCommand, ThickenSurfaceCommand,
        OffsetCommand, ExplodeCommand, JoinCommand, TrimCommand, ExtendCommand, BreakCommand,
        ArrayRectCommand, ArrayPolarCommand,
        CreateRayCommand, CreateXlineCommand, CreateSplineCommand, CreateHelixCommand, CreateMlineCommand,
        Create3dPolylineCommand, CreateFaceCommand, CreateSubDMeshCommand,
        CreateHatchCommand, CreateRegionCommand, CreateSolid2dCommand, CreateTraceCommand, CreateWipeoutCommand,
        CreateTextCommand, CreateMTextCommand, CreateDimensionCommand,
        CreateLeaderCommand, CreateMLeaderCommand, CreateToleranceCommand,
        CreateBlockCommand, InsertBlockCommand, CreateMInsertBlockCommand, CreateAttributeDefCommand,
        CreateViewportCommand, CreateCameraCommand, AttachImageCommand, AttachUnderlayCommand,
        CreateTableCommand, CreateLightCommand,
        ExportBrepCommand, ImportBrepCommand
    )
    from core.jig import (
        RevolveJig, SweepJig, LoftJig, SectionJig,
        BoxJig, CylinderJig, MoveJig, LineJig, CircleJig, ArcJig, SphereJig,
        ConeJig, PyramidJig, WedgeJig, TorusJig, RectangleJig, PolygonJig, EllipseJig, PolylineJig,
        Rotate3DJig, Scale3DJig, Mirror3DJig,
        ExtrudeJig, PresspullJig, FilletEdgeJig, ChamferEdgeJig, CommandSelectionJig
    )
    from core.computation_engine import ComputationEngine
    from core.autocad_loader import AutoCADLoader


AUTOCAD_COMMANDS = [
    # 2D Draw Commands
    ("LINE", "L", "Creates straight line segments"),
    ("PLINE", "PL", "Creates 2D/3D polyline entity"),
    ("CIRCLE", "C", "Creates a circle with center and radius"),
    ("ARC", "A", "Creates a 3-point circular arc"),
    ("RECTANG", "REC", "Creates rectangular polyline"),
    ("POLYGON", "POL", "Creates regular equilateral polygon"),
    ("ELLIPSE", "EL", "Creates an ellipse or elliptical arc"),
    ("POINT", "PO", "Creates a 3D point entity"),
    # 3D Solids
    ("BOX", "BOX", "Creates a 3D solid box"),
    ("CYLINDER", "CYL", "Creates a 3D solid cylinder"),
    ("SPHERE", "SPH", "Creates a 3D solid sphere"),
    ("CONE", "CONE", "Creates a 3D solid cone"),
    ("PYRAMID", "PYR", "Creates a 3D solid pyramid"),
    ("WEDGE", "WE", "Creates a 3D solid wedge"),
    ("TORUS", "TOR", "Creates a 3D solid donut torus"),
    # 3D Solid Operations & Booleans
    ("EXTRUDE", "EXT", "Extrudes 2D profile into 3D solid"),
    ("REVOLVE", "REV", "Revolves profile around axis into 3D solid"),
    ("UNION", "UNI", "Combines multiple 3D solids into one"),
    ("SUBTRACT", "SU", "Subtracts secondary solids from base solid"),
    ("INTERSECT", "IN", "Retains common intersecting volume"),
    ("CHAMFEREDGE", "CHA", "Bevels edges of 3D solid primitives"),
    ("FILLETEDGE", "FILLET", "Rounds edges of 3D solid primitives"),
    # Basic Curves
    ("RAY", "RAY", "Creates semi-infinite ray line"),
    ("XLINE", "XL", "Creates infinite construction xline"),
    ("SPLINE", "SPL", "Creates smooth NURBS spline curve"),
    ("HELIX", "HELIX", "Creates 3D spiral helix curve"),
    ("MLINE", "ML", "Creates multiple parallel lines"),
    # Polylines & Meshes
    ("3DPOLY", "3P", "Creates 3D polyline connecting 3D points"),
    ("3DFACE", "3F", "Creates 3- or 4-sided surface face"),
    ("MESH", "MESH", "Creates 3D polygon subdivision mesh"),
    # 2D Filled Geometries
    ("HATCH", "H", "Fills enclosed area with hatch pattern"),
    ("REGION", "REG", "Converts enclosed curves into 2D planar region"),
    ("SOLID2D", "SO", "Creates 2D solid-filled polygon"),
    ("TRACE", "TRACE", "Creates solid lines of specified width"),
    ("WIPEOUT", "WIPEOUT", "Creates polygonal blanking mask"),
    # Annotations & Dimensions
    ("TEXT", "DT", "Creates single-line text entity"),
    ("MTEXT", "T", "Creates multiline formatted text block"),
    ("DIMALIGNED", "DAL", "Creates aligned linear dimension"),
    ("DIMLINEAR", "DLI", "Creates horizontal or vertical dimension"),
    ("DIMRADIUS", "DRA", "Creates radial dimension for circle/arc"),
    ("DIMDIAMETER", "DDI", "Creates diameter dimension for circle/arc"),
    ("DIMANGULAR", "DAN", "Creates angular dimension between lines"),
    ("DIMARC", "DAR", "Creates arc length dimension"),
    ("DIM", "DIM", "AutoCAD dimension creation prompt"),
    ("LEADER", "LEAD", "Creates annotation leader line"),
    ("MLEADER", "MLD", "Creates multileader with annotation note"),
    ("TOLERANCE", "TOL", "Creates GD&T Feature Control Frame"),
    # Blocks & Underlays
    ("BLOCK", "B", "Creates named block definition from objects"),
    ("INSERT", "I", "Inserts block reference instance into drawing"),
    ("MINSERT", "MINS", "Inserts multiple block references in grid array"),
    ("ATTDEF", "ATT", "Defines block attribute tag template"),
    ("MVIEW", "MV", "Creates paper space viewport window"),
    ("CAMERA", "CAM", "Creates 3D perspective camera view"),
    ("IMAGE", "IM", "Attaches or manages raster image reference"),
    ("IMAGEATTACH", "IAT", "Attaches image file to drawing"),
    ("PDFATTACH", "PDF", "Attaches PDF vector underlay"),
    ("TABLE", "TB", "Creates database grid table entity"),
    ("LIGHT", "LIGHT", "Creates point, spot, or directional light"),
    # 3D Surfaces & Operations
    ("PLANESURF", "PSURF", "Creates planar surface patch"),
    ("SURFEXTRUDE", "SEXT", "Extrudes open curve into 3D surface"),
    ("SURFREVOLVE", "SREV", "Revolves open curve into 3D surface"),
    ("SURFSWEEP", "SSW", "Sweeps curve along path into surface"),
    ("SURFLOFT", "SLFT", "Lofts curves into smooth surface"),
    ("CONVTOSOLID", "C2SOL", "Converts surface/mesh to 3D solid"),
    ("CONVTOSURFACE", "C2SURF", "Converts solid/mesh to surface"),
    ("THICKEN", "THICK", "Thickens surface into 3D solid"),
    ("OFFSET", "O", "Offsets curves and objects by distance"),
    ("EXPLODE", "X", "Explodes compound entity into components"),
    ("JOIN", "J", "Joins lines and curves into polyline"),
    ("TRIM", "TR", "Trims objects at cutting edges"),
    ("EXTEND", "EX", "Extends objects to boundary edges"),
    ("BREAK", "BR", "Breaks object at specified points"),
    ("ARRAY", "AR", "Creates rectangular array of objects"),
    ("ARRAYRECT", "ARR", "Rectangular array grid"),
    ("ARRAYPOLAR", "ARP", "Polar circular array around center"),
    # Modify Commands & 3D Manipulations
    ("MOVE", "M", "Moves objects specified distance and direction"),
    ("3DMOVE", "3DM", "Moves objects along 3D axes with interactive Jig"),
    ("MOVE3D", "3DM", "Alias for 3DMOVE"),
    ("ROTATE", "RO", "Rotates objects around base point"),
    ("3DROTATE", "3DR", "Rotates objects around arbitrary 3D axis with Jig"),
    ("ROTATE3D", "3DR", "Alias for 3DROTATE"),
    ("SCALE", "SC", "Enlarges or reduces objects proportionally"),
    ("3DSCALE", "3DS", "Scales objects in 3D about base point with Jig"),
    ("SCALE3D", "3DS", "Alias for 3DSCALE"),
    ("MIRROR", "MI", "Creates mirrored copy of objects"),
    ("MIRROR3D", "3DMI", "Mirrors objects across 3D plane with Jig"),
    ("3DMIRROR", "3DMI", "Alias for MIRROR3D"),
    ("ALIGN", "AL", "Aligns objects with other objects in 2D/3D"),
    ("3DALIGN", "3DAL", "Aligns objects using 3D source/destination points"),
    ("ERASE", "E", "Removes objects from drawing database"),
    ("COPY", "CO", "Copies selected objects with displacement"),
    # Layer & Properties
    ("LAYER", "LA", "Manages layers and layer properties"),
    ("PROPERTIES", "PR", "Opens / closes AutoCAD Properties Palette"),
    ("MATCHPROP", "MA", "Applies properties of selected object to others"),
    # View & Navigation
    ("ZOOM", "Z", "Increases or decreases magnification (E/A/P/W/C)"),
    ("PAN", "P", "Shifts viewport display without changing scale"),
    ("3DORBIT", "3DO", "Rotates 3D view interactively in 3D space"),
    ("3DCORBIT", "3DC", "Continuous 3D orbit with mouse velocity"),
    ("PLAN", "PLAN", "Switches to top-down 2D plan view of WCS"),
    ("VIEW", "V", "Saves and restores named views"),
    ("VSCURRENT", "VS", "Sets the visual style in active viewport"),
    ("SHADEMODE", "SHA", "Sets visual style (2D, Wireframe, Shaded)"),
    ("VPORTS", "VPORTS", "Splits viewport into 1, 2, or 4 tiled viewports"),
    ("UCSICON", "UCS", "Controls visibility and position of UCS icon"),
    ("PERSPECTIVE", "PERSP", "Toggles perspective vs orthographic projection"),
    # Drafting Settings
    ("GRID", "GRID", "Toggles drafting grid display (F7)"),
    ("SNAP", "SNAP", "Restricts cursor movement to grid intervals (F9)"),
    ("ORTHO", "ORTHO", "Constrains cursor movement to axes (F8)"),
    ("POLAR", "POLAR", "Tracks cursor along polar angles (F10)"),
    ("OSNAP", "OSNAP", "Sets running object snap modes (F3)"),
    ("OTRACK", "OTRACK", "Tracks cursor along object snap paths (F11)"),
    ("DUCS", "DUCS", "Dynamic UCS: Aligns to 3D planar faces (F6)"),
    ("DYN", "DYN", "Dynamic Input: Floating heads-up cursor display (F12)"),
    ("CYCLE", "CYCLE", "Selection Cycling: Chooses between overlapping objects"),
    # Document & Tools
    ("NEW", "NEW", "Creates a new clean drawing session"),
    ("OPEN", "OPEN", "Opens an existing drawing file (.dxf, .dwg)"),
    ("SAVE", "SAVE", "Saves current drawing"),
    ("SAVEAS", "SAVEAS", "Saves current drawing with new file name"),
    ("DXFOUT", "DXFOUT", "Exports drawing database to DXF format"),
    ("APPLOAD", "APPLOAD", "Loads user application plugins and scripts"),
    ("HELP", "?", "Displays complete CAD command reference"),
]


class AutoCADCommandSuggestPopup(QtWidgets.QFrame):
    """
    AutoCAD AutoComplete / AutoSuggest Floating Dropdown:
    Displays matched AutoCAD commands, aliases, and descriptions in a sleek dark translucent dropdown.
    """

    command_selected = QtCore.Signal(str)

    def __init__(self, parent_console: ConsoleWidget):
        super().__init__(parent_console.window(), QtCore.Qt.WindowType.ToolTip | QtCore.Qt.WindowType.FramelessWindowHint)
        self.console = parent_console
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setStyleSheet("""
            QFrame {
                background-color: #1F242C;
                border: 1px solid #007ACC;
                border-radius: 4px;
            }
        """)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)

        self.list_widget = QtWidgets.QListWidget(self)
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: transparent;
                border: none;
                color: #FFFFFF;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 11px;
                outline: none;
            }
            QListWidget::item {
                padding: 4px 6px;
                border-bottom: 1px solid #282E37;
            }
            QListWidget::item:hover {
                background-color: #2D3748;
            }
            QListWidget::item:selected {
                background-color: #094771;
                color: #FFFFFF;
            }
        """)
        self.list_widget.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.list_widget)

    def filter_commands(self, text: str):
        q = text.strip().upper()
        if not q or " " in text:
            self.hide()
            return

        matches = []
        for name, alias, desc in AUTOCAD_COMMANDS:
            if name == q or alias == q:
                matches.insert(0, (name, alias, desc, 0))
            elif name.startswith(q) or alias.startswith(q):
                matches.append((name, alias, desc, 1))
            elif q in name or q in desc.upper():
                matches.append((name, alias, desc, 2))

        matches.sort(key=lambda x: x[3])
        if not matches:
            self.hide()
            return

        self.list_widget.clear()
        for name, alias, desc, _ in matches[:7]:
            item = QtWidgets.QListWidgetItem()
            item.setData(QtCore.Qt.ItemDataRole.UserRole, name)
            alias_badge = f"[{alias}]" if alias != name else ""
            item.setText(f"{name:<12} {alias_badge:<7} - {desc}")
            self.list_widget.addItem(item)

        self.list_widget.setCurrentRow(0)

        # Position popup directly above console input_edit
        input_widget = self.console.input_edit
        pos = input_widget.mapToGlobal(QtCore.QPoint(0, 0))
        w = max(420, input_widget.width())
        h = min(210, len(matches[:7]) * 27 + 6)
        self.resize(w, h)
        self.move(pos.x(), pos.y() - h - 3)
        self.show()

    def get_selected_command(self) -> str | None:
        item = self.list_widget.currentItem()
        if item:
            return item.data(QtCore.Qt.ItemDataRole.UserRole)
        return None

    def move_selection(self, delta: int):
        count = self.list_widget.count()
        if count == 0:
            return
        row = (self.list_widget.currentRow() + delta) % count
        self.list_widget.setCurrentRow(row)

    def _on_item_clicked(self, item: QtWidgets.QListWidgetItem):
        cmd = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if cmd:
            self.command_selected.emit(cmd)
            self.hide()


class ConsoleWidget(QtWidgets.QWidget):
    """AutoCAD-like command prompt bar with command history and APPLOAD support."""

    appload_requested = QtCore.Signal()

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.cmd_mgr = cmd_mgr
        self.cmd_history: list[str] = []
        self.history_index = -1
        self.custom_commands: dict[str, Callable[..., None]] = {}

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Output log
        self.log_view = QtWidgets.QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(95)
        self.log_view.setStyleSheet("""
            QPlainTextEdit {
                background-color: #181A1B;
                color: #A9B7C6;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 11px;
                border: 1px solid #333;
            }
        """)
        layout.addWidget(self.log_view)

        # Prompt input row
        input_layout = QtWidgets.QHBoxLayout()
        input_layout.setSpacing(4)

        prompt_lbl = QtWidgets.QLabel("Command:")
        prompt_lbl.setStyleSheet("font-weight: bold; color: #4EC9B0; font-family: Consolas;")
        input_layout.addWidget(prompt_lbl)

        self.input_edit = QtWidgets.QLineEdit()
        self.input_edit.setStyleSheet("""
            QLineEdit {
                background-color: #25282A;
                color: #FFFFFF;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 12px;
                padding: 2px 6px;
                border: 1px solid #444;
            }
        """)
        self.input_edit.returnPressed.connect(self._on_submit)
        self.input_edit.installEventFilter(self)
        input_layout.addWidget(self.input_edit)

        layout.addLayout(input_layout)

        # AutoCAD AutoComplete / Command Suggestions Popup
        self.suggest_popup = AutoCADCommandSuggestPopup(self)
        self.suggest_popup.command_selected.connect(self._on_suggestion_accepted)
        self.input_edit.textChanged.connect(self.suggest_popup.filter_commands)

        st = ComputationEngine.get_status()
        self.log(f"MyCAD Studio initialized. Core Engine: {st['backend']}")
        self.log("Type 'help' for AutoCAD commands, 'core' for C++ engine config, 'appload' for plugins.")

    def _on_suggestion_accepted(self, cmd: str):
        """AutoCAD AutoComplete: Accepted suggestion on click or Enter/Tab."""
        self.input_edit.setText(cmd)
        self._on_submit()

    def set_document(self, doc: CADDocument, cmd_mgr: CommandManager):
        """Switches active CADDocument and CommandManager when changing drawing tabs."""
        self.doc = doc
        self.cmd_mgr = cmd_mgr

    def register_command(self, cmd_name: str, handler: Callable[..., None]):
        """Registers a custom command loaded dynamically from an external plugin."""
        self.custom_commands[cmd_name.lower()] = handler
        self.log(f"CLI: Custom command '{cmd_name}' registered.")

    def log(self, text: str, error: bool = False, success: bool = False):
        color = "#F44747" if error else ("#57D657" if success else "#4EC9B0")
        self.log_view.appendHtml(f"<span style='color: {color};'>&gt; {text}</span>")
        self.log_view.verticalScrollBar().setValue(self.log_view.verticalScrollBar().maximum())

    def eventFilter(self, obj, event):
        if obj == self.input_edit and event.type() == QtCore.QEvent.Type.KeyPress:
            # Handle AutoCAD Command AutoComplete keys if popup is open
            if hasattr(self, "suggest_popup") and self.suggest_popup.isVisible():
                if event.key() == QtCore.Qt.Key.Key_Down:
                    self.suggest_popup.move_selection(1)
                    return True
                elif event.key() == QtCore.Qt.Key.Key_Up:
                    self.suggest_popup.move_selection(-1)
                    return True
                elif event.key() == QtCore.Qt.Key.Key_Tab:
                    sel = self.suggest_popup.get_selected_command()
                    if sel:
                        self.input_edit.setText(sel + " ")
                    self.suggest_popup.hide()
                    return True
                elif event.key() in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter):
                    sel = self.suggest_popup.get_selected_command()
                    if sel and self.input_edit.text().strip().upper() != sel:
                        self.input_edit.setText(sel)
                        self.suggest_popup.hide()
                        self._on_submit()
                        return True
                elif event.key() == QtCore.Qt.Key.Key_Escape:
                    self.suggest_popup.hide()
                    return True

            if event.key() in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter, QtCore.Qt.Key.Key_Space):
                if not self.input_edit.text().strip():
                    main_win = self.window()
                    vp = getattr(main_win, "viewport", None)
                    if vp and vp.active_jig and vp.active_jig.is_active:
                        if hasattr(vp.active_jig, "on_enter"):
                            done = vp.active_jig.on_enter()
                        else:
                            done = vp.active_jig.on_mouse_click(vp.active_jig.preview_pos if hasattr(vp.active_jig, "preview_pos") else np.zeros(3))
                        if done:
                            vp.active_jig = None
                            vp.jig_finished.emit()
                        vp.update()
                        return True
                    self.repeat_last_command()
                    return True
            elif event.key() == QtCore.Qt.Key.Key_Escape:
                if hasattr(self, "suggest_popup"):
                    self.suggest_popup.hide()
                self.input_edit.clear()
                self.history_index = -1
                self.log("*Cancel*")
                main_win = self.window()
                vp = getattr(main_win, "viewport", None)
                if vp:
                    vp.setFocus()
                    vp.keyPressEvent(event)
                return True
            elif event.key() == QtCore.Qt.Key.Key_Up:
                if self.cmd_history and self.history_index > 0:
                    self.history_index -= 1
                    self.input_edit.setText(self.cmd_history[self.history_index])
                elif self.cmd_history and self.history_index == -1:
                    self.history_index = len(self.cmd_history) - 1
                    self.input_edit.setText(self.cmd_history[self.history_index])
                return True
            elif event.key() == QtCore.Qt.Key.Key_Down:
                if self.cmd_history and self.history_index < len(self.cmd_history) - 1:
                    self.history_index += 1
                    self.input_edit.setText(self.cmd_history[self.history_index])
                else:
                    self.history_index = -1
                    self.input_edit.clear()
                return True
        return super().eventFilter(obj, event)

    def repeat_last_command(self):
        """AutoCAD standard: Repeats the last executed command on Enter or Spacebar."""
        if not self.cmd_history:
            return
        last_cmd = self.cmd_history[-1]
        self.log(f"{last_cmd} (Repeat)")
        self.input_edit.setText(last_cmd)
        self._on_submit()

    def execute_command(self, cmd_line: str):
        """Executes a CLI command programmatically."""
        self.input_edit.setText(cmd_line)
        self._on_submit()

    def _on_submit(self):
        if hasattr(self, "suggest_popup"):
            self.suggest_popup.hide()
        text = self.input_edit.text().strip()
        self.input_edit.clear()
        if not text:
            return

        self.cmd_history.append(text)
        self.history_index = -1
        self.log(text)

        parts = text.split()
        cmd = parts[0].lower()
        args = parts[1:]

        main_win = self.window()
        viewport = getattr(main_win, "viewport", None)

        try:
            if cmd == "help":
                self.log("=== Built-in CAD & AutoCAD View Commands ===")
                self.log("  view / newview     -> AutoCAD Named Views (save, restore, list, delete)")
                self.log("  zoom / z [e/a/p/o/c/in/out] -> AutoCAD ZOOM (extents, all, previous, object, center)")
                self.log("  pan / -pan / 3dpan -> AutoCAD real-time and 3D camera pan")
                self.log("  3dorbit / 3dcorbit -> AutoCAD 3D Orbit & Continuous Orbit")
                self.log("  vpoint [x y z]     -> AutoCAD view direction vector")
                self.log("  plan [wcs]         -> AutoCAD top-down plan view + zoom extents")
                self.log("  vscurrent / shademode -> AutoCAD 10 Visual Styles (wireframe, hidden, realistic...)")
                self.log("  vports [1/2v/2h/4] -> AutoCAD multi-viewport tiling configurations")
                self.log("  perspective [0/1]  -> AutoCAD perspective vs orthographic projection")
                self.log("  ucsicon [on/off]   -> AutoCAD 3D UCS icon display toggle")
                self.log("  isolate / hide / unisolate -> AutoCAD object isolation & visibility")
                self.log("  zoomfactor [3-100] -> mouse wheel zoom factor (default 60)")
                self.log("  viewsize           -> viewport height in drawing units")
                self.log("  select [all/p/c/w] -> AutoCAD object selection manager")
                self.log("  pickadd [0/1/2]    -> AutoCAD PICKADD system variable")
                self.log("  grid [on/off]      -> AutoCAD Display Grid (F7)")
                self.log("  snap [on/off/dist] -> AutoCAD Snap Mode: Position Quantization (F9)")
                self.log("  ortho [on/off]     -> AutoCAD Ortho Mode: Direction Constraint (F8)")
                self.log("  polar [on/off/deg] -> AutoCAD Polar Tracking: Angular Constraint (F10)")
                self.log("  osnap [on/off]     -> AutoCAD Object Snap: Geometric Feature Detection (F3)")
                self.log("  otrack [on/off]    -> AutoCAD Object Snap Tracking (F11)")
                self.log("  ducs [on/off]      -> AutoCAD Dynamic UCS: 3D Face Alignment (F6)")
                self.log("  dyn [on/off]       -> AutoCAD Dynamic Input: Floating Cursor HUD (F12)")
                self.log("  cycle [on/off]     -> AutoCAD Selection Cycling (Ctrl+W)")
                self.log("  wp / cp / fence    -> Window Polygon, Crossing Polygon, Fence Selection")
                self.log("  core [cpp/py/bench]-> C++ Native Core vs Python Engine Toggle & Benchmark")
                self.log("  line / circle / arc / box / cylinder / sphere (Interactive 3D Jigs with real-time preview)")
                self.log("  move / delete / undo / redo")
                self.log("  appload / netload  -> open AutoCAD plugin loader")
                if self.custom_commands:
                    self.log(f"=== Plugin Commands: {', '.join(self.custom_commands.keys())} ===")
            elif cmd in ("cls", "clear"):
                self.log_view.clear()
            elif cmd in ("open", "dxfin"):
                if args:
                    fpath = " ".join(args).strip("\"'")
                    if hasattr(main_win, "load_autocad_file"):
                        main_win.load_autocad_file(fpath)
                    else:
                        res = AutoCADLoader.load_file(fpath, self.doc)
                        if res.success:
                            self.log(f"AutoCAD file loaded: '{fpath}' ({res.object_count} entities)", success=True)
                            if viewport:
                                viewport.zoom_extents(animate=True)
                        else:
                            self.log(f"Failed to open file: {res.error_message}", error=True)
                else:
                    if hasattr(main_win, "open_drawing_dialog"):
                        main_win.open_drawing_dialog()
            elif cmd in ("save", "saveas", "dxfout"):
                if args:
                    fpath = " ".join(args).strip("\"'")
                    ok = AutoCADLoader.export_dxf(self.doc, fpath)
                    if ok:
                        self.log(f"Drawing exported to '{fpath}' [OK]", success=True)
                    else:
                        self.log(f"Failed to export drawing to '{fpath}'", error=True)
                else:
                    if hasattr(main_win, "save_drawing_dialog"):
                        main_win.save_drawing_dialog()
            elif cmd in ("layer", "la"):
                self._handle_layer_command(args)
            elif cmd in ("select", "sel", "s"):
                if not args:
                    selected = self.doc.get_selected_objects()
                    self.log(f"SELECT: {len(selected)} objects currently selected.")
                    self.log("Options: [All / Previous (P) / Clear (C) / Window (W) / Crossing]")
                else:
                    sub = args[0].lower()
                    if sub == "all":
                        self.doc.select_all()
                        self.log(f"SELECT ALL: {len(self.doc.get_selected_objects())} objects selected.")
                    elif sub in ("p", "prev", "previous"):
                        self.doc.select_previous()
                        self.log(f"SELECT PREVIOUS: Restored {len(self.doc.get_selected_objects())} objects.")
                    elif sub in ("clear", "c", "none"):
                        self.doc.deselect_all()
                        self.log("SELECT CLEAR: Deselected all objects.")
                    elif sub in ("w", "window"):
                        self.log("WINDOW SELECTION: Drag or click Left-to-Right to enclose objects.")
                    elif sub in ("cross", "crossing"):
                        self.log("CROSSING SELECTION: Drag or click Right-to-Left to cross objects.")
                    else:
                        self.log(f"Unknown SELECT option: '{sub}'. Valid: all, prev, clear, window, crossing.", error=True)
            elif cmd == "pickadd":
                if not args:
                    val = 2 if self.doc.pickadd else 0
                    self.log(f"PICKADD = {val} ({'Cumulative selection enabled' if self.doc.pickadd else 'Replacement selection'})")
                else:
                    v = args[0]
                    if v == "0":
                        self.doc.pickadd = False
                        self.log("PICKADD set to 0 (Each selection replaces previous selection).")
                    elif v in ("1", "2"):
                        self.doc.pickadd = True
                        self.log(f"PICKADD set to {v} (Cumulative selection enabled: objects add to selection set).")
                    else:
                        self.log("Invalid value for PICKADD. Enter 0, 1, or 2.", error=True)
            elif cmd in ("defaultgizmo", "gizmo"):
                if not args:
                    val = getattr(viewport, "default_gizmo", 0) if viewport else 0
                    mode_str = {0: "0 (None - Unified Bounding Box only)", 1: "1 (3D Move Arrows only)", 2: "2 (3D Rotate Rings)"}.get(val, str(val))
                    self.log(f"DEFAULTGIZMO = {mode_str}")
                else:
                    v = args[0].lower()
                    if v in ("0", "none", "off", "box"):
                        if viewport:
                            viewport.default_gizmo = 0
                            viewport.update()
                        self.log("DEFAULTGIZMO set to 0 (No Gizmo - Pure Unified Bounding Box).")
                    elif v in ("1", "move", "arrows"):
                        if viewport:
                            viewport.default_gizmo = 1
                            viewport.update()
                        self.log("DEFAULTGIZMO set to 1 (3D Move Gizmo arrows only).")
                    elif v in ("2", "rotate", "rings"):
                        if viewport:
                            viewport.default_gizmo = 2
                            viewport.update()
                        self.log("DEFAULTGIZMO set to 2 (3D Rotate Gizmo rings).")
                    else:
                        self.log("Invalid value for DEFAULTGIZMO. Enter 0 (Bounding Box only), 1 (Move), or 2 (Rotate).", error=True)
            elif cmd in ("core", "coreconfig", "backend"):
                if not args or args[0].lower() in ("status", "info"):
                    st = ComputationEngine.get_status()
                    self.log("=== MyCAD Core Computation Engine Status ===")
                    self.log(f"  Active Backend: {st['backend']}")
                    self.log(f"  C++ Available:  {st['available']}")
                    self.log(f"  C++ Enabled:    {st['enabled']}")
                    if st.get('version'):
                        self.log(f"  Version:        {st['version']}")
                    if st.get('dll_path'):
                        self.log(f"  DLL Path:       {st['dll_path']}")
                    if st.get('error'):
                        self.log(f"  Notice:         {st['error']}")
                    self.log("Commands: 'core cpp' | 'core python' | 'core benchmark'")
                elif args[0].lower() in ("cpp", "c++", "native"):
                    res = ComputationEngine.set_backend("cpp")
                    self.log(f"Core Engine set to: {res}")
                elif args[0].lower() in ("python", "py", "fallback"):
                    res = ComputationEngine.set_backend("python")
                    self.log(f"Core Engine set to: {res}")
                elif args[0].lower() in ("bench", "benchmark"):
                    self._run_core_benchmark()
                else:
                    self.log(f"Unknown core option '{args[0]}'. Valid: status, cpp, python, benchmark", error=True)
            elif cmd in ("grid",):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.grid_enabled else "OFF"
                        self.log(f"GRID = {s}")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.grid_enabled = True
                        viewport.show_grid = True
                        self.log("<Grid ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.grid_enabled = False
                        viewport.show_grid = False
                        self.log("<Grid OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("snap",):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.snap_enabled else "OFF"
                        self.log(f"SNAP = {s} (Spacing: {viewport.drafting.snap_spacing})")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.snap_enabled = True
                        self.log("<Snap ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.snap_enabled = False
                        self.log("<Snap OFF>")
                    else:
                        try:
                            val = float(args[0])
                            viewport.drafting.snap_spacing = val
                            viewport.drafting.snap_enabled = True
                            self.log(f"SNAP spacing set to {val} <Snap ON>")
                        except ValueError:
                            self.log("Usage: snap [on/off/spacing]", error=True)
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("ortho",):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.ortho_enabled else "OFF"
                        self.log(f"ORTHOMODE = {s}")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.ortho_enabled = True
                        viewport.drafting.polar_enabled = False
                        self.log("<Ortho ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.ortho_enabled = False
                        self.log("<Ortho OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("polar", "polarmode"):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.polar_enabled else "OFF"
                        self.log(f"POLAR = {s} (Angle increment: {viewport.drafting.polar_increment_deg}°)")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.polar_enabled = True
                        viewport.drafting.ortho_enabled = False
                        self.log("<Polar Tracking ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.polar_enabled = False
                        self.log("<Polar Tracking OFF>")
                    else:
                        try:
                            deg = float(args[0])
                            viewport.drafting.polar_increment_deg = deg
                            viewport.drafting.polar_enabled = True
                            viewport.drafting.ortho_enabled = False
                            self.log(f"POLAR angle increment set to {deg}° <Polar Tracking ON>")
                        except ValueError:
                            self.log("Usage: polar [on/off/increment_angle]", error=True)
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("osnap", "objectsnap"):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.osnap_enabled else "OFF"
                        self.log(f"OSNAP = {s}")
                        modes = [k.name for k, v in viewport.drafting.osnap_modes.items() if v]
                        self.log(f"Active Modes: {', '.join(modes)}")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.osnap_enabled = True
                        self.log("<Osnap ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.osnap_enabled = False
                        if hasattr(viewport, "selection_box"):
                            viewport.selection_box.clear_osnap()
                        self.log("<Osnap OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("otrack",):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.otrack_enabled else "OFF"
                        self.log(f"AUTOSNAP (OTRACK) = {s}")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.otrack_enabled = True
                        self.log("<Object Snap Tracking ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.otrack_enabled = False
                        self.log("<Object Snap Tracking OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("ducs", "dynamicucs"):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.ducs_enabled else "OFF"
                        self.log(f"UCSDETECT (DUCS) = {s}")
                    elif args[0].lower() in ("on", "1"):
                        viewport.drafting.ducs_enabled = True
                        self.log("<Dynamic UCS ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.ducs_enabled = False
                        self.log("<Dynamic UCS OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("dyn", "dynmode"):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.dyn_enabled else "OFF"
                        self.log(f"DYNMODE = {s}")
                    elif args[0].lower() in ("on", "1", "2", "3"):
                        viewport.drafting.dyn_enabled = True
                        self.log("<Dynamic Input ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.dyn_enabled = False
                        if hasattr(viewport, "selection_box"):
                            viewport.selection_box.clear_dynamic_input()
                        self.log("<Dynamic Input OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("cycle", "selectioncycling"):
                if viewport and hasattr(viewport, "drafting"):
                    if not args:
                        s = "ON" if viewport.drafting.selection_cycling else "OFF"
                        self.log(f"SELECTIONCYCLING = {s}")
                    elif args[0].lower() in ("on", "1", "2"):
                        viewport.drafting.selection_cycling = True
                        self.log("<Selection Cycling ON>")
                    elif args[0].lower() in ("off", "0"):
                        viewport.drafting.selection_cycling = False
                        self.log("<Selection Cycling OFF>")
                    viewport.drafting_settings_changed.emit()
                    viewport.update()
            elif cmd in ("wp", "windowpolygon"):
                if viewport:
                    viewport.polygon_selection_mode = "WP"
                    viewport.selection_box.start_polygon_selection(is_window=True)
                    self.log("WINDOW POLYGON (WP) Selection: Click vertices on canvas, Enter or Right-click to finish.")
            elif cmd in ("cp", "crossingpolygon"):
                if viewport:
                    viewport.polygon_selection_mode = "CP"
                    viewport.selection_box.start_polygon_selection(is_window=False)
                    self.log("CROSSING POLYGON (CP) Selection: Click vertices on canvas, Enter or Right-click to finish.")
            elif cmd in ("fence", "f"):
                if viewport:
                    viewport.polygon_selection_mode = "F"
                    viewport.selection_box.start_fence_selection()
                    self.log("FENCE (F) Selection: Click line vertices through objects, Enter or Right-click to finish.")
            elif cmd in ("zoom", "z", "ze", "zoomextents", "zoomextend"):
                if not viewport:
                    self.log("No active viewport for ZOOM", error=True)
                elif cmd in ("ze", "zoomextents", "zoomextend"):
                    viewport.zoom_extents(animate=False)
                    self.log("ZOOM EXTENTS: Displaying drawing extents.")
                elif not args:
                    self.log("ZOOM: [All (A) / Extents (E) / Previous (P) / Object (O) / Center (C) / In / Out / Window (W) / Scale]:")
                else:
                    opt = args[0].lower()
                    if opt in ("e", "extents", "ext", "extend"):
                        viewport.zoom_extents(animate=False)
                        self.log("ZOOM EXTENTS: Displaying drawing extents.")
                    elif opt in ("a", "all"):
                        viewport.zoom_extents(animate=False)
                        self.log("ZOOM ALL: Displaying entire drawing space.")
                    elif opt in ("p", "prev", "previous"):
                        ok = viewport.zoom_previous()
                        if ok:
                            self.log("ZOOM PREVIOUS: Restored previous view.")
                        else:
                            self.log("No previous view in history.", error=True)
                    elif opt in ("s", "select", "selection", "o", "object"):
                        selected = self.doc.get_selected_objects()
                        if selected:
                            viewport.zoom_extents(animate=False, objects=selected)
                            self.log("ZOOM OBJECT: Centering on selected object(s).")
                        else:
                            self.log("No objects selected for ZOOM OBJECT.", error=True)
                    elif opt in ("c", "center"):
                        try:
                            cx = float(args[1]) if len(args) > 1 else viewport.target[0]
                            cy = float(args[2]) if len(args) > 2 else viewport.target[1]
                            cz = float(args[3]) if len(args) > 3 else viewport.target[2]
                            h = float(args[4]) if len(args) > 4 else None
                            viewport.zoom_center((cx, cy, cz), h)
                            self.log(f"ZOOM CENTER: View centered on ({cx:.1f}, {cy:.1f}, {cz:.1f}).")
                        except ValueError:
                            self.log("Invalid coordinates for ZOOM CENTER.", error=True)
                    elif opt in ("in", "i"):
                        viewport.zoom_by_factor(0.70)
                        self.log("ZOOM IN: View zoomed in.")
                    elif opt in ("out", "o"):
                        viewport.zoom_by_factor(1.40)
                        self.log("ZOOM OUT: View zoomed out.")
                    elif opt in ("w", "window"):
                        self.log("ZOOM WINDOW: Use mouse box selection on canvas.")
                    else:
                        clean_opt = opt.rstrip("xX")
                        try:
                            sc = float(clean_opt)
                            if sc > 0:
                                viewport.zoom_by_factor(1.0 / sc)
                                self.log(f"ZOOM SCALE: Scaled view by {sc}x.")
                            else:
                                self.log("Scale factor must be positive.", error=True)
                        except ValueError:
                            self.log(f"Unknown ZOOM option: '{opt}'. Valid: all, extents, previous, object, center, in, out, window, scale.", error=True)
            elif cmd in ("view", "views", "newview"):
                if not viewport:
                    self.log("No active viewport for VIEW", error=True)
                elif cmd == "newview":
                    name = args[0] if args else "View1"
                    nv = viewport.save_named_view(name)
                    self.log(f"NEWVIEW: Saved view '{nv.name}'.")
                elif not args:
                    named = viewport.get_named_views()
                    self.log("=== AutoCAD VIEW Manager ===")
                    self.log(f"Saved Views ({len(named)}): {', '.join(named) if named else 'None'}")
                    self.log("Options: [Save <name> / Restore <name> / Delete <name> / List / Top / Front / Iso]")
                else:
                    sub = args[0].lower()
                    if sub in ("s", "save"):
                        name = args[1] if len(args) > 1 else "View1"
                        nv = viewport.save_named_view(name)
                        self.log(f"VIEW SAVE: Saved current view as '{nv.name}'.")
                    elif sub in ("r", "restore"):
                        name = args[1] if len(args) > 1 else ""
                        if not name:
                            self.log("Specify view name to restore.", error=True)
                        elif viewport.restore_named_view(name):
                            self.log(f"VIEW RESTORE: Restored view '{name}'.")
                        else:
                            self.log(f"Named view '{name}' not found.", error=True)
                    elif sub in ("d", "del", "delete"):
                        name = args[1] if len(args) > 1 else ""
                        if viewport.delete_named_view(name):
                            self.log(f"VIEW DELETE: Deleted view '{name}'.")
                        else:
                            self.log(f"Named view '{name}' not found.", error=True)
                    elif sub in ("list", "?", "l"):
                        named = viewport.get_named_views()
                        self.log(f"Saved Named Views: {', '.join(named) if named else 'None'}")
                    elif sub in ("top", "bottom", "left", "right", "front", "back", "iso", "isometric", "se_iso", "sw_iso", "ne_iso", "nw_iso"):
                        viewport.set_named_view(sub, zoom_extents=True)
                        self.log(f"VIEW: Switched to {sub.upper()} view.")
                    else:
                        if viewport.restore_named_view(sub):
                            self.log(f"VIEW RESTORE: Restored view '{sub}'.")
                        else:
                            self.log(f"Unknown VIEW option or view name '{sub}'.", error=True)
            elif cmd == "vpoint":
                if not viewport:
                    self.log("No active viewport for VPOINT", error=True)
                elif not args:
                    self.log("VPOINT: Enter view direction vector [X Y Z] (e.g. 'vpoint 1 -1 1' or 'vpoint 0 1 0').")
                else:
                    try:
                        vx = float(args[0])
                        vy = float(args[1]) if len(args) > 1 else 0.0
                        vz = float(args[2]) if len(args) > 2 else 0.0
                        viewport.set_vpoint(vx, vy, vz)
                        self.log(f"VPOINT: View vector set to ({vx}, {vy}, {vz}).")
                    except ValueError:
                        self.log("Invalid vector components for VPOINT.", error=True)
            elif cmd in ("pan", "-pan", "3dpan"):
                if not viewport:
                    self.log("No active viewport for PAN", error=True)
                elif not args:
                    self.log("PAN: Click and drag Middle Mouse Button (wheel) to pan in real-time. Or use '-pan dx dy [dz]'.")
                else:
                    try:
                        dx = float(args[0])
                        dy = float(args[1]) if len(args) > 1 else 0.0
                        dz = float(args[2]) if len(args) > 2 else 0.0
                        viewport.pan_3d(dx, dy, dz)
                        self.log(f"PAN: Displaced camera by ({dx:.1f}, {dy:.1f}, {dz:.1f}).")
                    except ValueError:
                        self.log("Invalid coordinates for PAN.", error=True)
            elif cmd in ("orbit", "3dorbit", "3dcorbit", "3dforbit"):
                if not viewport:
                    self.log("No active viewport for ORBIT", error=True)
                elif cmd == "3dcorbit" or (args and args[0].lower() in ("c", "continuous")):
                    if cmd == "3dcorbit":
                        v_az = float(args[0]) if args else 0.8
                    else:
                        v_az = float(args[1]) if len(args) > 1 else 0.8
                    viewport.start_continuous_orbit(v_az=v_az)
                    self.log(f"3DCORBIT: Continuous Orbit activated (speed={v_az}). Press Esc or click to stop.")
                else:
                    self.log("3DORBIT: Hold Shift + MMB (or Drag Right Mouse Button) to orbit around model or selected object.")
            elif cmd == "3dswivel":
                if not viewport:
                    self.log("No active viewport for 3DSWIVEL", error=True)
                elif len(args) >= 2:
                    try:
                        yaw = float(args[0])
                        pitch = float(args[1])
                        viewport.swivel(yaw, pitch)
                        self.log(f"3DSWIVEL: Look-around swivel adjusted by ({yaw}°, {pitch}°).")
                    except ValueError:
                        self.log("Invalid angles for 3DSWIVEL.", error=True)
                else:
                    self.log("3DSWIVEL: Enter [yaw] [pitch] angles in degrees.")
            elif cmd in ("visualstyles", "vscurrent", "shademode"):
                if not viewport:
                    self.log("No active viewport for VISUALSTYLES", error=True)
                elif not args:
                    self.log(f"VSCURRENT = {viewport.visual_style.upper()}")
                    self.log("Available styles: 2d_wireframe, wireframe, hidden, conceptual, shaded, shaded_edges, shades_of_gray, sketchy, xray, realistic")
                else:
                    st = args[0].lower()
                    viewport.set_visual_style(st)
                    self.log(f"VSCURRENT: Visual style set to {viewport.visual_style.upper()}.")
            elif cmd in ("isolines", "iso"):
                try:
                    from core.occt_api import OcctEngine
                    if not args:
                        self.log(f"ISOLINES = {OcctEngine.ISOLINES_COUNT} (So duong sinh day tren mat cong 3D Solid)")
                    else:
                        val = max(0, min(128, int(args[0])))
                        OcctEngine.ISOLINES_COUNT = val
                        self.log(f"ISOLINES = {val}. Dang cap nhat lai luoi hien thi 3D...", success=True)
                        selected = self.doc.get_selected_objects()
                        target_objs = selected if selected else self.doc.get_all_objects()
                        from core.kernel_bridge import occt_to_meshdata
                        updated = 0
                        for obj in target_objs:
                            if getattr(obj, "brep", None) is not None:
                                new_mesh = occt_to_meshdata(obj.brep)
                                if new_mesh:
                                    obj.mesh = new_mesh
                                    updated += 1
                        if viewport:
                            viewport.update()
                        if updated > 0:
                            self.log(f"ISOLINES: Da lam moi {updated} doi tuong 3D voi {val} duong sinh.", success=True)
                except Exception as e:
                    self.log(f"ISOLINES error: {e}", error=True)
            elif cmd in ("facetres", "facet"):
                try:
                    from core.occt_api import OcctEngine
                    if not args:
                        curr_res = round(0.05 / OcctEngine.DEFAULT_DEFLECTION, 2)
                        self.log(f"FACETRES = {curr_res} (Do min be mat luoi tam giac 3D, tu 0.1 den 10.0)")
                    else:
                        val = max(0.1, min(10.0, float(args[0])))
                        OcctEngine.DEFAULT_DEFLECTION = 0.05 / val
                        self.log(f"FACETRES = {val}. Dang cap nhat lai do min 3D...", success=True)
                        selected = self.doc.get_selected_objects()
                        target_objs = selected if selected else self.doc.get_all_objects()
                        from core.kernel_bridge import occt_to_meshdata
                        updated = 0
                        for obj in target_objs:
                            if getattr(obj, "brep", None) is not None:
                                new_mesh = occt_to_meshdata(obj.brep)
                                if new_mesh:
                                    obj.mesh = new_mesh
                                    updated += 1
                        if viewport:
                            viewport.update()
                        if updated > 0:
                            self.log(f"FACETRES: Da lam min {updated} doi tuong 3D.", success=True)
                except Exception as e:
                    self.log(f"FACETRES error: {e}", error=True)

            elif cmd == "vports":
                container = getattr(main_win, "viewport_container", None)
                if not container:
                    self.log("No viewport container available for VPORTS", error=True)
                elif not args:
                    self.log(f"VPORTS: Current layout = {container.current_layout.upper()}")
                    self.log("Options: [1 (Single) / 2V (Two Vertical) / 2H (Two Horizontal) / 4 (Four Equal)]")
                else:
                    v_opt = args[0].lower()
                    container.set_layout(v_opt)
                    self.log(f"VPORTS: Viewport layout switched to {container.current_layout.upper()}.")
            elif cmd == "perspective":
                if not viewport:
                    self.log("No active viewport for PERSPECTIVE", error=True)
                elif not args:
                    val = 1 if getattr(viewport, "perspective", True) else 0
                    self.log(f"PERSPECTIVE = {val} ({'Perspective projection' if val == 1 else 'Parallel / Orthographic projection'})")
                else:
                    v = args[0].lower()
                    if v in ("1", "on", "true", "perspective"):
                        viewport.perspective = True
                        viewport.update()
                        if hasattr(viewport, "incanvas_menu") and hasattr(viewport.incanvas_menu, "_build_view_menu"):
                            viewport.incanvas_menu._build_view_menu()
                        self.log("PERSPECTIVE set to 1 (Perspective projection enabled).")
                    elif v in ("0", "off", "false", "ortho", "parallel"):
                        viewport.perspective = False
                        viewport.update()
                        if hasattr(viewport, "incanvas_menu") and hasattr(viewport.incanvas_menu, "_build_view_menu"):
                            viewport.incanvas_menu._build_view_menu()
                        self.log("PERSPECTIVE set to 0 (Parallel / Orthographic projection enabled).")
                    else:
                        self.log("Invalid value for PERSPECTIVE. Enter 0 or 1.", error=True)
            elif cmd == "plan":
                if not viewport:
                    self.log("No active viewport for PLAN", error=True)
                else:
                    ucs = args[0].lower() if args else "wcs"
                    viewport.plan_view(ucs)
                    self.log(f"PLAN: Displaying plan view of {ucs.upper()}.")
            elif cmd == "ucs":
                if not viewport:
                    self.log("No active viewport for UCS", error=True)
                elif not args or args[0].lower() in ("?", "help"):
                    cur = "Custom Face UCS" if getattr(viewport, "active_ucs", None) else "World (WCS)"
                    self.log(f"=== AutoCAD UCS (User Coordinate System) [Current: {cur}] ===")
                    self.log("  ucs face / ucs f    -> Click any 3D solid face to align workplane")
                    self.log("  ucs world / ucs w   -> Reset UCS to World Coordinate System (WCS)")
                    self.log("  ucs view / ucs v    -> Align UCS plane perpendicular to camera view")
                    self.log("  ucs top / front / right -> Standard orthogonal planes")
                else:
                    sub = args[0].lower()
                    if sub in ("w", "world"):
                        viewport.set_active_ucs(None)
                    elif sub in ("f", "face"):
                        try:
                            from core.jig import UCSFaceJig
                        except (ImportError, ValueError):
                            from ..core.jig import UCSFaceJig
                        jig = UCSFaceJig(self.doc, main_win.cmd_mgr, viewport)
                        viewport.start_jig(jig)
                        self.log("UCS Face: Move mouse over any 3D solid face and click to align workplane.")
                    elif sub in ("v", "view"):
                        rad_az = math.radians(viewport.azimuth)
                        rad_el = math.radians(viewport.elevation)
                        view_dir = -np.array([
                            math.cos(rad_el) * math.sin(rad_az),
                            -math.cos(rad_el) * math.cos(rad_az),
                            math.sin(rad_el)
                        ], dtype=np.float32)
                        try:
                            from core.drafting_settings import DynamicUCSPlane
                        except (ImportError, ValueError):
                            from ..core.drafting_settings import DynamicUCSPlane
                        plane = DynamicUCSPlane(
                            is_active=True,
                            origin=viewport.target.copy(),
                            normal=-view_dir,
                            u_axis=np.array([1, 0, 0], dtype=np.float32),
                            v_axis=np.array([0, 1, 0], dtype=np.float32)
                        )
                        viewport.set_active_ucs(plane)
                    elif sub == "top":
                        viewport.set_active_ucs(None)
                    elif sub == "front":
                        try:
                            from core.drafting_settings import DynamicUCSPlane
                        except (ImportError, ValueError):
                            from ..core.drafting_settings import DynamicUCSPlane
                        plane = DynamicUCSPlane(
                            is_active=True,
                            origin=np.zeros(3, dtype=np.float32),
                            normal=np.array([0.0, -1.0, 0.0], dtype=np.float32),
                            u_axis=np.array([1.0, 0.0, 0.0], dtype=np.float32),
                            v_axis=np.array([0.0, 0.0, 1.0], dtype=np.float32)
                        )
                        viewport.set_active_ucs(plane)
                    elif sub == "right":
                        try:
                            from core.drafting_settings import DynamicUCSPlane
                        except (ImportError, ValueError):
                            from ..core.drafting_settings import DynamicUCSPlane
                        plane = DynamicUCSPlane(
                            is_active=True,
                            origin=np.zeros(3, dtype=np.float32),
                            normal=np.array([1.0, 0.0, 0.0], dtype=np.float32),
                            u_axis=np.array([0.0, 1.0, 0.0], dtype=np.float32),
                            v_axis=np.array([0.0, 0.0, 1.0], dtype=np.float32)
                        )
                        viewport.set_active_ucs(plane)
                    else:
                        self.log(f"Unknown UCS option '{sub}'. Valid: face, world, view, top, front, right.", error=True)
            elif cmd == "ucsicon":
                if not viewport:
                    self.log("No active viewport for UCSICON", error=True)
                elif not args:
                    st = "ON" if getattr(viewport, "show_ucs_icon", True) else "OFF"
                    self.log(f"UCSICON = {st}. Options: [ON / OFF / ORIGIN / NOORIGIN]")
                else:
                    opt = args[0].lower()
                    if opt in ("on", "1"):
                        viewport.show_ucs_icon = True
                        viewport.ucs_icon.update()
                        self.log("UCSICON turned ON.")
                    elif opt in ("off", "0"):
                        viewport.show_ucs_icon = False
                        viewport.ucs_icon.update()
                        self.log("UCSICON turned OFF.")
                    elif opt == "origin":
                        viewport.ucs_icon_origin = True
                        viewport.ucs_icon.update()
                        self.log("UCSICON set to ORIGIN.")
                    elif opt == "noorigin":
                        viewport.ucs_icon_origin = False
                        viewport.ucs_icon.update()
                        self.log("UCSICON set to NOORIGIN.")
                    else:
                        self.log(f"Unknown UCSICON option '{opt}'. Valid: ON, OFF, ORIGIN, NOORIGIN.", error=True)
            elif cmd in ("isolate", "isolateobjects"):
                count = self.doc.isolate_objects()
                if count > 0:
                    self.log(f"ISOLATEOBJECTS: Isolated selected objects (hid {count} unselected objects).")
                else:
                    selected = self.doc.get_selected_objects()
                    if not selected:
                        self.log("No objects selected to isolate.", error=True)
                    else:
                        self.log("All unselected objects are already hidden.")
            elif cmd in ("hide", "hideobjects"):
                count = self.doc.hide_objects()
                if count > 0:
                    self.log(f"HIDEOBJECTS: Hid {count} selected objects.")
                else:
                    self.log("No objects selected to hide.", error=True)
            elif cmd in ("unisolate", "unisolateobjects", "unhide"):
                count = self.doc.unisolate_all()
                self.log(f"UNISOLATEOBJECTS: Restored visibility to {count} objects.")
            elif cmd == "zoomfactor":
                if not args:
                    zf = getattr(viewport, "zoomfactor", 60)
                    self.log(f"ZOOMFACTOR = {zf} (valid range: 3 to 100; default is 60)")
                else:
                    try:
                        val = int(args[0])
                        if 3 <= val <= 100:
                            if viewport:
                                viewport.zoomfactor = val
                            self.log(f"ZOOMFACTOR set to {val}.")
                        else:
                            self.log("ZOOMFACTOR must be between 3 and 100.", error=True)
                    except ValueError:
                        self.log("Invalid value for ZOOMFACTOR. Enter an integer from 3 to 100.", error=True)
            elif cmd == "viewsize":
                if viewport:
                    self.log(f"VIEWSIZE = {viewport.viewsize:.4f} drawing units.")
                else:
                    self.log("No active viewport for VIEWSIZE.", error=True)
            elif cmd in ("regen", "regenall", "redraw"):
                if viewport:
                    viewport.invalidate_gs_extents()
                    viewport.update()
                if hasattr(main_win, "viewport_container"):
                    for vp in main_win.viewport_container.viewports:
                        vp.invalidate_gs_extents()
                        vp.update()
                self.log("REGEN: Regenerating drawing and graphic extents cache.")
            elif cmd == "zoomwheel":
                if not args:
                    cur = 1 if getattr(viewport, "zoom_wheel_reversed", False) else 0
                    self.log(f"ZOOMWHEEL = {cur} (0 = Roll forward zooms in; 1 = Roll forward zooms out)")
                else:
                    v = args[0]
                    if v in ("0", "normal"):
                        if viewport:
                            viewport.zoom_wheel_reversed = False
                        self.log("ZOOMWHEEL set to 0 (AutoCAD default: forward zooms in, backward zooms out).")
                    elif v in ("1", "reverse", "reversed"):
                        if viewport:
                            viewport.zoom_wheel_reversed = True
                        self.log("ZOOMWHEEL set to 1 (Reversed: forward zooms out, backward zooms in).")
                    else:
                        self.log("Invalid value for ZOOMWHEEL. Enter 0 or 1.", error=True)
            elif cmd in ("cursorsize", "crosshairsize"):
                if not args:
                    sz = getattr(viewport, "cursor_size", 100)
                    self.log(f"CURSORSIZE = {sz} (1 to 100 percent of screen; 100 = full screen AutoCAD crosshairs)")
                else:
                    try:
                        val = int(args[0])
                        if 1 <= val <= 100:
                            if viewport:
                                viewport.cursor_size = val
                                viewport.update()
                            self.log(f"CURSORSIZE set to {val}% ({'Full Screen Crosshairs' if val >= 100 else f'{val}% arm reach'}).")
                        else:
                            self.log("CURSORSIZE must be between 1 and 100.", error=True)
                    except ValueError:
                        self.log("Invalid value for CURSORSIZE. Enter an integer from 1 to 100.", error=True)
            elif cmd == "pickbox":
                if not args:
                    sz = getattr(viewport, "pickbox_size", 6)
                    self.log(f"PICKBOX = {sz} (pixel aperture half-size; default is 6)")
                else:
                    try:
                        val = int(args[0])
                        if 2 <= val <= 30:
                            if viewport:
                                viewport.pickbox_size = val
                                viewport.update()
                            self.log(f"PICKBOX set to {val} pixels.")
                        else:
                            self.log("PICKBOX must be between 2 and 30.", error=True)
                    except ValueError:
                        self.log("Invalid value for PICKBOX. Enter an integer from 2 to 30.", error=True)
            elif cmd in ("crosshair", "ch"):
                if not args:
                    m = "3D RGB" if getattr(viewport, "crosshair_3d_mode", False) else "2D Classic White"
                    self.log(f"CROSSHAIR mode: {m}. Options: [2D / 3D / ON / OFF]")
                else:
                    opt = args[0].lower()
                    if opt in ("2d", "white", "classic"):
                        if viewport:
                            viewport.crosshair_3d_mode = False
                            viewport.show_crosshair = True
                            viewport.update()
                        self.log("CROSSHAIR mode set to 2D Classic White.")
                    elif opt in ("3d", "rgb", "color"):
                        if viewport:
                            viewport.crosshair_3d_mode = True
                            viewport.show_crosshair = True
                            viewport.update()
                        self.log("CROSSHAIR mode set to 3D RGB (Red X, Green Y, Blue Z).")
                    elif opt in ("on", "1", "show"):
                        if viewport:
                            viewport.show_crosshair = True
                            viewport.update()
                        self.log("CROSSHAIR turned ON.")
                    elif opt in ("off", "0", "hide"):
                        if viewport:
                            viewport.show_crosshair = False
                            viewport.update()
                        self.log("CROSSHAIR turned OFF.")
                    else:
                        self.log(f"Unknown CROSSHAIR option: '{opt}'. Valid: 2d, 3d, on, off.", error=True)
            elif cmd in ("appload", "netload"):
                if args and hasattr(main_win, "plugin_mgr"):
                    ok, msg = main_win.plugin_mgr.load_plugin(args[0])
                    self.log(msg, error=not ok)
                else:
                    self.appload_requested.emit()
            elif cmd == "undo":
                res = self.cmd_mgr.undo()
                self.log(f"Undone: {res}" if res else "Nothing to undo")
            elif cmd == "redo":
                res = self.cmd_mgr.redo()
                self.log(f"Redone: {res}" if res else "Nothing to redo")
            elif cmd in ("delete", "erase", "e", "del"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("No object selected to delete", error=True)
                else:
                    for obj in selected:
                        self.cmd_mgr.execute(DeleteObjectCommand(self.doc, obj.obj_id))
                    self.doc.deselect_all()
                    if viewport:
                        viewport.active_ducs_face = None
                        if hasattr(viewport, "selection_box"):
                            viewport.selection_box.cancel_selection()
                        viewport.update()
                    self.log(f"Deleted {len(selected)} object(s)")
            elif cmd == "box":
                if not args and viewport:
                    # Activate AutoCAD-style Box Jig!
                    viewport.start_jig(BoxJig(self.doc, self.cmd_mgr))
                    self.log("BOX Jig started: Click first corner on viewport grid.")
                else:
                    dx = float(args[0]) if len(args) > 0 else 10.0
                    dy = float(args[1]) if len(args) > 1 else 10.0
                    dz = float(args[2]) if len(args) > 2 else 10.0
                    pos = (
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateBoxCommand(self.doc, dx, dy, dz, pos))
                    self.log(f"Created Box ({dx} x {dy} x {dz})")
            elif cmd in ("cylinder", "cyl"):
                if not args and viewport:
                    viewport.start_jig(CylinderJig(self.doc, self.cmd_mgr))
                    self.log("CYLINDER Jig started: Click center point on grid.")
                else:
                    r = float(args[0]) if len(args) > 0 else 5.0
                    h = float(args[1]) if len(args) > 1 else 15.0
                    pos = (
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateCylinderCommand(self.doc, r, h, pos))
                    self.log(f"Created Cylinder (R={r}, H={h})")
            elif cmd in ("line", "l"):
                if not args and viewport:
                    viewport.start_jig(LineJig(self.doc, self.cmd_mgr))
                    self.log("LINE Jig started: Click start point on 3D grid or snap to geometry (Esc to cancel).")
                else:
                    p1 = (
                        float(args[0]) if len(args) > 0 else 0.0,
                        float(args[1]) if len(args) > 1 else 0.0,
                        float(args[2]) if len(args) > 2 else 0.0,
                    )
                    p2 = (
                        float(args[3]) if len(args) > 3 else 100.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateLineCommand(self.doc, p1, p2))
                    self.log(f"Created Line from ({p1[0]}, {p1[1]}, {p1[2]}) to ({p2[0]}, {p2[1]}, {p2[2]})")
            elif cmd in ("circle", "c"):
                if not args and viewport:
                    viewport.start_jig(CircleJig(self.doc, self.cmd_mgr))
                    self.log("CIRCLE Jig started: Click center point on 3D grid (Esc to cancel).")
                else:
                    r = float(args[0]) if len(args) > 0 else 25.0
                    center = (
                        float(args[1]) if len(args) > 1 else 0.0,
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateCircleCommand(self.doc, r, center))
                    self.log(f"Created Circle (R={r}, Center={center})")
            elif cmd in ("arc", "a"):
                if not args and viewport:
                    viewport.start_jig(ArcJig(self.doc, self.cmd_mgr))
                    self.log("ARC Jig started: Click start point of 3-point arc (Esc to cancel).")
                else:
                    r = float(args[0]) if len(args) > 0 else 25.0
                    sa = float(args[1]) if len(args) > 1 else 0.0
                    ea = float(args[2]) if len(args) > 2 else 180.0
                    center = (
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateArcCommand(self.doc, r, sa, ea, center))
                    self.log(f"Created Arc (R={r}, Angles={sa}°..{ea}°, Center={center})")
            elif cmd == "sphere":
                if not args and viewport:
                    viewport.start_jig(SphereJig(self.doc, self.cmd_mgr))
                    self.log("SPHERE Jig started: Click center point on 3D grid (Esc to cancel).")
                else:
                    r = float(args[0]) if len(args) > 0 else 8.0
                    pos = (
                        float(args[1]) if len(args) > 1 else 0.0,
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateSphereCommand(self.doc, r, pos))
                    self.log(f"Created Sphere (R={r})")
            elif cmd in ("cone",):
                if not args and viewport:
                    viewport.start_jig(ConeJig(self.doc, self.cmd_mgr))
                    self.log("CONE Jig started: Click center point of base on grid.")
                else:
                    r_base = float(args[0]) if len(args) > 0 else 10.0
                    r_top = float(args[1]) if len(args) > 1 else 0.0
                    h = float(args[2]) if len(args) > 2 else 20.0
                    pos = (
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateConeCommand(self.doc, r_base, r_top, h, pos))
                    self.log(f"Created Cone (Base R={r_base}, Top R={r_top}, H={h})")
            elif cmd in ("pyramid", "pyr"):
                if not args and viewport:
                    viewport.start_jig(PyramidJig(self.doc, self.cmd_mgr))
                    self.log("PYRAMID Jig started: Click center point of base on grid.")
                else:
                    sides = int(args[0]) if len(args) > 0 else 4
                    radius = float(args[1]) if len(args) > 1 else 15.0
                    height = float(args[2]) if len(args) > 2 else 25.0
                    pos = (
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreatePyramidCommand(self.doc, sides, radius, height, pos))
                    self.log(f"Created Pyramid (Sides={sides}, Radius={radius}, Height={height})")
            elif cmd in ("wedge", "we"):
                if not args and viewport:
                    viewport.start_jig(WedgeJig(self.doc, self.cmd_mgr))
                    self.log("WEDGE Jig started: Click first corner on grid.")
                else:
                    dx = float(args[0]) if len(args) > 0 else 20.0
                    dy = float(args[1]) if len(args) > 1 else 10.0
                    dz = float(args[2]) if len(args) > 2 else 15.0
                    pos = (
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                        float(args[5]) if len(args) > 5 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateWedgeCommand(self.doc, dx, dy, dz, pos))
                    self.log(f"Created Wedge ({dx} x {dy} x {dz})")
            elif cmd in ("torus", "tor"):
                if not args and viewport:
                    viewport.start_jig(TorusJig(self.doc, self.cmd_mgr))
                    self.log("TORUS Jig started: Click center point on grid.")
                else:
                    r_maj = float(args[0]) if len(args) > 0 else 25.0
                    r_min = float(args[1]) if len(args) > 1 else 6.0
                    pos = (
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateTorusCommand(self.doc, r_maj, r_min, pos))
                    self.log(f"Created Torus (Major R={r_maj}, Minor R={r_min})")
            elif cmd in ("pline", "polyline", "pl"):
                if not args and viewport:
                    viewport.start_jig(PolylineJig(self.doc, self.cmd_mgr))
                    self.log("PLINE Jig started: Click start point (Enter or Right-click to finish).")
                elif len(args) >= 4:
                    pts = []
                    i = 0
                    while i + 1 < len(args):
                        x = float(args[i])
                        y = float(args[i + 1])
                        z = float(args[i + 2]) if i + 2 < len(args) else 0.0
                        pts.append((x, y, z))
                        i += 3 if i + 2 < len(args) else 2
                    self.cmd_mgr.execute(CreatePolylineCommand(self.doc, pts, closed=True))
                    self.log(f"Created Polyline with {len(pts)} vertices")
                else:
                    pts = [(0.0, 0.0, 0.0), (40.0, 0.0, 0.0), (40.0, 30.0, 0.0), (0.0, 30.0, 0.0)]
                    self.cmd_mgr.execute(CreatePolylineCommand(self.doc, pts, closed=True))
                    self.log(f"Created Polyline with {len(pts)} vertices")
            elif cmd in ("rectang", "rectangle", "rec"):
                if not args and viewport:
                    viewport.start_jig(RectangleJig(self.doc, self.cmd_mgr))
                    self.log("RECTANG Jig started: Click first corner on grid.")
                else:
                    dx = float(args[0]) if len(args) > 0 else 50.0
                    dy = float(args[1]) if len(args) > 1 else 30.0
                    pos = (
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateRectangleCommand(self.doc, dx, dy, pos))
                    self.log(f"Created Rectangle ({dx} x {dy})")
            elif cmd in ("polygon", "pol"):
                if not args and viewport:
                    viewport.start_jig(PolygonJig(self.doc, self.cmd_mgr))
                    self.log("POLYGON Jig started: Click center point on grid.")
                else:
                    sides = int(args[0]) if len(args) > 0 else 6
                    radius = float(args[1]) if len(args) > 1 else 25.0
                    pos = (
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                    )
                    self.cmd_mgr.execute(CreatePolygonCommand(self.doc, sides, radius, pos))
                    self.log(f"Created Polygon (Sides={sides}, Radius={radius})")
            elif cmd in ("ellipse", "el"):
                if not args and viewport:
                    viewport.start_jig(EllipseJig(self.doc, self.cmd_mgr))
                    self.log("ELLIPSE Jig started: Click center point on grid.")
                else:
                    r1 = float(args[0]) if len(args) > 0 else 30.0
                    r2 = float(args[1]) if len(args) > 1 else 15.0
                    pos = (
                        float(args[2]) if len(args) > 2 else 0.0,
                        float(args[3]) if len(args) > 3 else 0.0,
                        float(args[4]) if len(args) > 4 else 0.0,
                    )
                    self.cmd_mgr.execute(CreateEllipseCommand(self.doc, r1, r2, pos))
                    self.log(f"Created Ellipse (Major={r1}, Minor={r2})")
            elif cmd in ("point", "po"):
                pos = (
                    float(args[0]) if len(args) > 0 else 0.0,
                    float(args[1]) if len(args) > 1 else 0.0,
                    float(args[2]) if len(args) > 2 else 0.0,
                )
                self.cmd_mgr.execute(CreatePointCommand(self.doc, pos))
                self.log(f"Created Point at ({pos[0]}, {pos[1]}, {pos[2]})")
            elif cmd in ("union", "uni"):
                selected = self.doc.get_selected_objects()
                if len(selected) >= 2:
                    self.cmd_mgr.execute(UnionCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"UNION: Combined {len(selected)} solids into single B-Rep solid.", success=True)
                elif viewport:
                    def _do_union(ids):
                        if len(ids) >= 2:
                            self.cmd_mgr.execute(UnionCommand(self.doc, ids))
                            self.log(f"UNION: Combined {len(ids)} solids into single B-Rep solid.", success=True)
                        else:
                            self.log("UNION: Need 2 or more solids to combine.", error=True)
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "UNION", _do_union, multi_select=True,
                                                          prompt_text="UNION: Select solids to union (Click each solid, then press Enter to combine):"))
                    self.log("UNION: Select solids to union (Click objects in viewport, press Enter when done):")
                else:
                    self.log("UNION: Please select 2 or more solids first.", error=True)
            elif cmd in ("subtract", "su"):
                selected = self.doc.get_selected_objects()
                if len(selected) >= 2:
                    base_id = selected[0].obj_id
                    tool_ids = [o.obj_id for o in selected[1:]]
                    self.cmd_mgr.execute(SubtractCommand(self.doc, base_id, tool_ids))
                    self.log(f"SUBTRACT: Subtracted {len(tool_ids)} solids from base solid.", success=True)
                elif viewport:
                    def _do_subtract(ids):
                        if len(ids) >= 2:
                            self.cmd_mgr.execute(SubtractCommand(self.doc, ids[0], ids[1:]))
                            self.log(f"SUBTRACT: Subtracted {len(ids)-1} solid(s) from base solid.", success=True)
                        else:
                            self.log("SUBTRACT: Need base solid and at least one tool solid.", error=True)
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "SUBTRACT", _do_subtract, multi_select=True,
                                                          prompt_text="SUBTRACT: Click base solid first, then tool solid(s), and press Enter:"))
                    self.log("SUBTRACT: Select solids (Click base solid, then tool solids, press Enter to finish):")
                else:
                    self.log("SUBTRACT: Select base solid followed by tool solid(s).", error=True)
            elif cmd in ("intersect", "in"):
                selected = self.doc.get_selected_objects()
                if len(selected) >= 2:
                    self.cmd_mgr.execute(IntersectCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"INTERSECT: Retained common volume of {len(selected)} solids.", success=True)
                elif viewport:
                    def _do_intersect(ids):
                        if len(ids) >= 2:
                            self.cmd_mgr.execute(IntersectCommand(self.doc, ids))
                            self.log(f"INTERSECT: Retained common volume of {len(ids)} solids.", success=True)
                        else:
                            self.log("INTERSECT: Need 2 or more solids.", error=True)
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "INTERSECT", _do_intersect, multi_select=True,
                                                          prompt_text="INTERSECT: Select solids to intersect (Click objects, press Enter when done):"))
                    self.log("INTERSECT: Select solids to intersect (Click objects in viewport, press Enter when done):")
                else:
                    self.log("INTERSECT: Please select 2 or more solids first.", error=True)
            elif cmd in ("extrude", "ext"):
                selected = self.doc.get_selected_objects()
                if selected and args:
                    h = float(args[0])
                    self.cmd_mgr.execute(ExtrudeCommand(self.doc, selected[0].obj_id, h))
                    self.log(f"EXTRUDE: Extruded profile by height {h}", success=True)
                elif selected and viewport:
                    viewport.start_jig(ExtrudeJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"EXTRUDE: Specify height of extrusion for {selected[0].name} (move cursor vertically or click):")
                elif viewport:
                    def _do_extrude(ids):
                        if ids and viewport:
                            viewport.start_jig(ExtrudeJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "EXTRUDE", _do_extrude, multi_select=False,
                                                          prompt_text="EXTRUDE: Select 2D curve or planar profile (Click in viewport):"))
                    self.log("EXTRUDE: Select objects to extrude (Click 2D curve or planar face in viewport):")
                else:
                    self.log("EXTRUDE: Select a 2D profile (Circle, Polygon, Rectangle, Polyline) first.", error=True)
            elif cmd in ("revolve", "rev"):
                selected = self.doc.get_selected_objects()
                if selected and args:
                    ang = float(args[0])
                    self.cmd_mgr.execute(RevolveCommand(self.doc, selected[0].obj_id, ang))
                    self.log(f"REVOLVE: Revolved profile by {ang}°", success=True)
                elif selected and viewport:
                    try:
                        from core.jig import RevolveJig
                    except (ImportError, ValueError):
                        from ..core.jig import RevolveJig
                    viewport.start_jig(RevolveJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"REVOLVE: Specify angle of revolution for {selected[0].name} (drag cursor or press Enter for 360°):")
                elif viewport:
                    try:
                        from core.jig import RevolveJig
                    except (ImportError, ValueError):
                        from ..core.jig import RevolveJig
                    def _do_revolve(ids):
                        if ids and viewport:
                            viewport.start_jig(RevolveJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "REVOLVE", _do_revolve, multi_select=False,
                                                          prompt_text="REVOLVE: Select 2D profile to revolve around axis:"))
                    self.log("REVOLVE: Select 2D profile to revolve (Click in viewport):")
                else:
                    self.log("REVOLVE: Select a 2D profile first.", error=True)
            elif cmd in ("presspull", "pushpull"):
                selected = self.doc.get_selected_objects()
                if selected and args:
                    d = float(args[0])
                    self.cmd_mgr.execute(PresspullCommand(self.doc, selected[0].obj_id, d))
                    self.log(f"PRESSPULL: Offset face by {d}", success=True)
                elif selected and viewport:
                    viewport.start_jig(PresspullJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"PRESSPULL: Specify offset distance for {selected[0].name}:")
                elif viewport:
                    def _do_presspull(ids):
                        if ids and viewport:
                            viewport.start_jig(PresspullJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "PRESSPULL", _do_presspull, multi_select=False,
                                                          prompt_text="PRESSPULL: Click planar face or 3D solid to push/pull:"))
                    self.log("PRESSPULL: Click planar face or 3D solid to push/pull:")
                else:
                    self.log("PRESSPULL: Select a 3D solid first.", error=True)
            elif cmd in ("sweep", "sw"):
                selected = self.doc.get_selected_objects()
                if len(selected) >= 2:
                    p1, p2 = selected[0], selected[1]
                    k1, k2 = getattr(p1, "kind", "").lower(), getattr(p2, "kind", "").lower()
                    if k1 in ("line", "polyline", "3dpolyline") and k2 in ("circle", "ellipse"):
                        p1, p2 = p2, p1
                    self.cmd_mgr.execute(SweepCommand(self.doc, p1.obj_id, p2.obj_id))
                    self.log(f"SWEEP: Swept profile '{p1.name}' along path '{p2.name}'.", success=True)
                elif selected and len(selected) == 1 and viewport:
                    try:
                        from commands.sweep import SweepJig
                    except (ImportError, ValueError):
                        from ..core.jig import SweepJig
                    viewport.start_jig(SweepJig(self.doc, self.cmd_mgr, profile_id=selected[0].obj_id))
                    self.log(f"SWEEP: Select sweep path curve for {selected[0].name}:")
                elif viewport:
                    try:
                        from commands.sweep import SweepJig
                    except (ImportError, ValueError):
                        from ..core.jig import SweepJig
                    viewport.start_jig(SweepJig(self.doc, self.cmd_mgr))
                    self.log("SWEEP [Bước 1/2]: Hãy click chọn đường BIÊN DẠNG (Profile: Circle, Arc...):")
                else:
                    self.log("SWEEP: Please select profile and path curve first.", error=True)
            elif cmd in ("loft",):
                selected = self.doc.get_selected_objects()
                if len(selected) >= 2:
                    self.cmd_mgr.execute(LoftCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"LOFT: Lofted across {len(selected)} cross-sections.", success=True)
                elif viewport:
                    try:
                        from core.jig import LoftJig
                    except (ImportError, ValueError):
                        from ..core.jig import LoftJig
                    viewport.start_jig(LoftJig(self.doc, self.cmd_mgr))
                    self.log("LOFT: Select cross-sections in order, then press Enter:")
                else:
                    self.log("LOFT: Please select 2 or more cross-sections first.", error=True)
            elif cmd in ("filletedge", "fillet"):
                selected = self.doc.get_selected_objects()
                if selected and args:
                    r = float(args[0])
                    self.cmd_mgr.execute(FilletEdgeCommand(self.doc, selected[0].obj_id, r))
                    self.log(f"FILLETEDGE: Rounded edges with radius {r}", success=True)
                elif selected and viewport:
                    viewport.start_jig(FilletEdgeJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"FILLETEDGE: Specify fillet radius for {selected[0].name}:")
                elif viewport:
                    def _do_fillet(ids):
                        if ids and viewport:
                            viewport.start_jig(FilletEdgeJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "FILLETEDGE", _do_fillet, multi_select=False,
                                                          prompt_text="FILLETEDGE: Select 3D solid to fillet (Click in viewport):"))
                    self.log("FILLETEDGE: Select 3D solid to fillet edges (Click object in viewport):")
                else:
                    self.log("FILLETEDGE: Select a 3D solid first.", error=True)
            elif cmd in ("chamferedge", "chamfer"):
                selected = self.doc.get_selected_objects()
                if selected and args:
                    d = float(args[0])
                    self.cmd_mgr.execute(ChamferEdgeCommand(self.doc, selected[0].obj_id, d))
                    self.log(f"CHAMFEREDGE: Beveled edges with distance {d}", success=True)
                elif selected and viewport:
                    viewport.start_jig(ChamferEdgeJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"CHAMFEREDGE: Specify chamfer distance for {selected[0].name}:")
                elif viewport:
                    def _do_chamfer(ids):
                        if ids and viewport:
                            viewport.start_jig(ChamferEdgeJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "CHAMFEREDGE", _do_chamfer, multi_select=False,
                                                          prompt_text="CHAMFEREDGE: Select 3D solid to chamfer (Click in viewport):"))
                    self.log("CHAMFEREDGE: Select 3D solid to chamfer edges (Click object in viewport):")
                else:
                    self.log("CHAMFEREDGE: Select a 3D solid first.", error=True)
            elif cmd in ("section", "sectionplane"):
                selected = self.doc.get_selected_objects()
                if selected:
                    self.cmd_mgr.execute(SectionCommand(self.doc, selected[0].obj_id))
                    self.log(f"SECTION: Generated cross-section curves for {selected[0].name}.", success=True)
                elif viewport:
                    try:
                        from core.jig import SectionJig
                    except (ImportError, ValueError):
                        from ..core.jig import SectionJig
                    viewport.start_jig(SectionJig(self.doc, self.cmd_mgr))
                    self.log("SECTION: Select 3D solid to section:")
                else:
                    self.log("SECTION: Select a 3D solid first.", error=True)
            elif cmd in ("copy", "co", "cp"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    if viewport:
                        def _do_copy(ids):
                            if ids:
                                self.cmd_mgr.execute(CopyObjectCommand(self.doc, ids, 20.0, 0.0, 0.0))
                                self.log(f"COPY: Cloned {len(ids)} objects.", success=True)
                        viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "COPY", _do_copy, multi_select=True,
                                                              prompt_text="COPY: Select objects to copy, then press Enter:"))
                    self.log("COPY: Please select object(s) first.", error=True)
                else:
                    dx = float(args[0]) if len(args) > 0 else 20.0
                    dy = float(args[1]) if len(args) > 1 else 0.0
                    dz = float(args[2]) if len(args) > 2 else 0.0
                    self.cmd_mgr.execute(CopyObjectCommand(self.doc, [o.obj_id for o in selected], dx, dy, dz))
                    self.log(f"COPY: Cloned {len(selected)} objects by ({dx}, {dy}, {dz})", success=True)
            elif cmd in ("mirror", "mi"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("MIRROR: Please select object(s) first.", error=True)
                else:
                    self.cmd_mgr.execute(MirrorCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"MIRROR: Mirrored {len(selected)} objects", success=True)
            elif cmd in ("slice", "sl"):
                selected = self.doc.get_selected_objects()
                if selected:
                    try:
                        from commands.solid_commands import SliceCommand
                    except (ImportError, ValueError):
                        from ..commands.solid_commands import SliceCommand
                    self.cmd_mgr.execute(SliceCommand(self.doc, selected[0].obj_id))
                    self.log(f"SLICE: Sliced solid {selected[0].name} with cutting plane.", success=True)
                elif viewport:
                    try:
                        from commands.solid_commands import SliceCommand
                    except (ImportError, ValueError):
                        from ..commands.solid_commands import SliceCommand
                    def _do_slice(ids):
                        if ids:
                            self.cmd_mgr.execute(SliceCommand(self.doc, ids[0]))
                            self.log(f"SLICE: Sliced solid with cutting plane.", success=True)
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "SLICE", _do_slice, multi_select=False,
                                                          prompt_text="SLICE: Select 3D solid to slice with cutting plane:"))
                    self.log("SLICE: Select 3D solid to slice (Click object in viewport):")
                else:
                    self.log("SLICE: Select a 3D solid first.", error=True)
            elif cmd in ("shell", "thicken"):
                selected = self.doc.get_selected_objects()
                t = float(args[0]) if args else 2.0
                if selected:
                    try:
                        from commands.solid_commands import ShellCommand
                    except (ImportError, ValueError):
                        from ..commands.solid_commands import ShellCommand
                    self.cmd_mgr.execute(ShellCommand(self.doc, selected[0].obj_id, thickness=t))
                    self.log(f"SHELL: Shelled solid {selected[0].name} with wall thickness {t}.", success=True)
                elif viewport:
                    try:
                        from commands.solid_commands import ShellCommand
                    except (ImportError, ValueError):
                        from ..commands.solid_commands import ShellCommand
                    def _do_shell(ids):
                        if ids:
                            self.cmd_mgr.execute(ShellCommand(self.doc, ids[0], thickness=t))
                            self.log(f"SHELL: Shelled solid with wall thickness {t}.", success=True)
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "SHELL", _do_shell, multi_select=False,
                                                          prompt_text="SHELL: Select 3D solid to shell:"))
                    self.log("SHELL: Select 3D solid to shell (Click object in viewport):")
                else:
                    self.log("SHELL: Select a 3D solid first.", error=True)
            elif cmd in ("brepout", "exportbrep"):
                fpath = " ".join(args).strip("'\"") if args else "drawing_brep.usda"
                ok = ExportBrepCommand.execute(self.doc, fpath)
                if ok:
                    self.log(f"OpenUSD B-Rep exported to '{fpath}' [OK]", success=True)
                else:
                    self.log(f"Failed to export OpenUSD B-Rep to '{fpath}'", error=True)
            elif cmd in ("brepin", "importbrep"):
                if args:
                    fpath = " ".join(args).strip("'\"")
                    self.cmd_mgr.execute(ImportBrepCommand(self.doc, fpath))
                    self.log(f"OpenUSD B-Rep imported from '{fpath}' [OK]", success=True)
                else:
                    self.log("Usage: brepin <path_to_file.usda>", error=True)
            elif cmd in ("move", "m", "3dmove", "move3d", "3dm"):
                selected = self.doc.get_selected_objects()
                if not selected and viewport:
                    def _do_move(ids):
                        if ids and viewport:
                            viewport.start_jig(MoveJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "3DMOVE", _do_move, multi_select=False,
                                                          prompt_text="3DMOVE: Select object to move in 3D (Click in viewport):"))
                    self.log("3DMOVE: Select object to move (Click in viewport):")
                elif selected and not args and viewport:
                    viewport.start_jig(MoveJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"3DMOVE Jig started for {selected[0].name}: Specify base point.")
                elif selected:
                    dx = float(args[0]) if len(args) > 0 else 5.0
                    dy = float(args[1]) if len(args) > 1 else 0.0
                    dz = float(args[2]) if len(args) > 2 else 0.0
                    for obj in selected:
                        self.cmd_mgr.execute(TranslateCommand(self.doc, obj.obj_id, dx, dy, dz))
                    self.log(f"3DMOVE: Moved {len(selected)} objects by ({dx}, {dy}, {dz})", success=True)
                else:
                    self.log("3DMOVE: Please select an object first to move.", error=True)
            elif cmd in ("3drotate", "rotate3d", "3dr", "rotate", "ro"):
                selected = self.doc.get_selected_objects()
                if not selected and viewport:
                    def _do_rotate(ids):
                        if ids and viewport:
                            viewport.start_jig(Rotate3DJig(self.doc, self.cmd_mgr, ids[0], axis_name="Z"))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "3DROTATE", _do_rotate, multi_select=False,
                                                          prompt_text="3DROTATE: Select object to rotate (Click in viewport):"))
                    self.log("3DROTATE: Select object to rotate (Click in viewport):")
                elif selected and not args and viewport:
                    viewport.start_jig(Rotate3DJig(self.doc, self.cmd_mgr, selected[0].obj_id, axis_name="Z"))
                    self.log(f"3DROTATE Jig started for {selected[0].name}: Click base point.")
                elif selected:
                    deg = float(args[0]) if len(args) > 0 else 45.0
                    axis_str = args[1].upper() if len(args) > 1 else "Z"
                    axis_vec = {"X": np.array([1, 0, 0]), "Y": np.array([0, 1, 0]), "Z": np.array([0, 0, 1])}.get(axis_str, np.array([0, 0, 1]))
                    for obj in selected:
                        self.cmd_mgr.execute(Rotate3DCommand(self.doc, obj.obj_id, np.zeros(3), axis_vec, deg))
                    self.log(f"3DROTATE: Rotated {len(selected)} objects by {deg}° around {axis_str}-axis", success=True)
                else:
                    self.log(f"{cmd.upper()}: Please select an object first to rotate.", error=True)
            elif cmd in ("3dscale", "scale3d", "3ds", "scale", "sc"):
                selected = self.doc.get_selected_objects()
                if not selected and viewport:
                    def _do_scale(ids):
                        if ids and viewport:
                            viewport.start_jig(Scale3DJig(self.doc, self.cmd_mgr, ids[0]))
                    viewport.start_jig(CommandSelectionJig(self.doc, self.cmd_mgr, "3DSCALE", _do_scale, multi_select=False,
                                                          prompt_text="3DSCALE: Select object to scale (Click in viewport):"))
                    self.log("3DSCALE: Select object to scale (Click in viewport):")
                elif selected and not args and viewport:
                    viewport.start_jig(Scale3DJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"3DSCALE Jig started for {selected[0].name}: Click base point.")
                elif selected:
                    fac = float(args[0]) if len(args) > 0 else 2.0
                    for obj in selected:
                        self.cmd_mgr.execute(Scale3DCommand(self.doc, obj.obj_id, np.zeros(3), fac))
                    self.log(f"3DSCALE: Scaled {len(selected)} objects by {fac}x", success=True)
                else:
                    self.log(f"{cmd.upper()}: Please select an object first to scale.", error=True)
            elif cmd in ("mirror3d", "3dmirror", "3dmi"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("MIRROR3D: Please select an object first to mirror in 3D.", error=True)
                elif not args and viewport:
                    viewport.start_jig(Mirror3DJig(self.doc, self.cmd_mgr, selected[0].obj_id))
                    self.log(f"MIRROR3D Jig started for {selected[0].name}: Specify first point on mirror plane.")
                else:
                    plane_str = args[0].upper() if len(args) > 0 else "XY"
                    normal_map = {
                        "XY": np.array([0, 0, 1]),
                        "YZ": np.array([1, 0, 0]),
                        "ZX": np.array([0, 1, 0]),
                    }
                    normal = normal_map.get(plane_str, np.array([0, 0, 1]))
                    for obj in selected:
                        self.cmd_mgr.execute(Mirror3DCommand(self.doc, obj.obj_id, np.zeros(3), normal, delete_source=False))
                    self.log(f"MIRROR3D: Mirrored {len(selected)} objects across {plane_str} plane", success=True)
            elif cmd in ("3dalign", "align3d", "align", "al"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("3DALIGN: Select an object to align first.", error=True)
                else:
                    self.log("3DALIGN: Specify first source point.", success=True)
            # === AutoCAD Basic Curves ===
            elif cmd == "ray":
                bp = (float(args[0]), float(args[1]), float(args[2])) if len(args) >= 3 else (0.0, 0.0, 0.0)
                d = (float(args[3]), float(args[4]), float(args[5])) if len(args) >= 6 else (1.0, 0.0, 0.0)
                self.cmd_mgr.execute(CreateRayCommand(self.doc, bp, d))
                self.log(f"RAY: Created Ray from ({bp[0]}, {bp[1]}, {bp[2]})", success=True)
            elif cmd in ("xline", "xl"):
                bp = (float(args[0]), float(args[1]), float(args[2])) if len(args) >= 3 else (0.0, 0.0, 0.0)
                d = (float(args[3]), float(args[4]), float(args[5])) if len(args) >= 6 else (1.0, 0.0, 0.0)
                self.cmd_mgr.execute(CreateXlineCommand(self.doc, bp, d))
                self.log(f"XLINE: Created Construction Line through ({bp[0]}, {bp[1]}, {bp[2]})", success=True)
            elif cmd in ("spline", "spl"):
                if len(args) >= 6:
                    pts = [(float(args[i]), float(args[i+1]), float(args[i+2])) for i in range(0, len(args)-2, 3)]
                else:
                    pts = [(0.0, 0.0, 0.0), (30.0, 20.0, 0.0), (60.0, -10.0, 0.0), (90.0, 15.0, 0.0)]
                self.cmd_mgr.execute(CreateSplineCommand(self.doc, pts))
                self.log(f"SPLINE: Created NURBS Spline with {len(pts)} control points", success=True)
            elif cmd == "helix":
                rb = float(args[0]) if len(args) > 0 else 20.0
                rt = float(args[1]) if len(args) > 1 else 20.0
                h = float(args[2]) if len(args) > 2 else 50.0
                t = float(args[3]) if len(args) > 3 else 5.0
                self.cmd_mgr.execute(CreateHelixCommand(self.doc, (0.0, 0.0, 0.0), rb, rt, h, t))
                self.log(f"HELIX: Created 3D Spiral (R_base={rb}, R_top={rt}, H={h}, Turns={t})", success=True)
            elif cmd in ("mline", "ml"):
                if len(args) >= 6:
                    pts = [(float(args[i]), float(args[i+1]), float(args[i+2])) for i in range(0, len(args)-2, 3)]
                else:
                    pts = [(0.0, 0.0, 0.0), (50.0, 0.0, 0.0), (50.0, 40.0, 0.0)]
                self.cmd_mgr.execute(CreateMlineCommand(self.doc, pts))
                self.log(f"MLINE: Created Parallel Multiline with {len(pts)} vertices", success=True)

            # === Polylines & Meshes ===
            elif cmd in ("3dpoly", "3p"):
                if len(args) >= 6:
                    pts = [(float(args[i]), float(args[i+1]), float(args[i+2])) for i in range(0, len(args)-2, 3)]
                else:
                    pts = [(0.0, 0.0, 0.0), (20.0, 10.0, 15.0), (40.0, 30.0, 5.0), (10.0, 40.0, 25.0)]
                self.cmd_mgr.execute(Create3dPolylineCommand(self.doc, pts, is_closed=False))
                self.log(f"3DPOLY: Created 3D Polyline with {len(pts)} points", success=True)
            elif cmd in ("3dface", "3f", "face"):
                p1 = (0.0, 0.0, 0.0)
                p2 = (30.0, 0.0, 0.0)
                p3 = (30.0, 30.0, 10.0)
                p4 = (0.0, 30.0, 10.0)
                self.cmd_mgr.execute(CreateFaceCommand(self.doc, p1, p2, p3, p4))
                self.log("3DFACE: Created planar 3D Face patch", success=True)
            elif cmd in ("mesh", "subdmesh"):
                m_type = args[0].capitalize() if args else "Box"
                self.cmd_mgr.execute(CreateSubDMeshCommand(self.doc, mesh_type=m_type))
                self.log(f"MESH: Created SubD {m_type} Mesh", success=True)

            # === 2D Filled Geometries ===
            elif cmd in ("hatch", "bhatch", "h"):
                pat = args[0].upper() if args else "ANSI31"
                boundary = [(0.0, 0.0, 0.0), (60.0, 0.0, 0.0), (60.0, 40.0, 0.0), (0.0, 40.0, 0.0)]
                self.cmd_mgr.execute(CreateHatchCommand(self.doc, boundary, pattern=pat))
                self.log(f"HATCH: Applied pattern '{pat}' to boundary", success=True)
            elif cmd in ("region", "reg"):
                selected = self.doc.get_selected_objects()
                pts = [(0.0, 0.0, 0.0), (50.0, 0.0, 0.0), (50.0, 30.0, 0.0), (0.0, 30.0, 0.0)]
                if selected and len(selected[0].mesh.vertices) >= 3:
                    pts = [tuple(v + selected[0].position) for v in selected[0].mesh.vertices]
                self.cmd_mgr.execute(CreateRegionCommand(self.doc, pts))
                self.log(f"REGION: Created 2D planar B-Rep region ({len(pts)} vertices)", success=True)
            elif cmd == "solid2d":
                pts = [(0.0, 0.0, 0.0), (30.0, 0.0, 0.0), (30.0, 20.0, 0.0), (0.0, 20.0, 0.0)]
                self.cmd_mgr.execute(CreateSolid2dCommand(self.doc, pts))
                self.log("SOLID2D: Created 2D filled solid entity", success=True)
            elif cmd == "trace":
                w = float(args[0]) if args else 5.0
                self.cmd_mgr.execute(CreateTraceCommand(self.doc, (0.0, 0.0, 0.0), (60.0, 0.0, 0.0), width=w))
                self.log(f"TRACE: Created constant-width line (Width={w})", success=True)
            elif cmd == "wipeout":
                pts = [(0.0, 0.0, 0.0), (50.0, 0.0, 0.0), (50.0, 30.0, 0.0), (0.0, 30.0, 0.0)]
                self.cmd_mgr.execute(CreateWipeoutCommand(self.doc, pts))
                self.log("WIPEOUT: Created polygonal background mask", success=True)

            # === Annotations & Dimensions ===
            elif cmd in ("text", "dtext", "dt"):
                t_str = " ".join(args) if args else "Sample Text"
                self.cmd_mgr.execute(CreateTextCommand(self.doc, text=t_str))
                self.log(f"TEXT: Created single-line text '{t_str}'", success=True)
            elif cmd in ("mtext", "mt", "t"):
                t_str = " ".join(args) if args else "Multiline AutoCAD Text\nSecond Line"
                self.cmd_mgr.execute(CreateMTextCommand(self.doc, text=t_str))
                self.log(f"MTEXT: Created formatted multiline text block", success=True)
            elif cmd in ("dimaligned", "dal"):
                p1 = (float(args[0]), float(args[1]), 0.0) if len(args) >= 2 else (0.0, 0.0, 0.0)
                p2 = (float(args[2]), float(args[3]), 0.0) if len(args) >= 4 else (60.0, 0.0, 0.0)
                dp = (float(args[4]), float(args[5]), 0.0) if len(args) >= 6 else (30.0, 15.0, 0.0)
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, p1, p2, dp, dim_type="ALIGNED"))
                self.log("DIMALIGNED: Created aligned dimension", success=True)
            elif cmd in ("dimlinear", "dli"):
                p1 = (float(args[0]), float(args[1]), 0.0) if len(args) >= 2 else (0.0, 0.0, 0.0)
                p2 = (float(args[2]), float(args[3]), 0.0) if len(args) >= 4 else (60.0, 0.0, 0.0)
                dp = (float(args[4]), float(args[5]), 0.0) if len(args) >= 6 else (30.0, 15.0, 0.0)
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, p1, p2, dp, dim_type="ROTATED"))
                self.log("DIMLINEAR: Created linear rotated dimension", success=True)
            elif cmd in ("dimradius", "dra"):
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, (0.0, 0.0, 0.0), (25.0, 0.0, 0.0), (15.0, 15.0, 0.0), dim_type="RADIAL"))
                self.log("DIMRADIUS: Created radial dimension", success=True)
            elif cmd in ("dimdiameter", "ddi"):
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, (-25.0, 0.0, 0.0), (25.0, 0.0, 0.0), (0.0, 25.0, 0.0), dim_type="DIAMETRIC"))
                self.log("DIMDIAMETER: Created diametric dimension", success=True)
            elif cmd in ("dimangular", "dan"):
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, (0.0, 0.0, 0.0), (50.0, 0.0, 0.0), (35.0, 35.0, 0.0), dim_type="ANGULAR"))
                self.log("DIMANGULAR: Created angular dimension", success=True)
            elif cmd in ("dimarc", "dar"):
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, (0.0, 0.0, 0.0), (30.0, 0.0, 0.0), (20.0, 20.0, 0.0), dim_type="ARC"))
                self.log("DIMARC: Created arc length dimension", success=True)
            elif cmd == "dim":
                self.cmd_mgr.execute(CreateDimensionCommand(self.doc, (0.0, 0.0, 0.0), (50.0, 0.0, 0.0), (25.0, 12.0, 0.0), dim_type="ALIGNED"))
                self.log("DIM: Created AutoCAD dimension", success=True)
            elif cmd in ("leader", "lead"):
                pts = [(0.0, 0.0, 0.0), (25.0, 25.0, 0.0), (45.0, 25.0, 0.0)]
                self.cmd_mgr.execute(CreateLeaderCommand(self.doc, pts))
                self.log("LEADER: Created annotation leader", success=True)
            elif cmd in ("mleader", "mld"):
                pts = [(0.0, 0.0, 0.0), (25.0, 25.0, 0.0), (45.0, 25.0, 0.0)]
                c_str = " ".join(args) if args else "Detail Note"
                self.cmd_mgr.execute(CreateMLeaderCommand(self.doc, pts, content=c_str))
                self.log(f"MLEADER: Created multileader with note '{c_str}'", success=True)
            elif cmd in ("tolerance", "tol", "fcf"):
                t_str = " ".join(args) if args else "[ // | 0.02 | A | B ]"
                self.cmd_mgr.execute(CreateToleranceCommand(self.doc, (0.0, 0.0, 0.0), fcf_text=t_str))
                self.log(f"TOLERANCE: Created GD&T Feature Control Frame {t_str}", success=True)

            # === Blocks & Underlays ===
            elif cmd in ("block", "b"):
                b_name = args[0] if args else "Block1"
                selected = self.doc.get_selected_objects()
                oids = [o.obj_id for o in selected]
                self.cmd_mgr.execute(CreateBlockCommand(self.doc, b_name, (0.0, 0.0, 0.0), oids))
                self.log(f"BLOCK: Defined block '{b_name}' with {len(oids)} entities", success=True)
            elif cmd in ("insert", "i"):
                b_name = args[0] if args else "Block1"
                self.cmd_mgr.execute(InsertBlockCommand(self.doc, b_name, (0.0, 0.0, 0.0)))
                self.log(f"INSERT: Inserted block reference instance '{b_name}'", success=True)
            elif cmd in ("minsert", "mins"):
                b_name = args[0] if args else "Block1"
                r = int(args[1]) if len(args) > 1 else 3
                c = int(args[2]) if len(args) > 2 else 3
                self.cmd_mgr.execute(CreateMInsertBlockCommand(self.doc, b_name, (0.0, 0.0, 0.0), rows=r, cols=c))
                self.log(f"MINSERT: Inserted block array '{b_name}' ({r}x{c})", success=True)
            elif cmd in ("attdef", "att"):
                tag = args[0] if args else "TAG1"
                self.cmd_mgr.execute(CreateAttributeDefCommand(self.doc, tag=tag))
                self.log(f"ATTDEF: Defined attribute definition '{tag}'", success=True)
            elif cmd in ("mview", "viewport"):
                w = float(args[0]) if len(args) > 0 else 120.0
                h = float(args[1]) if len(args) > 1 else 80.0
                self.cmd_mgr.execute(CreateViewportCommand(self.doc, (0.0, 0.0, 0.0), w, h))
                self.log(f"MVIEW: Created paper space viewport window ({w}x{h})", success=True)
            elif cmd in ("camera", "cam"):
                self.cmd_mgr.execute(CreateCameraCommand(self.doc, (100.0, 100.0, 100.0), (0.0, 0.0, 0.0)))
                self.log("CAMERA: Placed 3D perspective camera", success=True)
            elif cmd in ("image", "imageattach", "iat"):
                fpath = " ".join(args).strip("'\"") if args else "image.png"
                self.cmd_mgr.execute(AttachImageCommand(self.doc, fpath))
                self.log(f"IMAGEATTACH: Attached raster image '{fpath}'", success=True)
            elif cmd in ("pdfattach", "dwfattach", "dgnattach"):
                u_type = "PDF" if "pdf" in cmd else ("DWF" if "dwf" in cmd else "DGN")
                fpath = " ".join(args).strip("'\"") if args else f"document.{u_type.lower()}"
                self.cmd_mgr.execute(AttachUnderlayCommand(self.doc, underlay_type=u_type, filepath=fpath))
                self.log(f"{u_type}ATTACH: Attached external underlay '{fpath}'", success=True)
            elif cmd in ("table", "tb"):
                r = int(args[0]) if len(args) > 0 else 4
                c = int(args[1]) if len(args) > 1 else 4
                self.cmd_mgr.execute(CreateTableCommand(self.doc, (0.0, 0.0, 0.0), num_rows=r, num_cols=c))
                self.log(f"TABLE: Created table grid ({r}x{c})", success=True)
            elif cmd in ("light", "pointlight", "spotlight", "distantlight"):
                l_type = "Spot" if "spot" in cmd else ("Distant" if "distant" in cmd else "Point")
                self.cmd_mgr.execute(CreateLightCommand(self.doc, light_type=l_type))
                self.log(f"LIGHT: Created {l_type} light source", success=True)

            # === 3D Surface Modeling ===
            elif cmd in ("planesurf", "psurf"):
                dx = float(args[0]) if len(args) > 0 else 50.0
                dy = float(args[1]) if len(args) > 1 else 30.0
                self.cmd_mgr.execute(CreatePlaneSurfaceCommand(self.doc, dx, dy))
                self.log(f"PLANESURF: Created planar surface ({dx}x{dy})", success=True)
            elif cmd in ("surfextrude", "sext"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("SURFEXTRUDE: Please select a profile curve to extrude first.", error=True)
                else:
                    h = float(args[0]) if args else 30.0
                    self.cmd_mgr.execute(CreateExtrudedSurfaceCommand(self.doc, selected[0].obj_id, height=h))
                    self.log(f"SURFEXTRUDE: Extruded surface with height {h}", success=True)
            elif cmd in ("surfrevolve", "srev"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("SURFREVOLVE: Please select a profile curve to revolve first.", error=True)
                else:
                    ang = float(args[0]) if args else 360.0
                    self.cmd_mgr.execute(CreateRevolvedSurfaceCommand(self.doc, selected[0].obj_id, angle_deg=ang))
                    self.log(f"SURFREVOLVE: Revolved surface by {ang}°", success=True)
            elif cmd in ("surfsweep", "ssw"):
                selected = self.doc.get_selected_objects()
                if len(selected) < 2:
                    self.log("SURFSWEEP: Select 2 objects (Profile and Path curve).", error=True)
                else:
                    self.cmd_mgr.execute(CreateSweptSurfaceCommand(self.doc, selected[0].obj_id, selected[1].obj_id))
                    self.log("SURFSWEEP: Swept surface along path", success=True)
            elif cmd in ("surfloft", "slft"):
                selected = self.doc.get_selected_objects()
                if len(selected) < 2:
                    self.log("SURFLOFT: Select at least 2 cross-section curves.", error=True)
                else:
                    self.cmd_mgr.execute(CreateLoftedSurfaceCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"SURFLOFT: Lofted surface across {len(selected)} sections", success=True)
            elif cmd in ("convtosolid", "c2sol"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("CONVTOSOLID: Select an object to convert to solid.", error=True)
                else:
                    for o in selected:
                        self.cmd_mgr.execute(ConvertToSolidCommand(self.doc, o.obj_id))
                    self.log(f"CONVTOSOLID: Converted {len(selected)} entities to 3D Solid", success=True)
            elif cmd in ("convtosurface", "c2surf"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("CONVTOSURFACE: Select an object to convert to surface.", error=True)
                else:
                    for o in selected:
                        self.cmd_mgr.execute(ConvertToSurfaceCommand(self.doc, o.obj_id))
                    self.log(f"CONVTOSURFACE: Converted {len(selected)} entities to Surface", success=True)
            elif cmd in ("thicken", "thick"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("THICKEN: Select a surface to thicken.", error=True)
                else:
                    t = float(args[0]) if args else 3.0
                    for o in selected:
                        self.cmd_mgr.execute(ThickenSurfaceCommand(self.doc, o.obj_id, thickness=t))
                    self.log(f"THICKEN: Thickened {len(selected)} surfaces by {t}", success=True)

            # === Modify & Editing Operations ===
            elif cmd in ("offset", "o"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("OFFSET: Select an object to offset first.", error=True)
                else:
                    d = float(args[0]) if args else 5.0
                    for o in selected:
                        self.cmd_mgr.execute(OffsetCommand(self.doc, o.obj_id, distance=d))
                    self.log(f"OFFSET: Offset {len(selected)} objects by {d}", success=True)
            elif cmd in ("explode", "x"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("EXPLODE: Select compound objects to explode.", error=True)
                else:
                    for o in selected:
                        self.cmd_mgr.execute(ExplodeCommand(self.doc, o.obj_id))
                    self.log(f"EXPLODE: Exploded {len(selected)} objects into sub-elements", success=True)
            elif cmd in ("join", "j"):
                selected = self.doc.get_selected_objects()
                if len(selected) < 2:
                    self.log("JOIN: Select at least 2 objects to join into a polyline.", error=True)
                else:
                    self.cmd_mgr.execute(JoinCommand(self.doc, [o.obj_id for o in selected]))
                    self.log(f"JOIN: Joined {len(selected)} entities into single polyline", success=True)
            elif cmd in ("trim", "tr"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("TRIM: Select an object to trim.", error=True)
                else:
                    frac = float(args[0]) if args else 0.5
                    for o in selected:
                        self.cmd_mgr.execute(TrimCommand(self.doc, o.obj_id, cut_fraction=frac))
                    self.log(f"TRIM: Trimmed {len(selected)} objects", success=True)
            elif cmd in ("extend", "ex"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("EXTEND: Select an object to extend.", error=True)
                else:
                    ext = float(args[0]) if args else 20.0
                    for o in selected:
                        self.cmd_mgr.execute(ExtendCommand(self.doc, o.obj_id, extension_length=ext))
                    self.log(f"EXTEND: Extended {len(selected)} objects by {ext}", success=True)
            elif cmd in ("break", "br"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("BREAK: Select an object to break.", error=True)
                else:
                    for o in selected:
                        self.cmd_mgr.execute(BreakCommand(self.doc, o.obj_id))
                    self.log(f"BREAK: Broke {len(selected)} objects into segments", success=True)
            elif cmd in ("array", "arrayrect", "ar"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("ARRAY: Select an object to array first.", error=True)
                else:
                    r = int(args[0]) if len(args) > 0 else 3
                    c = int(args[1]) if len(args) > 1 else 4
                    rd = float(args[2]) if len(args) > 2 else 30.0
                    cd = float(args[3]) if len(args) > 3 else 40.0
                    for o in selected:
                        self.cmd_mgr.execute(ArrayRectCommand(self.doc, o.obj_id, rows=r, cols=c, row_dist=rd, col_dist=cd))
                    self.log(f"ARRAYRECT: Created {r}x{c} grid array", success=True)
            elif cmd in ("arraypolar", "arp"):
                selected = self.doc.get_selected_objects()
                if not selected:
                    self.log("ARRAYPOLAR: Select an object to polar array first.", error=True)
                else:
                    cnt = int(args[0]) if args else 6
                    for o in selected:
                        self.cmd_mgr.execute(ArrayPolarCommand(self.doc, o.obj_id, count=cnt))
                    self.log(f"ARRAYPOLAR: Created circular array with {cnt} items", success=True)
            elif cmd in self.custom_commands:
                # Custom plugin command
                self.custom_commands[cmd](*args)
            else:
                self.log(f"Unknown command: '{cmd}'. Type 'help' for available commands.", error=True)
        except Exception as e:
            self.log(f"Error executing command: {e}", error=True)

    def _run_core_benchmark(self):
        """Runs an automated high-performance benchmark comparing C++ Core vs Python fallback."""
        import time
        import numpy as np

        self.log("Running Core Computation Benchmark (5,000 raycasts & mesh generation)...")
        QApp = QtWidgets.QApplication.instance()
        if QApp:
            QApp.processEvents()

        # Generate sphere test mesh
        orig_backend = ComputationEngine.is_cpp_active()

        # 1. C++ Benchmark
        ComputationEngine.set_backend("cpp")
        t0 = time.perf_counter()
        mesh_cpp = ComputationEngine.generate_sphere(15.0, rings=30, sectors=60)
        ray_origin = np.array([0.0, 0.0, 40.0], dtype=np.float32)
        ray_dir = np.array([0.0, 0.0, -1.0], dtype=np.float32)
        pos = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        for _ in range(5000):
            ComputationEngine.raycast_mesh(ray_origin, ray_dir, pos, mesh_cpp.vertices, mesh_cpp.triangles)
        t_cpp = (time.perf_counter() - t0) * 1000.0

        # 2. Python Benchmark
        ComputationEngine.set_backend("python")
        t0 = time.perf_counter()
        mesh_py = ComputationEngine.generate_sphere(15.0, rings=30, sectors=60)
        for _ in range(5000):
            ComputationEngine.raycast_mesh(ray_origin, ray_dir, pos, mesh_py.vertices, mesh_py.triangles)
        t_py = (time.perf_counter() - t0) * 1000.0

        # Restore original backend
        ComputationEngine.set_backend("cpp" if orig_backend else "python")

        speedup = (t_py / max(1e-4, t_cpp)) if t_cpp > 0 else 1.0
        self.log(f"  C++ Native Core:   {t_cpp:.2f} ms")
        self.log(f"  Python Fallback:   {t_py:.2f} ms")
        self.log(f"  Performance Ratio: {speedup:.1f}x FASTER with C++ Native Engine!")

    def _handle_layer_command(self, args: list[str]):
        """AutoCAD LAYER command: manages layers, colors, and visibility."""
        if not args or args[0].lower() in ("list", "?"):
            self.log("=== AutoCAD Layer Table ===")
            self.log(f"{'Name':<18} {'Status':<12} {'Color (RGBA)':<24} {'Entities'}")
            self.log("-" * 68)
            counts = {}
            for obj in self.doc.get_all_objects():
                counts[obj.layer] = counts.get(obj.layer, 0) + 1

            for name, layer in self.doc.layers.items():
                status = []
                status.append("On" if layer.is_on else "Off")
                if layer.is_frozen:
                    status.append("Frozen")
                if layer.is_locked:
                    status.append("Locked")
                status_str = "/".join(status)
                col_str = f"({layer.color[0]:.2f}, {layer.color[1]:.2f}, {layer.color[2]:.2f})"
                n_ent = counts.get(name, 0)
                self.log(f"{name:<18} {status_str:<12} {col_str:<24} {n_ent}")
        else:
            sub = args[0].lower()
            if sub == "on" and len(args) > 1:
                target = args[1]
                self.doc.set_layer_visibility(target, True)
                self.log(f"Layer '{target}' turned ON.")
            elif sub == "off" and len(args) > 1:
                target = args[1]
                self.doc.set_layer_visibility(target, False)
                self.log(f"Layer '{target}' turned OFF.")
            elif sub == "freeze" and len(args) > 1:
                target = args[1]
                self.doc.set_layer_frozen(target, True)
                self.log(f"Layer '{target}' FROZEN.")
            elif sub == "thaw" and len(args) > 1:
                target = args[1]
                self.doc.set_layer_frozen(target, False)
                self.log(f"Layer '{target}' THAWED.")
            else:
                self.log("Usage: LAYER [list | on <name> | off <name> | freeze <name> | thaw <name>]", error=True)
