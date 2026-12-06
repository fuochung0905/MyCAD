# -*- coding: utf-8 -*-
"""
MyCAD Main Window
Combines:
- AutoCAD VPORTS Multi-Viewport Tiling (Single, Two Vertical/Horizontal, Four Equal)
- Multi-document Drawing Tabs bar ([ Drawing1.dwg ✕ ] [ Drawing2.dwg ✕ ] [ + ])
- AutoCAD Model Space / Paper Space Layout tabs ([ Model ] [ Layout1 ] [ Layout2 ] [ + ])
- Full AutoCAD Properties PaletteSet (Ctrl+1) with collapsible sections & Auto-Hide
- Dynamic Selection Box (Window / Crossing), Sub-Entity picking (selectnested), and Orbit-around-selection
- APPLOAD/NETLOAD Dynamic Plugin Loader and Command Prompt
"""

from __future__ import annotations
import os
from typing import Callable, Optional
from PySide6 import QtCore, QtGui, QtWidgets

try:
    from ..core.document import CADDocument
    from ..commands.command_manager import CommandManager
    from ..commands.primitive_commands import (
        CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
        CreateLineCommand, CreateCircleCommand, CreateArcCommand, DeleteObjectCommand
    )
    from ..core.jig import (
        BoxJig, CylinderJig, MoveJig, LineJig, CircleJig, ArcJig, SphereJig,
        ConeJig, PyramidJig, WedgeJig, TorusJig, RectangleJig, PolygonJig, EllipseJig, PolylineJig
    )
    from ..core.plugin_manager import PluginManager
    from ui.viewport import CADViewport
    from .viewport_container import CADViewportContainer
    from .feature_tree import FeatureTreeWidget
    from .properties_palette import PropertiesPaletteSet
    from .console_widget import ConsoleWidget
    from .appload_dialog import ApploadDialog
    from .drawing_tabs import DrawingTabBar
    from .layout_tabs import SpaceTabBar
    from .layout_view import PaperSpaceWidget
    from .ribbon import AutoCADRibbon
    from .loading_overlay import CADLoadingOverlay
    from ..core.autocad_loader import AutoCADLoader, AutoCADLoadResult
    from ..core.multithreaded_loader import CADBackgroundLoader
except (ImportError, ValueError):
    from core.document import CADDocument
    from commands.command_manager import CommandManager
    from commands.primitive_commands import (
        CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
        CreateLineCommand, CreateCircleCommand, CreateArcCommand, DeleteObjectCommand
    )
    from core.jig import (
        BoxJig, CylinderJig, MoveJig, LineJig, CircleJig, ArcJig, SphereJig,
        ConeJig, PyramidJig, WedgeJig, TorusJig, RectangleJig, PolygonJig, EllipseJig, PolylineJig
    )
    from core.plugin_manager import PluginManager
    from ui.viewport import CADViewport
    from ui.viewport_container import CADViewportContainer
    from ui.feature_tree import FeatureTreeWidget
    from ui.properties_palette import PropertiesPaletteSet
    from ui.console_widget import ConsoleWidget
    from ui.appload_dialog import ApploadDialog
    from ui.drawing_tabs import DrawingTabBar
    from ui.layout_tabs import SpaceTabBar
    from ui.layout_view import PaperSpaceWidget
    from ui.ribbon import AutoCADRibbon
    from ui.loading_overlay import CADLoadingOverlay
    from core.autocad_loader import AutoCADLoader, AutoCADLoadResult
    from core.multithreaded_loader import CADBackgroundLoader


DARK_THEME_QSS = """
QMainWindow {
    background-color: #1A1C20;
}
QToolBar {
    background: #20242A;
    border-bottom: 1px solid #2B3038;
    padding: 3px;
    spacing: 4px;
}
QToolButton {
    background: transparent;
    color: #CBD5E1;
    border: 1px solid transparent;
    border-radius: 3px;
    padding: 4px 8px;
    font-weight: 500;
}
QToolButton:hover {
    background: #2D333D;
    border-color: #007ACC;
    color: #FFFFFF;
}
QToolButton:pressed {
    background: #007ACC;
    color: #FFFFFF;
}
QDockWidget {
    color: #CBD5E1;
    font-weight: bold;
}
QDockWidget::title {
    background: #23272F;
    text-align: left;
    padding: 6px;
    border-bottom: 1px solid #2B3038;
}
QTreeWidget, QPlainTextEdit, QFrame {
    background-color: #1A1D22;
    color: #E2E8F0;
    border: 1px solid #282C34;
}
QHeaderView::section {
    background-color: #23272F;
    color: #CBD5E1;
    padding: 4px;
    border: 1px solid #2B3038;
    font-weight: bold;
}
QStatusBar {
    background: #0078D7;
    color: #FFFFFF;
    font-weight: bold;
}
"""


class DrawingSession:
    """Encapsulates an open CAD drawing document with viewports and paper space layouts."""

    def __init__(self, name: str, parent: QtWidgets.QWidget):
        self.name = name
        self.doc = CADDocument()
        self.cmd_mgr = CommandManager()
        self.container = CADViewportContainer(self.doc, parent)
        self.paper_space = PaperSpaceWidget(self.doc, "Layout1", parent)

        # Space stack: 0 = 3D Model Space (tiled viewports), 1 = Paper Space (Plot sheet)
        self.space_stack = QtWidgets.QStackedWidget(parent)
        self.space_stack.addWidget(self.container)
        self.space_stack.addWidget(self.paper_space)

        # Space Tab Bar (Bottom: [ Model ] [ Layout1 ] [ Layout2 ] [ + ])
        self.space_tabs = SpaceTabBar(parent)
        self.space_tabs.space_changed.connect(self._on_space_changed)

        # Container widget for this drawing tab
        self.widget = QtWidgets.QWidget(parent)
        vbox = QtWidgets.QVBoxLayout(self.widget)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)
        vbox.addWidget(self.space_stack, stretch=1)
        vbox.addWidget(self.space_tabs, stretch=0)

        # AutoCAD Viewport Loading Overlay (Covers viewport and blocks interaction while loading)
        self.loading_overlay = CADLoadingOverlay(self.container)
        self.bg_loader: Optional[CADBackgroundLoader] = None

    def _on_space_changed(self, name: str, is_paper: bool):
        if is_paper:
            self.paper_space.layout_name = name
            self.paper_space.update()
            self.space_stack.setCurrentIndex(1)
        else:
            self.space_stack.setCurrentIndex(0)


class MainWindow(QtWidgets.QMainWindow):
    """The central CAD application window with AutoCAD multi-drawing and multi-viewport engine."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("MyCAD Studio - AutoCAD-Grade Viewport, VPORTS & Multi-Document Engine")
        self.resize(1340, 880)
        self.setStyleSheet(DARK_THEME_QSS)

        self.drawing_sessions: list[DrawingSession] = []
        self.active_session_idx = 0
        self.status_bar = self.statusBar()
        self.setAcceptDrops(True)

        # Central Layout: Ribbon + Top Drawing Tabs + Central Drawings Stack
        central_container = QtWidgets.QWidget(self)
        self.central_vbox = QtWidgets.QVBoxLayout(central_container)
        self.central_vbox.setContentsMargins(0, 0, 0, 0)
        self.central_vbox.setSpacing(0)

        # 1. Top Drawing Tabs Bar ([ Drawing1.dwg ✕ ] [ Drawing2.dwg ✕ ] [ + ])
        self.drawing_tabs = DrawingTabBar(self)
        self.drawing_tabs.current_changed.connect(self._on_switch_drawing)
        self.drawing_tabs.close_requested.connect(self._on_close_drawing)
        self.drawing_tabs.new_drawing_requested.connect(self._cmd_new_drawing)
        self.central_vbox.addWidget(self.drawing_tabs)

        # 2. Central Drawings Stack
        self.drawings_stack = QtWidgets.QStackedWidget(self)
        self.central_vbox.addWidget(self.drawings_stack, stretch=1)
        self.setCentralWidget(central_container)

        # 3. Initialize First Drawing Session (Drawing1.dwg with Demo part)
        self._create_drawing_session("Drawing1.dwg", with_demo=True)

        # 4. Plugin Manager
        self.plugin_mgr = PluginManager(self)

        # 4. Dock Panels (Feature Tree, Properties PaletteSet, CLI Console)
        self._init_dock_widgets()

        # 5. Actions, Menus, Ribbon & Toolbars
        self._init_actions()
        self._init_menus()
        self._init_ribbon()
        self._init_toolbars()
        self._refresh_layers_ui()

        if os.environ.get("MYCAD_AUTO_BRIDGE") == "1":
            bridge_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins", "mastercad_bridge.py")
            if os.path.exists(bridge_path):
                self.plugin_mgr.load_plugin(bridge_path)

        # 6. Status Bar
        self.status_bar = self.statusBar()
        self._init_drafting_status_buttons()
        self._update_status()

        # Multithreaded Background Loader & Progressive Streaming
        self._bg_loader: Optional[CADBackgroundLoader] = None
        self._loader_generation: int = 0
        self._loader_progress_bar = QtWidgets.QProgressBar()
        self._loader_progress_bar.setRange(0, 100)
        self._loader_progress_bar.setValue(0)
        self._loader_progress_bar.setTextVisible(True)
        self._loader_progress_bar.setFixedHeight(16)
        self._loader_progress_bar.setFixedWidth(170)
        self._loader_progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #3A404A;
                border-radius: 3px;
                background-color: #1A1C20;
                text-align: center;
                color: #A0C8F0;
                font-family: 'Segoe UI', Arial;
                font-size: 10px;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #007ACC;
                border-radius: 2px;
            }
        """)
        self._loader_progress_bar.hide()
        self.status_bar.addPermanentWidget(self._loader_progress_bar)

        # Hook active viewport signals
        self._hook_viewport_signals(self.viewport)
        self.console.appload_requested.connect(self.show_appload_dialog)

    # --- Active Session Properties ---

    @property
    def current_session(self) -> DrawingSession:
        return self.drawing_sessions[self.active_session_idx]

    @property
    def doc(self) -> CADDocument:
        return self.current_session.doc

    @property
    def cmd_mgr(self) -> CommandManager:
        return self.current_session.cmd_mgr

    @property
    def viewport_container(self) -> CADViewportContainer:
        return self.current_session.container

    @property
    def viewport(self) -> CADViewport:
        """Returns currently active 3D CADViewport."""
        return self.viewport_container.active_viewport

    # --- Drawing Management ---

    def _create_drawing_session(self, name: str, with_demo: bool = False):
        session = DrawingSession(name, self)
        if with_demo:
            session.cmd_mgr.execute(CreateBoxCommand(session.doc, 25.0, 15.0, 25.0, (0.0, 7.5, 0.0), name="Base_Box"))
            session.cmd_mgr.execute(CreateCylinderCommand(session.doc, 6.0, 15.0, (0.0, 22.5, 0.0), name="Top_Cylinder"))
            session.container.frame_all()

        session.container.active_viewport_changed.connect(self._on_active_viewport_changed)

        self.drawing_sessions.append(session)
        self.drawings_stack.addWidget(session.widget)
        tab_idx = self.drawing_tabs.add_drawing_tab(name)
        self._switch_drawing(tab_idx)
        return session

    def _switch_drawing(self, idx: int):
        if not (0 <= idx < len(self.drawing_sessions)):
            return
        self.active_session_idx = idx
        self.drawings_stack.setCurrentIndex(idx)
        session = self.current_session

        # Re-link docks if already created
        if hasattr(self, "feature_tree"):
            self.feature_tree.set_document(session.doc, session.cmd_mgr)
        if hasattr(self, "prop_panel"):
            self.prop_panel.set_document(session.doc, session.cmd_mgr)
        if hasattr(self, "console"):
            self.console.set_document(session.doc, session.cmd_mgr)

        session.doc.add_listener(on_doc_changed=self._update_status)
        self._hook_viewport_signals(session.container.active_viewport)
        self._update_status()
        self._refresh_layers_ui()

    def _on_switch_drawing(self, idx: int):
        self._switch_drawing(idx)

    def _on_close_drawing(self, idx: int):
        if len(self.drawing_sessions) <= 1:
            # AutoCAD standard: Closing the last open drawing creates a clean Drawing1.dwg
            self.console.log("Closed drawing. Opened new clean drawing: Drawing1.dwg")
            old_session = self.drawing_sessions.pop(0)
            self.drawings_stack.removeWidget(old_session.widget)
            self.drawing_tabs.remove_drawing_tab(0)
            self._create_drawing_session("Drawing1.dwg", with_demo=False)
            self._switch_drawing(0)
            self.drawing_tabs.set_current_index(0)
            return

        session = self.drawing_sessions.pop(idx)
        self.drawings_stack.removeWidget(session.widget)
        self.drawing_tabs.remove_drawing_tab(idx)
        new_idx = min(idx, len(self.drawing_sessions) - 1)
        self._switch_drawing(new_idx)
        self.drawing_tabs.set_current_index(new_idx)

    def _cmd_new_drawing(self):
        idx = len(self.drawing_sessions) + 1
        name = f"Drawing{idx}.dwg"
        self._create_drawing_session(name, with_demo=False)
        self.console.log(f"New drawing created: {name}")

    def open_drawing_dialog(self, filepath: Optional[str] = None):
        """AutoCAD OPEN: Opens an AutoCAD drawing file dialog (.dxf, .dwg) and loads the drawing into view."""
        if not filepath:
            path, _ = QtWidgets.QFileDialog.getOpenFileName(
                self,
                "Open AutoCAD Drawing (DWG / DXF)",
                "",
                "AutoCAD Drawings (*.dxf *.dwg);;DXF Files (*.dxf);;DWG Files (*.dwg);;All Files (*.*)"
            )
            if not path:
                return
            filepath = path

        self.load_autocad_file(filepath)

    def load_autocad_file(self, filepath: str, asynchronous: bool = True):
        """
        AutoCAD OPEN Pipeline:
        1. Creates a brand new DrawingSession (new drawing tab) with the file name.
        2. Activates CADLoadingOverlay over the new drawing viewport and blocks interaction.
        3. Background worker thread streams layers and entities without stalling UI.
        4. Once loading reaches 100%, dismisses overlay, enables interaction, and triggers zoom extents.
        """
        fname = os.path.basename(filepath)
        acad_ver = AutoCADLoader.detect_acad_version(filepath)

        # 1. Create a NEW drawing session tab for the opened drawing
        session = self._create_drawing_session(fname, with_demo=False)
        session.doc.current_drawing_path = filepath

        self._loader_generation += 1
        gen_id = self._loader_generation

        # 2. Block viewport interaction and display Loading Overlay
        session.container.setEnabled(False)
        session.loading_overlay.show_loading(filepath=filepath, acad_ver=acad_ver)
        self._loader_progress_bar.setValue(5)
        self._loader_progress_bar.show()
        self.statusBar().showMessage(f"Đang mở bản vẽ mới: '{fname}'...")

        if not asynchronous:
            QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
            try:
                res = AutoCADLoader.load_file(filepath, session.doc)
                self._on_session_finished(session, res, gen_id)
            finally:
                QtWidgets.QApplication.restoreOverrideCursor()
            return

        # 3. Launch background worker thread bound specifically to this session
        loader = CADBackgroundLoader(filepath, generation_id=gen_id, chunk_size=1000)
        session.bg_loader = loader
        self._bg_loader = loader

        loader.sig_layers_ready.connect(lambda layers, gid, s=session: self._on_session_layers_ready(s, layers, gid))
        loader.sig_chunk_ready.connect(lambda objs, idx, total, pct, gid, s=session: self._on_session_chunk_ready(s, objs, idx, total, pct, gid))
        loader.sig_progress.connect(lambda txt, pct, gid, s=session: self._on_session_progress(s, txt, pct, gid))
        loader.sig_finished.connect(lambda res, gid, s=session: self._on_session_finished(s, res, gid))
        loader.sig_error.connect(lambda err, gid, s=session: self._on_session_error(s, err, gid))
        loader.start()

    def _on_session_layers_ready(self, session: DrawingSession, layers_dict: dict, gen_id: int):
        for layer in layers_dict.values():
            session.doc.add_layer(layer, notify=False)
        if session == self.current_session:
            self._refresh_layers_ui()

    def _on_session_chunk_ready(self, session: DrawingSession, chunk_objs: list, chunk_idx: int, total_count: int, pct: float, gen_id: int):
        session.doc.add_objects(chunk_objs)
        session.loading_overlay.set_chunk_progress(chunk_idx, total_count, pct)
        if self._loader_progress_bar:
            self._loader_progress_bar.setValue(int(pct))

    def _on_session_progress(self, session: DrawingSession, status_text: str, pct: float, gen_id: int):
        session.loading_overlay.set_progress(pct, status_text)
        if self._loader_progress_bar:
            self._loader_progress_bar.setValue(int(pct))
        if session == self.current_session:
            self.statusBar().showMessage(status_text)

    def _on_session_finished(self, session: DrawingSession, res: AutoCADLoadResult, gen_id: int):
        self._loader_progress_bar.hide()
        fname = os.path.basename(res.filepath)

        if res.success:
            session.doc.header_vars["$EXTMIN"] = res.extents_min
            session.doc.header_vars["$EXTMAX"] = res.extents_max
            session.doc.header_vars["$ACADVER"] = res.acad_version
            session.doc.get_spatial_arrays()

            def _unlock_and_frame():
                # Re-enable interaction on viewport once loading is 100% complete
                session.container.setEnabled(True)
                vp = session.container.active_viewport
                if vp:
                    vp.zoom_extents(animate=False)
                    vp.update()
                if session == self.current_session:
                    self._refresh_layers_ui()
                    self._update_status()

            session.loading_overlay.finish_loading(
                total_entities=res.object_count,
                duration_sec=res.duration_sec,
                callback=_unlock_and_frame
            )

            self.console.log(
                f"AutoCAD Drawing Loaded in New Tab: '{fname}' | {res.acad_version} | "
                f"{res.object_count:,} entities | {res.layer_count} layers | "
                f"Extents: [{res.extents_min[0]:.1f}, {res.extents_min[1]:.1f}, {res.extents_min[2]:.1f}] to "
                f"[{res.extents_max[0]:.1f}, {res.extents_max[1]:.1f}, {res.extents_max[2]:.1f}] ({res.duration_sec*1000:.1f}ms) [Multithreaded Streaming]",
                success=True
            )
            self.setWindowTitle(f"MyCAD 2026 - [{fname}]")
            self.statusBar().showMessage(f"Ready | Loaded '{fname}' ({res.object_count:,} entities in {res.duration_sec:.2f}s)", 6000)
        else:
            session.loading_overlay.show_error(res.error_message)
            session.container.setEnabled(True)
            self.console.log(f"AutoCAD Open Failed: {res.error_message}", error=True)
            QtWidgets.QMessageBox.warning(self, "Open AutoCAD File", res.error_message)

    def _on_session_error(self, session: DrawingSession, error_msg: str, gen_id: int):
        self._loader_progress_bar.hide()
        session.loading_overlay.show_error(error_msg)
        session.container.setEnabled(True)
        self.console.log(f"AutoCAD Open Error: {error_msg}", error=True)
        QtWidgets.QMessageBox.warning(self, "Open AutoCAD File", error_msg)
        self.statusBar().showMessage("Error loading drawing.", 5000)

    def closeEvent(self, event: QtGui.QCloseEvent):
        """Ensures all background worker threads across all drawing sessions are safely terminated upon window closure."""
        for s in self.drawing_sessions:
            if getattr(s, "bg_loader", None) and s.bg_loader.isRunning():
                s.bg_loader.cancel()
                s.bg_loader.wait(300)
        if self._bg_loader and self._bg_loader.isRunning():
            self._bg_loader.cancel()
            self._bg_loader.wait(300)
        super().closeEvent(event)

    def save_drawing_dialog(self):
        """AutoCAD SAVEAS / DXFOUT: Exports current drawing to standard AutoCAD DXF or DWG."""
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save AutoCAD Drawing",
            "drawing.dxf",
            "AutoCAD DXF (*.dxf);;AutoCAD DWG (*.dwg);;All Files (*.*)"
        )
        if not path:
            return

        fname = os.path.basename(path)
        self.statusBar().showMessage(f"Saving drawing to '{fname}'...")
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        QtWidgets.QApplication.processEvents()

        try:
            ok = AutoCADLoader.export_dxf(self.doc, path)
        finally:
            QtWidgets.QApplication.restoreOverrideCursor()

        if ok:
            self.console.log(f"Drawing exported successfully to '{path}'", success=True)
            self.statusBar().showMessage(f"Saved: '{fname}'", 5000)
        else:
            self.console.log(f"Failed to export drawing to '{path}'", error=True)
            self.statusBar().showMessage("Failed to save drawing.", 5000)

    def dragEnterEvent(self, event: QtGui.QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(('.dxf', '.dwg')):
                    event.acceptProposedAction()
                    return
        super().dragEnterEvent(event)

    def dropEvent(self, event: QtGui.QDropEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                fpath = url.toLocalFile()
                if fpath.lower().endswith(('.dxf', '.dwg')):
                    self.load_autocad_file(fpath)
                    event.acceptProposedAction()
                    return
        super().dropEvent(event)

    def _on_active_viewport_changed(self, new_vp: CADViewport):
        self._hook_viewport_signals(new_vp)
        self._update_status()

    def _hook_viewport_signals(self, vp: CADViewport):
        try:
            vp.jig_prompt_changed.connect(self._on_jig_prompt, QtCore.Qt.ConnectionType.UniqueConnection)
        except Exception:
            pass
        try:
            vp.jig_finished.connect(self._update_status, QtCore.Qt.ConnectionType.UniqueConnection)
        except Exception:
            pass
        try:
            vp.render_stats_changed.connect(self._on_render_stats, QtCore.Qt.ConnectionType.UniqueConnection)
        except Exception:
            pass
        try:
            vp.lod_stats_changed.connect(self._on_lod_stats, QtCore.Qt.ConnectionType.UniqueConnection)
        except Exception:
            pass
        try:
            vp.drafting_settings_changed.connect(self._sync_drafting_buttons, QtCore.Qt.ConnectionType.UniqueConnection)
        except Exception:
            pass

    def _init_drafting_status_buttons(self):
        """Initializes official AutoCAD Drafting Settings toggle buttons on the status bar."""
        self.drafting_btns: dict[str, QtWidgets.QPushButton] = {}

        specs = [
            ("GRID", "GRID", "Toggle Display Grid (F7)", lambda: self._toggle_drafting("grid")),
            ("SNAP", "SNAP", "Snap Mode: Position Quantization (F9)", lambda: self._toggle_drafting("snap")),
            ("ORTHO", "ORTHO", "Ortho Mode: Direction Constraint (F8)", lambda: self._toggle_drafting("ortho")),
            ("POLAR", "POLAR", "Polar Tracking: Angular Constraint (F10)", lambda: self._toggle_drafting("polar")),
            ("OSNAP", "OSNAP", "Object Snap: Geometric Feature Detection (F3)", lambda: self._toggle_drafting("osnap")),
            ("OTRACK", "OTRACK", "Object Snap Tracking (F11)", lambda: self._toggle_drafting("otrack")),
            ("DUCS", "DUCS", "Dynamic UCS: 3D Face Alignment (F6)", lambda: self._toggle_drafting("ducs")),
            ("DYN", "DYN", "Dynamic Input: Floating HUD (F12)", lambda: self._toggle_drafting("dyn")),
            ("CYCLE", "CYCLE", "Selection Cycling: Overlapping Entity Selection (Ctrl+W)", lambda: self._toggle_drafting("cycle")),
        ]

        for key, text, tip, handler in specs:
            btn = QtWidgets.QPushButton(text)
            btn.setCheckable(True)
            btn.setToolTip(tip)
            btn.setFixedHeight(20)
            btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(handler)
            self.status_bar.addPermanentWidget(btn)
            self.drafting_btns[key] = btn

        self._sync_drafting_buttons()

    def _toggle_drafting(self, name: str):
        vp = self.viewport
        if not hasattr(vp, "drafting"):
            return
        d = vp.drafting
        console = getattr(self, "console", None)

        if name == "grid":
            d.grid_enabled = not d.grid_enabled
            vp.show_grid = d.grid_enabled
            if console: console.log(f"<Grid {'ON' if d.grid_enabled else 'OFF'}>")
        elif name == "snap":
            d.snap_enabled = not d.snap_enabled
            if console: console.log(f"<Snap {'ON' if d.snap_enabled else 'OFF'}>")
        elif name == "ortho":
            d.ortho_enabled = not d.ortho_enabled
            if d.ortho_enabled: d.polar_enabled = False
            if console: console.log(f"<Ortho {'ON' if d.ortho_enabled else 'OFF'}>")
        elif name == "polar":
            d.polar_enabled = not d.polar_enabled
            if d.polar_enabled: d.ortho_enabled = False
            if console: console.log(f"<Polar Tracking {'ON' if d.polar_enabled else 'OFF'}>")
        elif name == "osnap":
            d.osnap_enabled = not d.osnap_enabled
            if not d.osnap_enabled and hasattr(vp, "selection_box"):
                vp.selection_box.clear_osnap()
            if console: console.log(f"<Osnap {'ON' if d.osnap_enabled else 'OFF'}>")
        elif name == "otrack":
            d.otrack_enabled = not d.otrack_enabled
            if console: console.log(f"<Object Snap Tracking {'ON' if d.otrack_enabled else 'OFF'}>")
        elif name == "ducs":
            d.ducs_enabled = not d.ducs_enabled
            if console: console.log(f"<Dynamic UCS {'ON' if d.ducs_enabled else 'OFF'}>")
        elif name == "dyn":
            d.dyn_enabled = not d.dyn_enabled
            if not d.dyn_enabled and hasattr(vp, "selection_box"):
                vp.selection_box.clear_dynamic_input()
            if console: console.log(f"<Dynamic Input {'ON' if d.dyn_enabled else 'OFF'}>")
        elif name == "cycle":
            d.selection_cycling = not d.selection_cycling
            if console: console.log(f"<Selection Cycling {'ON' if d.selection_cycling else 'OFF'}>")

        vp.update()
        self._sync_drafting_buttons()

    def _sync_drafting_buttons(self):
        vp = self.viewport
        if not hasattr(vp, "drafting") or not hasattr(self, "drafting_btns"):
            return
        d = vp.drafting
        states = {
            "GRID": d.grid_enabled,
            "SNAP": d.snap_enabled,
            "ORTHO": d.ortho_enabled,
            "POLAR": d.polar_enabled,
            "OSNAP": d.osnap_enabled,
            "OTRACK": d.otrack_enabled,
            "DUCS": d.ducs_enabled,
            "DYN": d.dyn_enabled,
            "CYCLE": d.selection_cycling,
        }
        for key, active in states.items():
            btn = self.drafting_btns.get(key)
            if btn:
                btn.setChecked(bool(active))
                if active:
                    btn.setStyleSheet("background-color: #007acc; color: white; border: 1px solid #1f8ad2; border-radius: 2px; padding: 1px 5px; font-weight: bold; font-size: 10px;")
                else:
                    btn.setStyleSheet("background-color: #242830; color: #788290; border: 1px solid #363c48; border-radius: 2px; padding: 1px 5px; font-size: 10px;")

    def _on_lod_stats(self, counts: dict, reduction_pct: float):
        self._update_status()

    # --- Dock Panels ---

    def _init_dock_widgets(self):
        # Left Dock: Feature Tree
        self.dock_tree = QtWidgets.QDockWidget("Feature Tree", self)
        self.dock_tree.setAllowedAreas(QtCore.Qt.DockWidgetArea.LeftDockWidgetArea | QtCore.Qt.DockWidgetArea.RightDockWidgetArea)
        self.feature_tree = FeatureTreeWidget(self.doc, self.cmd_mgr, self)
        self.dock_tree.setWidget(self.feature_tree)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_tree)

        # Right Dock: AutoCAD Properties PaletteSet (Ctrl+1)
        self.dock_prop = QtWidgets.QDockWidget("Properties", self)
        self.dock_prop.setAllowedAreas(QtCore.Qt.DockWidgetArea.LeftDockWidgetArea | QtCore.Qt.DockWidgetArea.RightDockWidgetArea)
        self.prop_panel = PropertiesPaletteSet(self.doc, self.cmd_mgr, self)
        self.dock_prop.setWidget(self.prop_panel)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.RightDockWidgetArea, self.dock_prop)

        # Bottom Dock: Command Console (CLI)
        self.dock_console = QtWidgets.QDockWidget("Command Prompt", self)
        self.dock_console.setAllowedAreas(QtCore.Qt.DockWidgetArea.BottomDockWidgetArea)
        self.console = ConsoleWidget(self.doc, self.cmd_mgr, self)
        self.dock_console.setWidget(self.console)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.BottomDockWidgetArea, self.dock_console)

    def _init_actions(self):
        # File & Document
        self.act_new_dwg = QtGui.QAction("New Drawing", self)
        self.act_new_dwg.setShortcut(QtGui.QKeySequence("Ctrl+N"))
        self.act_new_dwg.triggered.connect(self._cmd_new_drawing)

        self.act_open_dwg = QtGui.QAction("Open AutoCAD File (.dxf, .dwg)...", self)
        self.act_open_dwg.setShortcut(QtGui.QKeySequence("Ctrl+O"))
        self.act_open_dwg.setToolTip("Open Autodesk AutoCAD Drawing (.dxf, .dwg) [OPEN / DXFIN]")
        self.act_open_dwg.triggered.connect(lambda: self.open_drawing_dialog())

        self.act_save_dwg = QtGui.QAction("Save As AutoCAD DXF...", self)
        self.act_save_dwg.setShortcut(QtGui.QKeySequence("Ctrl+S"))
        self.act_save_dwg.setToolTip("Export Drawing to Autodesk DXF format [DXFOUT / SAVEAS]")
        self.act_save_dwg.triggered.connect(lambda: self.save_drawing_dialog())

        # Interactive Jigs
        self.act_jig_box = QtGui.QAction("Box Jig", self)
        self.act_jig_box.setToolTip("Create Box interactively with real-time mouse preview (AutoCAD Jig)")
        self.act_jig_box.triggered.connect(self._cmd_start_box_jig)

        self.act_jig_cyl = QtGui.QAction("Cylinder Jig", self)
        self.act_jig_cyl.setToolTip("Create Cylinder interactively with dynamic radius preview")
        self.act_jig_cyl.triggered.connect(self._cmd_start_cylinder_jig)

        self.act_jig_move = QtGui.QAction("Move Jig", self)
        self.act_jig_move.setToolTip("Move selected object with dynamic ghost preview")
        self.act_jig_move.triggered.connect(self._cmd_start_move_jig)

        self.act_jig_rotate3d = QtGui.QAction("3D Rotate", self)
        self.act_jig_rotate3d.setToolTip("Rotate selected 3D object around X/Y/Z axis (AutoCAD 3DROTATE)")
        self.act_jig_rotate3d.triggered.connect(lambda: self.console.execute_command("3drotate"))

        self.act_jig_scale3d = QtGui.QAction("3D Scale", self)
        self.act_jig_scale3d.setToolTip("Scale selected 3D object proportionally in 3D (AutoCAD 3DSCALE)")
        self.act_jig_scale3d.triggered.connect(lambda: self.console.execute_command("3dscale"))

        self.act_new_sphere = QtGui.QAction("Sphere Jig", self)
        self.act_new_sphere.setToolTip("Create Sphere interactively with real-time 3D preview (AutoCAD Jig)")
        self.act_new_sphere.triggered.connect(self._cmd_start_sphere_jig)

        self.act_new_line = QtGui.QAction("Line Jig", self)
        self.act_new_line.setToolTip("Create Line interactively with real-time rubber-band preview (AutoCAD LINE)")
        self.act_new_line.triggered.connect(self._cmd_start_line_jig)

        self.act_new_circle = QtGui.QAction("Circle Jig", self)
        self.act_new_circle.setToolTip("Create Circle interactively with dynamic radius preview (AutoCAD CIRCLE)")
        self.act_new_circle.triggered.connect(self._cmd_start_circle_jig)

        self.act_new_arc = QtGui.QAction("Arc Jig", self)
        self.act_new_arc.setToolTip("Create 3-Point Arc interactively with real-time 3D curve preview (AutoCAD ARC)")
        self.act_new_arc.triggered.connect(self._cmd_start_arc_jig)

        self.act_new_cone = QtGui.QAction("Cone Jig", self)
        self.act_new_cone.setToolTip("Create Cone interactively with real-time 3D preview (AutoCAD CONE)")
        self.act_new_cone.triggered.connect(self._cmd_start_cone_jig)

        self.act_new_pyramid = QtGui.QAction("Pyramid Jig", self)
        self.act_new_pyramid.setToolTip("Create Pyramid interactively with real-time 3D preview (AutoCAD PYRAMID)")
        self.act_new_pyramid.triggered.connect(self._cmd_start_pyramid_jig)

        self.act_new_wedge = QtGui.QAction("Wedge Jig", self)
        self.act_new_wedge.setToolTip("Create Wedge interactively with real-time 3D preview (AutoCAD WEDGE)")
        self.act_new_wedge.triggered.connect(self._cmd_start_wedge_jig)

        self.act_new_torus = QtGui.QAction("Torus Jig", self)
        self.act_new_torus.setToolTip("Create Torus interactively with real-time 3D preview (AutoCAD TORUS)")
        self.act_new_torus.triggered.connect(self._cmd_start_torus_jig)

        self.act_new_polyline = QtGui.QAction("Polyline Jig", self)
        self.act_new_polyline.setToolTip("Create Polyline interactively (AutoCAD PLINE)")
        self.act_new_polyline.triggered.connect(self._cmd_start_polyline_jig)

        self.act_new_rect = QtGui.QAction("Rectangle Jig", self)
        self.act_new_rect.setToolTip("Create Rectangle interactively (AutoCAD RECTANG)")
        self.act_new_rect.triggered.connect(self._cmd_start_rect_jig)

        self.act_new_polygon = QtGui.QAction("Polygon Jig", self)
        self.act_new_polygon.setToolTip("Create Polygon interactively (AutoCAD POLYGON)")
        self.act_new_polygon.triggered.connect(self._cmd_start_polygon_jig)

        self.act_new_ellipse = QtGui.QAction("Ellipse Jig", self)
        self.act_new_ellipse.setToolTip("Create Ellipse interactively (AutoCAD ELLIPSE)")
        self.act_new_ellipse.triggered.connect(self._cmd_start_ellipse_jig)

        # APPLOAD / NETLOAD
        self.act_appload = QtGui.QAction("APPLOAD / NETLOAD...", self)
        self.act_appload.setToolTip("Load external Python plugins and scripts dynamically (AutoCAD APPLOAD)")
        self.act_appload.triggered.connect(self.show_appload_dialog)

        # Edit
        self.act_undo = QtGui.QAction("Undo", self)
        self.act_undo.setShortcut(QtGui.QKeySequence.StandardKey.Undo)
        self.act_undo.triggered.connect(self._cmd_undo)

        self.act_redo = QtGui.QAction("Redo", self)
        self.act_redo.setShortcut(QtGui.QKeySequence.StandardKey.Redo)
        self.act_redo.triggered.connect(self._cmd_redo)

        self.act_delete = QtGui.QAction("Delete", self)
        self.act_delete.setShortcut(QtGui.QKeySequence.StandardKey.Delete)
        self.act_delete.triggered.connect(self._cmd_delete)

        # Selection Actions (AutoCAD standard)
        self.act_select_all = QtGui.QAction("Select All", self)
        self.act_select_all.setShortcut(QtGui.QKeySequence("Ctrl+A"))
        self.act_select_all.triggered.connect(lambda: self.doc.select_all())

        self.act_deselect_all = QtGui.QAction("Deselect All", self)
        self.act_deselect_all.setShortcut(QtGui.QKeySequence("Esc"))
        self.act_deselect_all.triggered.connect(lambda: self.doc.deselect_all())

        self.act_select_prev = QtGui.QAction("Select Previous", self)
        self.act_select_prev.setShortcut(QtGui.QKeySequence("Alt+P"))
        self.act_select_prev.triggered.connect(lambda: self.doc.select_previous())

        self.act_pickadd = QtGui.QAction("Cumulative Selection (PICKADD)", self)
        self.act_pickadd.setCheckable(True)
        self.act_pickadd.setChecked(True)
        self.act_pickadd.triggered.connect(self._toggle_pickadd)

        # Camera Views
        self.act_view_top = QtGui.QAction("Top", self)
        self.act_view_top.triggered.connect(lambda: self.viewport.set_named_view("top"))

        self.act_view_front = QtGui.QAction("Front", self)
        self.act_view_front.triggered.connect(lambda: self.viewport.set_named_view("front"))

        self.act_view_right = QtGui.QAction("Right", self)
        self.act_view_right.triggered.connect(lambda: self.viewport.set_named_view("right"))

        self.act_view_iso = QtGui.QAction("Iso", self)
        self.act_view_iso.triggered.connect(lambda: self.viewport.set_named_view("isometric"))

        self.act_view_frame = QtGui.QAction("Zoom Extents (Fit All)", self)
        self.act_view_frame.setShortcut("Home")
        self.act_view_frame.triggered.connect(lambda: self.viewport_container.frame_all())

        self.act_zoom_in = QtGui.QAction("Zoom In (+)", self)
        self.act_zoom_in.setShortcut(QtGui.QKeySequence("Ctrl+="))
        self.act_zoom_in.triggered.connect(lambda: self.viewport.zoom_by_factor(0.75))

        self.act_zoom_out = QtGui.QAction("Zoom Out (-)", self)
        self.act_zoom_out.setShortcut(QtGui.QKeySequence("Ctrl+-"))
        self.act_zoom_out.triggered.connect(lambda: self.viewport.zoom_by_factor(1.33))

        self.act_zoom_prev = QtGui.QAction("Zoom Previous", self)
        self.act_zoom_prev.triggered.connect(lambda: self.viewport.zoom_previous())

        self.act_view_plan = QtGui.QAction("Plan View (WCS)", self)
        self.act_view_plan.triggered.connect(lambda: self.viewport.plan_view())

        # AutoCAD Object Isolation Actions
        self.act_isolate = QtGui.QAction("Isolate Objects (ISOLATEOBJECTS)", self)
        self.act_isolate.triggered.connect(lambda: self.console.execute_command("isolate"))

        self.act_hide = QtGui.QAction("Hide Objects (HIDEOBJECTS)", self)
        self.act_hide.triggered.connect(lambda: self.console.execute_command("hide"))

        self.act_unisolate = QtGui.QAction("Unisolate All (UNISOLATEOBJECTS)", self)
        self.act_unisolate.triggered.connect(lambda: self.console.execute_command("unisolate"))

        # AutoCAD VPORTS Tiling Actions
        self.act_vports_single = QtGui.QAction("Single Viewport", self)
        self.act_vports_single.triggered.connect(lambda: self.viewport_container.set_layout("single"))

        self.act_vports_2v = QtGui.QAction("Two: Vertical", self)
        self.act_vports_2v.triggered.connect(lambda: self.viewport_container.set_layout("two_vertical"))

        self.act_vports_2h = QtGui.QAction("Two: Horizontal", self)
        self.act_vports_2h.triggered.connect(lambda: self.viewport_container.set_layout("two_horizontal"))

        self.act_vports_4 = QtGui.QAction("Four: Equal", self)
        self.act_vports_4.triggered.connect(lambda: self.viewport_container.set_layout("four_equal"))

        # Properties Palette Toggle (Ctrl+1)
        self.act_props_palette = self.dock_prop.toggleViewAction()
        self.act_props_palette.setText("Properties Palette")
        self.act_props_palette.setShortcut(QtGui.QKeySequence("Ctrl+1"))

        # Level of Detail (LOD) Actions
        self.act_lod_toggle = QtGui.QAction("Enable Level of Detail (LOD)", self)
        self.act_lod_toggle.setCheckable(True)
        self.act_lod_toggle.setChecked(True)
        self.act_lod_toggle.triggered.connect(self._toggle_lod)

        self.act_lod_debug = QtGui.QAction("LOD Debug Colors (L0=Cyan, L1=Green, L2=Yellow, L3=Red)", self)
        self.act_lod_debug.setCheckable(True)
        self.act_lod_debug.setChecked(False)
        self.act_lod_debug.triggered.connect(self._toggle_lod_debug)

        # Ribbon Toggle Action (AutoCAD RIBBON / RIBBONCLOSE)
        self.act_ribbon_toggle = QtGui.QAction("Show Ribbon (RIBBON)", self)
        self.act_ribbon_toggle.setCheckable(True)
        self.act_ribbon_toggle.setChecked(True)
        self.act_ribbon_toggle.triggered.connect(self._toggle_ribbon)

    def _init_menus(self):
        menubar = self.menuBar()

        # File
        menu_file = menubar.addMenu("&File")
        menu_file.addAction(self.act_new_dwg)
        menu_file.addAction(self.act_open_dwg)
        menu_file.addAction(self.act_save_dwg)
        menu_file.addSeparator()
        menu_file.addAction("Clear Current Drawing", self.doc.clear)
        menu_file.addSeparator()
        menu_file.addAction(self.act_appload)
        menu_file.addSeparator()
        menu_file.addAction("Exit", self.close)

        # Edit
        menu_edit = menubar.addMenu("&Edit")
        menu_edit.addAction(self.act_undo)
        menu_edit.addAction(self.act_redo)
        menu_edit.addSeparator()
        menu_edit.addAction(self.act_select_all)
        menu_edit.addAction(self.act_deselect_all)
        menu_edit.addAction(self.act_select_prev)
        menu_edit.addAction(self.act_pickadd)
        menu_edit.addSeparator()
        menu_edit.addAction(self.act_jig_move)
        menu_edit.addAction(self.act_delete)

        # Draw & Jigs
        menu_model = menubar.addMenu("&Draw (Jigs)")
        menu_model.addAction(self.act_jig_box)
        menu_model.addAction(self.act_jig_cyl)
        menu_model.addAction(self.act_new_sphere)
        menu_model.addSeparator()
        menu_model.addAction(self.act_new_line)
        menu_model.addAction(self.act_new_circle)
        menu_model.addAction(self.act_new_arc)

        # View
        menu_view = menubar.addMenu("&View")
        menu_view.addAction(self.act_ribbon_toggle)
        menu_view.addSeparator()
        menu_view.addAction(self.act_view_iso)
        menu_view.addAction(self.act_view_top)
        menu_view.addAction(self.act_view_front)
        menu_view.addAction(self.act_view_right)
        menu_view.addAction(self.act_view_plan)
        menu_view.addSeparator()
        menu_view.addAction(self.act_zoom_in)
        menu_view.addAction(self.act_zoom_out)
        menu_view.addAction(self.act_zoom_prev)
        menu_view.addAction(self.act_view_frame)
        menu_view.addSeparator()

        # Visual Styles Submenu (AutoCAD VISUALSTYLES)
        menu_styles = menu_view.addMenu("Visual Styles (VSCURRENT)")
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
        for lbl, sid in styles:
            menu_styles.addAction(lbl, lambda s=sid: self.viewport.set_visual_style(s))

        # Object Visibility & Isolation Submenu
        menu_vis = menu_view.addMenu("Object Visibility (ISOLATE)")
        menu_vis.addAction(self.act_isolate)
        menu_vis.addAction(self.act_hide)
        menu_vis.addAction(self.act_unisolate)
        menu_view.addSeparator()

        # Viewports Submenu (AutoCAD VPORTS)
        menu_vports = menu_view.addMenu("Viewports (VPORTS)")
        menu_vports.addAction(self.act_vports_single)
        menu_vports.addAction(self.act_vports_2v)
        menu_vports.addAction(self.act_vports_2h)
        menu_vports.addAction(self.act_vports_4)

        # Level of Detail Submenu
        menu_lod = menu_view.addMenu("Level of Detail (LOD)")
        menu_lod.addAction(self.act_lod_toggle)
        menu_lod.addAction(self.act_lod_debug)

        # Tools & Palettes
        menu_tools = menubar.addMenu("&Tools")
        menu_tools.addAction(self.act_props_palette)
        menu_tools.addAction(self.act_appload)

    def _init_ribbon(self):
        """Initializes Autodesk AutoCAD Ribbon Bar."""
        self.ribbon = AutoCADRibbon(self)
        self.central_vbox.insertWidget(0, self.ribbon)
        self.cb_current_layer = self.ribbon.ribbon_cb_layer

    def _toggle_ribbon(self, checked: bool):
        """AutoCAD RIBBON / RIBBONCLOSE: Toggles ribbon visibility."""
        if hasattr(self, "ribbon"):
            self.ribbon.setVisible(checked)

    def _init_toolbars(self):
        # Modern AutoCAD: The Ribbon is the primary command center; classic toolbars are hidden by default
        self.tb_file = self.addToolBar("File")
        self.tb_file.addAction(self.act_new_dwg)
        self.tb_file.addAction(self.act_open_dwg)
        self.tb_file.addAction(self.act_save_dwg)
        self.tb_file.setVisible(False)

        self.tb_layers = self.addToolBar("Layers")
        lbl_lay = QtWidgets.QLabel(" Layer: ")
        lbl_lay.setStyleSheet("color: #94A3B8; font-weight: bold; font-size: 11px;")
        self.tb_layers.addWidget(lbl_lay)

        self.tb_cb_layer = QtWidgets.QComboBox()
        self.tb_cb_layer.setMinimumWidth(150)
        self.tb_cb_layer.currentTextChanged.connect(self._on_toolbar_layer_changed)
        self.tb_layers.addWidget(self.tb_cb_layer)
        self.tb_layers.setVisible(False)

        self.tb_geom = self.addToolBar("AutoCAD Draw")
        self.tb_geom.addAction(self.act_jig_box)
        self.tb_geom.addAction(self.act_jig_cyl)
        self.tb_geom.addAction(self.act_new_sphere)
        self.tb_geom.addSeparator()
        self.tb_geom.addAction(self.act_new_line)
        self.tb_geom.addAction(self.act_new_circle)
        self.tb_geom.addAction(self.act_new_arc)
        self.tb_geom.addSeparator()
        self.tb_geom.addAction(self.act_jig_move)
        self.tb_geom.setVisible(False)

        self.tb_plugins = self.addToolBar("Plugins (APPLOAD)")
        self.tb_plugins.addAction(self.act_appload)
        self.tb_plugins.setVisible(False)

        self.tb_edit = self.addToolBar("Edit")
        self.tb_edit.addAction(self.act_undo)
        self.tb_edit.addAction(self.act_redo)
        self.tb_edit.addAction(self.act_delete)
        self.tb_edit.setVisible(False)

        self.tb_view = self.addToolBar("ViewCube & Camera")
        self.tb_view.addAction(self.act_view_iso)
        self.tb_view.addAction(self.act_view_top)
        self.tb_view.addAction(self.act_view_front)
        self.tb_view.addAction(self.act_view_right)
        self.tb_view.addAction(self.act_zoom_in)
        self.tb_view.addAction(self.act_zoom_out)
        self.tb_view.addAction(self.act_view_frame)
        self.tb_view.setVisible(False)

        self.tb_vports = self.addToolBar("Viewports (VPORTS)")
        self.tb_vports.addAction(self.act_vports_single)
        self.tb_vports.addAction(self.act_vports_2v)
        self.tb_vports.addAction(self.act_vports_2h)
        self.tb_vports.addAction(self.act_vports_4)
        self.tb_vports.setVisible(False)

    def _refresh_layers_ui(self):
        """AutoCAD LAYER: Refreshes toolbar Layer ComboBox from active document's layer table."""
        if hasattr(self, "ribbon"):
            self.ribbon.refresh_layers()
        cur = getattr(self.doc, "current_layer", "0")
        for cb in [getattr(self, "cb_current_layer", None), getattr(self, "tb_cb_layer", None)]:
            if cb is not None:
                cb.blockSignals(True)
                cb.clear()
                for l_name in self.doc.layers.keys():
                    cb.addItem(l_name)
                if cur in self.doc.layers:
                    cb.setCurrentText(cur)
                cb.blockSignals(False)

    def _on_toolbar_layer_changed(self, new_layer: str):
        """AutoCAD CLAYER: Changes current active drafting layer."""
        if not new_layer or new_layer == getattr(self.doc, "current_layer", "0"):
            return
        if hasattr(self.doc, "set_current_layer"):
            self.doc.set_current_layer(new_layer)
        else:
            self.doc.current_layer = new_layer

        if hasattr(self, "console"):
            self.console.log(f"Current Layer (CLAYER) set to '{new_layer}'.")
        if hasattr(self, "prop_panel"):
            self.prop_panel.sync_from_selection()
        if hasattr(self, "ribbon"):
            self.ribbon.refresh_layers()

    # --- Interactive Jig Handlers ---

    def _cmd_start_box_jig(self):
        self.viewport.start_jig(BoxJig(self.doc, self.cmd_mgr))
        self.console.log("BOX Jig activated: Click corner point on grid (or press Esc to cancel).")

    def _cmd_start_cylinder_jig(self):
        self.viewport.start_jig(CylinderJig(self.doc, self.cmd_mgr))
        self.console.log("CYLINDER Jig activated: Click center point on grid.")

    def _cmd_start_move_jig(self):
        selected = self.doc.get_selected_objects()
        if not selected:
            self.console.execute_command("3dmove")
            return
        self.viewport.start_jig(MoveJig(self.doc, self.cmd_mgr, selected[0].obj_id))
        self.console.log(f"MOVE Jig activated for {selected[0].name}: Click base point.")

    def _cmd_start_sphere_jig(self):
        self.viewport.start_jig(SphereJig(self.doc, self.cmd_mgr))
        self.console.log("SPHERE Jig activated: Click center point on grid (or press Esc to cancel).")

    def _cmd_start_line_jig(self):
        self.viewport.start_jig(LineJig(self.doc, self.cmd_mgr))
        self.console.log("LINE Jig activated: Click start point on 3D grid or snap to geometry (Esc to cancel).")

    def _cmd_start_circle_jig(self):
        self.viewport.start_jig(CircleJig(self.doc, self.cmd_mgr))
        self.console.log("CIRCLE Jig activated: Click center point on 3D grid (Esc to cancel).")

    def _cmd_start_arc_jig(self):
        self.viewport.start_jig(ArcJig(self.doc, self.cmd_mgr))
        self.console.log("ARC Jig activated: Click start point of 3-point arc (Esc to cancel).")

    def _cmd_start_cone_jig(self):
        self.viewport.start_jig(ConeJig(self.doc, self.cmd_mgr))
        self.console.log("CONE Jig activated: Click center point of base on grid.")

    def _cmd_start_pyramid_jig(self):
        self.viewport.start_jig(PyramidJig(self.doc, self.cmd_mgr))
        self.console.log("PYRAMID Jig activated: Click center point of base on grid.")

    def _cmd_start_wedge_jig(self):
        self.viewport.start_jig(WedgeJig(self.doc, self.cmd_mgr))
        self.console.log("WEDGE Jig activated: Click first corner on grid.")

    def _cmd_start_torus_jig(self):
        self.viewport.start_jig(TorusJig(self.doc, self.cmd_mgr))
        self.console.log("TORUS Jig activated: Click center point on grid.")

    def _cmd_start_polyline_jig(self):
        self.viewport.start_jig(PolylineJig(self.doc, self.cmd_mgr))
        self.console.log("PLINE Jig activated: Click start point on grid (Enter to finish).")

    def _cmd_start_rect_jig(self):
        self.viewport.start_jig(RectangleJig(self.doc, self.cmd_mgr))
        self.console.log("RECTANG Jig activated: Click first corner on grid.")

    def _cmd_start_polygon_jig(self):
        self.viewport.start_jig(PolygonJig(self.doc, self.cmd_mgr))
        self.console.log("POLYGON Jig activated: Click center point on grid.")

    def _cmd_start_ellipse_jig(self):
        self.viewport.start_jig(EllipseJig(self.doc, self.cmd_mgr))
        self.console.log("ELLIPSE Jig activated: Click center point on grid.")

    def _cmd_undo(self):
        res = self.cmd_mgr.undo()
        self.console.log(f"Undone: {res}" if res else "Nothing to undo")

    def _cmd_redo(self):
        res = self.cmd_mgr.redo()
        self.console.log(f"Redone: {res}" if res else "Nothing to redo")

    def _cmd_delete(self):
        selected = self.doc.get_selected_objects()
        if selected:
            for obj in selected:
                self.cmd_mgr.execute(DeleteObjectCommand(self.doc, obj.obj_id))
            self.doc.deselect_all()
            if hasattr(self, "viewport"):
                self.viewport.active_ducs_face = None
                if hasattr(self.viewport, "selection_box"):
                    self.viewport.selection_box.cancel_selection()
                self.viewport.update()
            self.console.log(f"Deleted {len(selected)} object(s)")

    def show_appload_dialog(self):
        """Opens AutoCAD-like APPLOAD dialog."""
        dlg = ApploadDialog(self.plugin_mgr, self)
        dlg.exec()

    def register_custom_command(self, cmd_name: str, handler: Callable[..., None], tooltip: str = ""):
        """Called by PluginManager when a plugin adds a command."""
        self.console.register_command(cmd_name, handler)
        action = QtGui.QAction(cmd_name.capitalize(), self)
        action.setToolTip(tooltip or f"Plugin Command: {cmd_name}")
        action.triggered.connect(lambda: handler())
        self.tb_plugins.addAction(action)

    def _on_jig_prompt(self, prompt: str):
        self.status_bar.showMessage(f">>> {prompt} (Esc to cancel)")

    def _on_render_stats(self, rendered: int, culled: int, total: int):
        self._update_status(rendered=rendered, culled=culled)

    def _toggle_lod(self, checked: bool):
        for vp in self.viewport_container.viewports:
            vp.lod_enabled = checked
            vp.update()
        self._update_status()

    def _toggle_lod_debug(self, checked: bool):
        for vp in self.viewport_container.viewports:
            vp.lod_debug_colors = checked
            vp.update()

    def _toggle_pickadd(self, checked: bool):
        self.doc.pickadd = checked
        if hasattr(self, "console"):
            val = 2 if checked else 0
            self.console.log(f"PICKADD set to {val} ({'Cumulative selection' if checked else 'Single replacement'})")

    def _update_status(self, rendered: int | None = None, culled: int | None = None):
        count = len(self.doc.get_all_objects())
        sel_count = len(self.doc.get_selected_objects())
        r = rendered if rendered is not None else getattr(self.viewport, "rendered_objects_count", count)
        c = culled if culled is not None else getattr(self.viewport, "culled_objects_count", 0)
        cull_info = f" [GPU: {r}/{count} Rendered" + (f", {c} Culled]" if c > 0 else "]")
        
        lods = getattr(self.viewport, "lod_stats", {})
        red_pct = getattr(self.viewport, "lod_reduction_pct", 0.0)
        lod_str = f" [LODs: L0:{lods.get(0, 0)} L1:{lods.get(1, 0)} L2:{lods.get(2, 0)} L3:{lods.get(3, 0)} (-{red_pct:.0f}%)]"
        
        space_name = self.current_session.space_tabs.current_space.upper()
        vport_mode = self.viewport_container.current_layout.upper()
        self.status_bar.showMessage(
            f"[{self.current_session.name}] [{space_name}] [VPORTS: {vport_mode}] | Objects: {count}{cull_info}{lod_str} | Selected: {sel_count} | Ready"
        )
