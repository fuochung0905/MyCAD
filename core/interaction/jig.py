# -*- coding: utf-8 -*-
"""
MyCAD Interactive Jig System (EntityJig & DrawJig)
Provides real-time interactive geometric preview as the user moves the mouse in the 3D viewport,
faithfully mimicking Autodesk AutoCAD's EntityJig and DrawJig architecture.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional
import numpy as np
from core.geometry import (
    MeshData, create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
    create_line_mesh, create_circle_mesh, create_arc_mesh, create_3point_arc_mesh,
    create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
    create_polyline_mesh, create_rectangle_mesh, create_polygon_mesh, create_ellipse_mesh
)

if TYPE_CHECKING:
    from core.document import CADDocument
    from ..commands.command_manager import CommandManager


class CADJig(ABC):
    """Abstract base class for AutoCAD-style interactive Jigs."""

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        self.doc = doc
        self.cmd_mgr = cmd_mgr
        self.is_active = True
        self.prompt = "Jig active"
        self.viewport = None
        self.base_pt: Optional[np.ndarray] = None
        self.is_vertical_drag: bool = False

    @abstractmethod
    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        """Called whenever the cursor moves in the viewport."""
        pass

    @abstractmethod
    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        """Called when user clicks. Return True when Jig is finished and committed."""
        pass

    def get_preview_mesh(self) -> Optional[tuple[MeshData, np.ndarray, tuple[float, float, float, float]]]:
        """
        Returns (MeshData, world_position, color_rgba) for real-time translucent ghost preview.
        Defaults to None for non-mesh or selection-based interactive jigs.
        """
        return None

    def on_cancel(self):
        """Called if user presses Escape or right-clicks to cancel."""
        self.is_active = False

    def get_workplane_normal(self) -> tuple[float, float, float]:
        """Returns active workplane normal: custom UCS / DUCS face normal or AutoCAD WCS (0, 0, 1)."""
        if hasattr(self, "viewport") and self.viewport:
            ucs = getattr(self.viewport, "active_ucs", None) or getattr(self.viewport, "active_ducs_face", None)
            if ucs and hasattr(ucs, "normal") and getattr(ucs, "is_active", False):
                n = ucs.normal
                return (float(n[0]), float(n[1]), float(n[2]))
        return (0.0, 0.0, 1.0)

    def on_enter(self) -> bool:
        """Called if user presses Enter or Spacebar while Jig is active."""
        self.is_active = False
        return True


# ==============================================================================
# 2D DRAFTING JIGS (AutoCAD Ground Plane XZ, Normal +Y)
# ==============================================================================

class LineJig(CADJig):
    """
    AutoCAD LINE Interactive Jig:
    Stage 0: Pick start point (or snap to 3D vertex / OSNAP).
    Stage 1: Drag cursor -> real-time rubber-band line preview with length and angle readout.
    Click -> creates CADObject Line, sets start point = current point, and continues chain drawing!
    Right-click, Enter, or Escape finishes the command.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: start point, 1: next point
        self.start_pt: Optional[np.ndarray] = None
        self.current_pt: Optional[np.ndarray] = None
        self.chain_count = 0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "LINE: Specify first point (click on grid or 3D geometry):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"LINE: Specify first point [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            self.current_pt = world_pt.copy()
            p1 = self.start_pt
            p2 = world_pt
            dx = float(p2[0] - p1[0])
            dy = float(p2[1] - p1[1])
            dz = float(p2[2] - p1[2])
            length = float(np.linalg.norm([dx, dy, dz]))
            # Horizontal drafting angle in degrees (AutoCAD XY ground plane)
            ang = float(np.degrees(np.arctan2(dy, dx))) % 360.0

            # Rubber-band line segment
            seg = np.array([[[0.0, 0.0, 0.0], [dx, dy, dz]]], dtype=np.float32)
            verts = np.array([[0.0, 0.0, 0.0], [dx, dy, dz]], dtype=np.float32)
            self.preview_mesh = MeshData(
                vertices=verts,
                normals=np.zeros((2, 3), dtype=np.float32),
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=seg
            )
            self.preview_pos = self.start_pt.copy()
            self.prompt = f"LINE: Specify next point [Length: {length:.2f}, Angle: {ang:.1f}°] (Click to place, Enter or Right-click to finish):"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.start_pt = world_pt.copy()
            self.base_pt = self.start_pt.copy()
            self.stage = 1
            # Seed initial zero-length rubber-band segment at start_pt
            seg = np.array([[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]], dtype=np.float32)
            self.preview_mesh = MeshData(
                vertices=np.zeros((2, 3), dtype=np.float32),
                normals=np.zeros((2, 3), dtype=np.float32),
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=seg
            )
            self.preview_pos = self.start_pt.copy()
            self.prompt = "LINE: Specify next point (Click to place, Enter or Right-click to finish):"
            return False
        elif self.stage == 1:
            dist = float(np.linalg.norm(world_pt - self.start_pt))
            if dist > 1e-3:
                try:
                    from ..commands.primitive_commands import CreateLineCommand
                except (ImportError, ValueError):
                    from commands.primitive_commands import CreateLineCommand
                cmd = CreateLineCommand(
                    self.doc,
                    start=(float(self.start_pt[0]), float(self.start_pt[1]), float(self.start_pt[2])),
                    end=(float(world_pt[0]), float(world_pt[1]), float(world_pt[2]))
                )
                self.cmd_mgr.execute(cmd)
                self.chain_count += 1
                # Continuous chain drawing (AutoCAD standard)
                self.start_pt = world_pt.copy()
                self.base_pt = self.start_pt.copy()
                self.preview_pos = self.start_pt.copy()
                seg = np.array([[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]], dtype=np.float32)
                self.preview_mesh = MeshData(
                    vertices=np.zeros((2, 3), dtype=np.float32),
                    normals=np.zeros((2, 3), dtype=np.float32),
                    triangles=np.zeros((0, 3), dtype=np.int32),
                    edges=seg
                )
                self.prompt = f"LINE: Specify next point (Created {self.chain_count} line(s), Enter or Right-click to finish):"
                if self.viewport and hasattr(self.viewport, "window"):
                    console = getattr(self.viewport.window(), "console", None)
                    if console:
                        console.log(f"LINE: Created segment {self.chain_count} ({dist:.1f} mm). Pick next point or press Enter to finish.", success=True)
            return False

    def on_enter(self) -> bool:
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (1.0, 0.65, 0.15, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


class CircleJig(CADJig):
    """
    AutoCAD CIRCLE Interactive Jig:
    Stage 0: Pick center point.
    Stage 1: Drag radius -> dynamic circle wireframe preview + radial rubber-band line.
    Click -> commits CreateCircleCommand to document.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius
        self.center: Optional[np.ndarray] = None
        self.radius = 25.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "CIRCLE: Specify center point for circle:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"CIRCLE: Specify center point for circle [X: {world_pt[0]:.2f}, Z: {world_pt[2]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.1, r)
            normal = self.get_workplane_normal()
            circ_mesh = create_circle_mesh(self.radius, segments=48, normal=normal)
            # Add radial line from center (0,0,0) to current offset
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([circ_mesh.edges, rad_seg], axis=0) if len(circ_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=circ_mesh.vertices,
                normals=circ_mesh.normals,
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"CIRCLE: Specify radius [Radius: {self.radius:.2f}, Diameter: {self.radius*2:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "CIRCLE: Specify radius of circle:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            if r > 1e-3:
                self.radius = max(0.1, r)
            return self._commit()
        return False

    def on_enter(self) -> bool:
        if self.stage == 1:
            return self._commit()
        return False

    def _commit(self) -> bool:
        try:
            from ..commands.primitive_commands import CreateCircleCommand
        except (ImportError, ValueError):
            from commands.primitive_commands import CreateCircleCommand
        normal = self.get_workplane_normal()
        cmd = CreateCircleCommand(
            self.doc,
            radius=self.radius,
            center=(float(self.center[0]), float(self.center[1]), float(self.center[2])),
            normal=normal
        )
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.0, 0.85, 1.0, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


class ArcJig(CADJig):
    """
    AutoCAD ARC 3-Point Interactive Jig:
    Stage 0: Pick start point.
    Stage 1: Pick second point on arc (with rubber-band line preview).
    Stage 2: Drag 3rd point (end point) -> dynamic curved arc calculation passing through all 3 points in 3D!
    Click -> commits CreateArcCommand to document.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: start, 1: second point, 2: end point
        self.pt1: Optional[np.ndarray] = None
        self.pt2: Optional[np.ndarray] = None
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "ARC: Specify start point of arc:"
        self.calc_center = np.zeros(3, dtype=np.float32)
        self.calc_radius = 25.0
        self.calc_sa = 0.0
        self.calc_ea = 180.0
        self.calc_normal = np.array([0.0, 1.0, 0.0], dtype=np.float32)

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"ARC: Specify start point of arc [X: {world_pt[0]:.2f}, Z: {world_pt[2]:.2f}]:"
        elif self.stage == 1:
            dx = float(world_pt[0] - self.pt1[0])
            dy = float(world_pt[1] - self.pt1[1])
            dz = float(world_pt[2] - self.pt1[2])
            seg = np.array([[[0.0, 0.0, 0.0], [dx, dy, dz]]], dtype=np.float32)
            self.preview_mesh = MeshData(
                vertices=np.array([[0.0, 0.0, 0.0], [dx, dy, dz]], dtype=np.float32),
                normals=np.zeros((2, 3), dtype=np.float32),
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=seg
            )
            self.preview_pos = self.pt1.copy()
            chord_len = float(np.linalg.norm([dx, dy, dz]))
            self.prompt = f"ARC: Specify second point on arc [Distance: {chord_len:.2f}]:"
        elif self.stage == 2:
            p1 = self.pt1
            p2 = self.pt2
            p3 = world_pt

            mesh, center, radius, sa, ea, normal = create_3point_arc_mesh(p1, p2, p3)
            self.preview_mesh = mesh
            self.preview_pos = center.copy()
            self.calc_center = center
            self.calc_radius = radius
            self.calc_sa = sa
            self.calc_ea = ea
            self.calc_normal = normal

            arc_len = float(np.radians(abs(ea - sa)) * radius)
            self.prompt = f"ARC: Specify end point [Radius: {radius:.2f}, Length: {arc_len:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.base_pt = self.pt1.copy()
            self.stage = 1
            self.prompt = "ARC: Specify second point on arc:"
            return False
        elif self.stage == 1:
            self.pt2 = world_pt.copy()
            self.stage = 2
            self.prompt = "ARC: Specify end point of arc:"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateArcCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateArcCommand

            mesh, center, radius, sa, ea, normal = create_3point_arc_mesh(self.pt1, self.pt2, world_pt)
            cmd = CreateArcCommand(
                self.doc,
                radius=radius,
                start_angle=sa,
                end_angle=ea,
                center=tuple(float(x) for x in center),
                normal=tuple(float(x) for x in normal),
                mesh=mesh
            )
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (1.0, 0.45, 0.1, 1.0) if self.stage == 2 else (0.0, 0.85, 1.0, 0.8)
            return self.preview_mesh, self.preview_pos, color
        return None


class PolylineJig(CADJig):
    """
    AutoCAD PLINE Interactive Jig:
    Continuous multi-point polyline creation on the 3D ground construction plane.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: first point, 1+: next points
        self.pts: list[np.ndarray] = []
        self.current_cursor: Optional[np.ndarray] = None
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "PLINE: Specify start point:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        self.current_cursor = world_pt.copy()
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"PLINE: Specify start point [X: {world_pt[0]:.2f}, Z: {world_pt[2]:.2f}]:"
        else:
            all_pts = list(self.pts) + [world_pt]
            self.preview_mesh = create_polyline_mesh(all_pts, closed=False)
            self.preview_pos = np.zeros(3, dtype=np.float32)
            seg_len = float(np.linalg.norm(world_pt - self.pts[-1]))
            self.prompt = f"PLINE: Specify next point [Segment: {seg_len:.2f}, Vertices: {len(self.pts)}] (Enter or Right-click to finish):"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pts.append(world_pt.copy())
            self.base_pt = world_pt.copy()
            self.stage = 1
            self.prompt = "PLINE: Specify next point (Enter or Right-click to finish):"
            return False
        else:
            if len(self.pts) > 0 and np.linalg.norm(world_pt - self.pts[-1]) > 1e-3:
                self.pts.append(world_pt.copy())
                self.base_pt = world_pt.copy()
                self.prompt = f"PLINE: Specify next point [Vertices: {len(self.pts)}] (Enter or Right-click to finish):"
            return False

    def on_enter(self) -> bool:
        return self._finish()

    def on_cancel(self):
        if len(self.pts) >= 2:
            self._finish()
        else:
            self.is_active = False

    def _finish(self) -> bool:
        if len(self.pts) >= 2:
            try:
                from ..commands.primitive_commands import CreatePolylineCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreatePolylineCommand
            pts_tuples = [(float(p[0]), float(p[1]), float(p[2])) for p in self.pts]
            cmd = CreatePolylineCommand(self.doc, pts_tuples, closed=False)
            self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (1.0, 0.70, 0.15, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


class RectangleJig(CADJig):
    """
    AutoCAD RECTANG Interactive Jig:
    Corner 1 -> Corner 2 with dynamic rectangular wireframe and translucent ghost fill on the ground plane.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: corner 1, 1: corner 2
        self.pt1: Optional[np.ndarray] = None
        self.dx = 50.0
        self.dy = 30.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "RECTANG: Specify first corner point:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"RECTANG: Specify first corner point [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            p1 = self.pt1
            p2 = world_pt
            dx = float(p2[0] - p1[0])
            dy = float(p2[1] - p1[1])
            if shift_held:
                s = max(abs(dx), abs(dy))
                dx = math.copysign(s, dx if abs(dx) > 1e-4 else 1.0)
                dy = math.copysign(s, dy if abs(dy) > 1e-4 else 1.0)
            self.dx = dx
            self.dy = dy
            normal = self.get_workplane_normal()
            self.preview_mesh = create_rectangle_mesh(self.dx, self.dy, normal=normal)
            self.preview_pos = self.pt1.copy()
            self.prompt = f"RECTANG: Specify other corner point [Length (X): {abs(self.dx):.2f}, Width (Y): {abs(self.dy):.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.base_pt = self.pt1.copy()
            self.stage = 1
            self.prompt = "RECTANG: Specify other corner point:"
            return False
        elif self.stage == 1:
            p1 = self.pt1
            p2 = world_pt
            dx = float(p2[0] - p1[0])
            dy = float(p2[1] - p1[1])
            if abs(dx) > 1e-3:
                self.dx = dx
            if abs(dy) > 1e-3:
                self.dy = dy
            return self._commit()
        return False

    def on_enter(self) -> bool:
        if self.stage == 1:
            return self._commit()
        return False

    def _commit(self) -> bool:
        dx = self.dx if abs(self.dx) > 1e-3 else 10.0
        dy = self.dy if abs(self.dy) > 1e-3 else 10.0
        try:
            from ..commands.primitive_commands import CreateRectangleCommand
        except (ImportError, ValueError):
            from commands.primitive_commands import CreateRectangleCommand
        pos = (float(self.pt1[0]), float(self.pt1[1]), float(self.pt1[2]))
        normal = self.get_workplane_normal()
        cmd = CreateRectangleCommand(self.doc, dx=dx, dy=dy, position=pos, normal=normal)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.0, 0.85, 1.0, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


class PolygonJig(CADJig):
    """
    AutoCAD POLYGON Interactive Jig:
    Center -> Inscribed/Circumscribed Radius with dynamic N-gon wireframe and radial rubber-band line.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, sides: int = 6):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius
        self.sides = sides
        self.center: Optional[np.ndarray] = None
        self.radius = 25.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = f"POLYGON (Sides={self.sides}): Specify center of polygon:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"POLYGON (Sides={self.sides}): Specify center of polygon [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            normal = self.get_workplane_normal()
            poly_mesh = create_polygon_mesh(self.sides, self.radius, normal=normal)
            # Add radial line from center to cursor
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([poly_mesh.edges, rad_seg], axis=0) if len(poly_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=poly_mesh.vertices,
                normals=poly_mesh.normals,
                triangles=poly_mesh.triangles,
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"POLYGON: Specify radius of polygon [Radius: {self.radius:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = f"POLYGON: Specify radius of circle (Sides={self.sides}):"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            if r > 1e-3:
                self.radius = max(0.2, r)
            return self._commit()
        return False

    def on_enter(self) -> bool:
        if self.stage == 1:
            return self._commit()
        return False

    def _commit(self) -> bool:
        try:
            from ..commands.primitive_commands import CreatePolygonCommand
        except (ImportError, ValueError):
            from commands.primitive_commands import CreatePolygonCommand
        pos = (float(self.center[0]), float(self.center[1]), float(self.center[2]))
        normal = self.get_workplane_normal()
        cmd = CreatePolygonCommand(self.doc, sides=self.sides, radius=self.radius, position=pos, normal=normal)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.2, 0.9, 0.6, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


class EllipseJig(CADJig):
    """
    AutoCAD ELLIPSE Interactive Jig:
    Center -> Major Axis Endpoint -> Minor Axis Radius with dynamic ellipse outline and guide lines.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: major, 2: minor
        self.center: Optional[np.ndarray] = None
        self.pt_major: Optional[np.ndarray] = None
        self.radius_major = 30.0
        self.radius_minor = 15.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "ELLIPSE: Specify center of ellipse:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"ELLIPSE: Specify center of ellipse [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius_major = max(0.2, r)
            self.radius_minor = max(0.1, self.radius_major * 0.5)
            normal = self.get_workplane_normal()
            ell_mesh = create_ellipse_mesh(self.radius_major, self.radius_minor, normal=normal)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([ell_mesh.edges, rad_seg], axis=0) if len(ell_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=ell_mesh.vertices,
                normals=ell_mesh.normals,
                triangles=ell_mesh.triangles,
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"ELLIPSE: Specify endpoint of axis 1 [Major R: {self.radius_major:.2f}]:"
        elif self.stage == 2:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius_minor = max(0.1, min(self.radius_major, r))
            normal = self.get_workplane_normal()
            ell_mesh = create_ellipse_mesh(self.radius_major, self.radius_minor, normal=normal)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([ell_mesh.edges, rad_seg], axis=0) if len(ell_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=ell_mesh.vertices,
                normals=ell_mesh.normals,
                triangles=ell_mesh.triangles,
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"ELLIPSE: Specify distance to other axis [Minor R: {self.radius_minor:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "ELLIPSE: Specify endpoint of axis 1:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius_major = max(0.2, r)
            self.pt_major = world_pt.copy()
            self.stage = 2
            self.prompt = "ELLIPSE: Specify distance to other axis:"
            return False
        elif self.stage == 2:
            r = float(np.linalg.norm(world_pt - self.center))
            if r > 1e-3:
                self.radius_minor = max(0.1, min(self.radius_major, r))
            return self._commit()
        return False

    def on_enter(self) -> bool:
        if self.stage in (1, 2):
            return self._commit()
        return False

    def _commit(self) -> bool:
        try:
            from ..commands.primitive_commands import CreateEllipseCommand
        except (ImportError, ValueError):
            from commands.primitive_commands import CreateEllipseCommand
        pos = (float(self.center[0]), float(self.center[1]), float(self.center[2]))
        normal = self.get_workplane_normal()
        cmd = CreateEllipseCommand(self.doc, radius_major=self.radius_major, radius_minor=self.radius_minor, position=pos, normal=normal)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.9, 0.4, 0.8, 1.0)
            return self.preview_mesh, self.preview_pos, color
        return None


# ==============================================================================
# 3D SOLID PRIMITIVE JIGS (AutoCAD 3D Solids)
# ==============================================================================

class BoxJig(CADJig):
    """
    AutoCAD BOX Interactive Jig:
    Stage 0: Pick first corner on ground plane.
    Stage 1: Drag opposite corner (Length X & Width Y on XY plane).
    Stage 2: Drag height vertically along +Z.
    Click -> commits CreateBoxCommand.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: pick pt1, 1: drag corner 2, 2: drag height
        self.pt1: Optional[np.ndarray] = None
        self.pt2: Optional[np.ndarray] = None
        self.height: Optional[float] = None
        self.dim_x = 10.0
        self.dim_y = 10.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "BOX: Specify first corner point (click on model or grid):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"BOX: Specify first corner point [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            p1 = self.pt1
            p2 = world_pt
            dx = abs(float(p2[0] - p1[0]))
            dy = abs(float(p2[1] - p1[1]))
            if shift_held:
                s = max(dx, dy)
                dx, dy = s, s
            self.dim_x = max(0.2, dx)
            self.dim_y = max(0.2, dy)
            temp_h = max(0.5, float(self.height if self.height is not None else 1.0))
            if shift_held:
                min_x = p1[0] if p2[0] >= p1[0] else p1[0] - self.dim_x
                min_y = p1[1] if p2[1] >= p1[1] else p1[1] - self.dim_y
            else:
                min_x = min(p1[0], p2[0])
                min_y = min(p1[1], p2[1])
            min_z = p1[2]
            self.preview_mesh = create_box_mesh(self.dim_x, self.dim_y, temp_h, center=False)
            self.preview_pos = np.array([min_x, min_y, min_z], dtype=np.float32)
            self.prompt = f"BOX: Specify opposite corner [Length (X): {self.dim_x:.1f}, Width (Y): {self.dim_y:.1f}]:"
        elif self.stage == 2:
            p1 = self.pt1
            p2 = self.pt2
            vert_h = float(world_pt[2] - p1[2])
            abs_h = abs(vert_h)
            if abs_h < 0.2:
                abs_h = 0.2
            self.height = abs_h
            min_x = min(p1[0], p2[0])
            min_y = min(p1[1], p2[1])
            min_z = p1[2] if vert_h >= 0 else p1[2] - self.height
            self.preview_mesh = create_box_mesh(self.dim_x, self.dim_y, self.height, center=False)
            self.preview_pos = np.array([min_x, min_y, min_z], dtype=np.float32)
            self.prompt = f"BOX: Specify height [Height (Z): {self.height:.1f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.base_pt = self.pt1.copy()
            self.stage = 1
            self.prompt = "BOX: Specify opposite corner:"
            return False
        elif self.stage == 1:
            self.pt2 = world_pt.copy()
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.pt2.copy()
            self.prompt = "BOX: Specify height (move cursor vertically and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateBoxCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateBoxCommand
            p1 = self.pt1
            p2 = self.pt2
            dim_x = max(0.2, self.dim_x)
            dim_y = max(0.2, self.dim_y)
            dim_z = max(0.2, float(self.height if self.height is not None else 10.0))
            min_x = float(min(p1[0], p2[0]))
            min_y = float(min(p1[1], p2[1]))
            min_z = float(self.preview_pos[2])

            cmd = CreateBoxCommand(self.doc, dim_x, dim_y, dim_z, position=(min_x, min_y, min_z))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.0, 0.85, 1.0, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class CylinderJig(CADJig):
    """
    AutoCAD CYLINDER Interactive Jig:
    Stage 0: Pick center point of base.
    Stage 1: Drag radius on XY ground plane.
    Stage 2: Drag height vertically along +Z.
    Click -> commits CreateCylinderCommand.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius, 2: height
        self.center: Optional[np.ndarray] = None
        self.radius = 10.0
        self.height = 20.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "CYLINDER: Specify center point of base:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"CYLINDER: Specify center point of base [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            circ_mesh = create_circle_mesh(self.radius, segments=36)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([circ_mesh.edges, rad_seg], axis=0) if len(circ_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=circ_mesh.vertices,
                normals=circ_mesh.normals,
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"CYLINDER: Specify base radius [Radius: {self.radius:.2f}]:"
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.center[2])
            abs_h = abs(vert_h)
            if abs_h < 0.2:
                abs_h = 0.2
            self.height = abs_h
            base_z = self.center[2] if vert_h >= 0 else self.center[2] - self.height
            self.preview_mesh = create_cylinder_mesh(self.radius, self.height, segments=36, center=False)
            self.preview_pos = np.array([self.center[0], self.center[1], base_z], dtype=np.float32)
            self.prompt = f"CYLINDER: Specify height [Height: {self.height:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "CYLINDER: Specify radius:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.center.copy()
            self.prompt = "CYLINDER: Specify height (move cursor vertically and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateCylinderCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateCylinderCommand
            base_z = float(self.preview_pos[2])
            pos = (float(self.center[0]), float(self.center[1]), base_z)
            cmd = CreateCylinderCommand(self.doc, self.radius, self.height, position=pos)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.2, 1.0, 0.4, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class ConeJig(CADJig):
    """
    AutoCAD CONE Interactive Jig: Center -> Base Radius -> Vertical Height.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius, 2: height
        self.center: Optional[np.ndarray] = None
        self.radius = 10.0
        self.height = 20.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "CONE: Specify center point for base of cone:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"CONE: Specify center point for base [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            circ_mesh = create_circle_mesh(self.radius, segments=36)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([circ_mesh.edges, rad_seg], axis=0) if len(circ_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=circ_mesh.vertices,
                normals=circ_mesh.normals,
                triangles=np.zeros((0, 3), dtype=np.int32),
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"CONE: Specify base radius [Radius: {self.radius:.2f}]:"
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.center[2])
            abs_h = abs(vert_h)
            if abs_h < 0.2:
                abs_h = 0.2
            self.height = abs_h
            base_z = self.center[2] if vert_h >= 0 else self.center[2] - self.height
            self.preview_mesh = create_cone_mesh(self.radius, 0.0, self.height)
            self.preview_pos = np.array([self.center[0], self.center[1], base_z], dtype=np.float32)
            self.prompt = f"CONE: Specify height [Height: {self.height:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "CONE: Specify base radius:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.center.copy()
            self.prompt = "CONE: Specify height (move cursor vertically and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateConeCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateConeCommand
            base_z = float(self.preview_pos[2])
            pos = (float(self.center[0]), float(self.center[1]), base_z)
            cmd = CreateConeCommand(self.doc, radius_base=self.radius, radius_top=0.0, height=self.height, position=pos)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.0, 0.85, 1.0, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class SphereJig(CADJig):
    """
    AutoCAD SPHERE Interactive Jig:
    Stage 0: Specify center point.
    Stage 1: Drag radius -> dynamic 3D translucent sphere preview + radial rubber band line.
    Click -> commits CreateSphereCommand.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius
        self.center: Optional[np.ndarray] = None
        self.radius = 10.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "SPHERE: Specify center point of sphere:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"SPHERE: Specify center point of sphere [X: {world_pt[0]:.2f}, Z: {world_pt[2]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            sph = create_sphere_mesh(self.radius, 16, 32)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([sph.edges, rad_seg], axis=0) if len(sph.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=sph.vertices,
                normals=sph.normals,
                triangles=sph.triangles,
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"SPHERE: Specify radius [Radius: {self.radius:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "SPHERE: Specify radius of sphere:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            try:
                from ..commands.primitive_commands import CreateSphereCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateSphereCommand
            cmd = CreateSphereCommand(
                self.doc,
                radius=self.radius,
                position=(float(self.center[0]), float(self.center[1]), float(self.center[2]))
            )
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (1.0, 0.55, 0.20, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class PyramidJig(CADJig):
    """
    AutoCAD PYRAMID Interactive Jig: Center -> Base Radius -> Vertical Height.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, sides: int = 4):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: radius, 2: height
        self.sides = sides
        self.center: Optional[np.ndarray] = None
        self.radius = 15.0
        self.height = 25.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = f"PYRAMID (Sides={self.sides}): Specify center point of base:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"PYRAMID (Sides={self.sides}): Specify center point [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            poly_mesh = create_polygon_mesh(self.sides, self.radius)
            rel_pt = world_pt - self.center
            rad_seg = np.array([[[0.0, 0.0, 0.0], rel_pt]], dtype=np.float32)
            combined_edges = np.concatenate([poly_mesh.edges, rad_seg], axis=0) if len(poly_mesh.edges) > 0 else rad_seg
            self.preview_mesh = MeshData(
                vertices=poly_mesh.vertices,
                normals=poly_mesh.normals,
                triangles=poly_mesh.triangles,
                edges=combined_edges
            )
            self.preview_pos = self.center.copy()
            self.prompt = f"PYRAMID: Specify base radius [Radius: {self.radius:.2f}]:"
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.center[2])
            abs_h = abs(vert_h)
            if abs_h < 0.2:
                abs_h = 0.2
            self.height = abs_h
            base_z = self.center[2] if vert_h >= 0 else self.center[2] - self.height
            self.preview_mesh = create_pyramid_mesh(self.sides, self.radius, self.height)
            self.preview_pos = np.array([self.center[0], self.center[1], base_z], dtype=np.float32)
            self.prompt = f"PYRAMID: Specify height [Height: {self.height:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "PYRAMID: Specify base radius:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius = max(0.2, r)
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.center.copy()
            self.prompt = "PYRAMID: Specify height (move cursor vertically and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreatePyramidCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreatePyramidCommand
            base_z = float(self.preview_pos[2])
            pos = (float(self.center[0]), float(self.center[1]), base_z)
            cmd = CreatePyramidCommand(self.doc, sides=self.sides, radius=self.radius, height=self.height, position=pos)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.2, 0.9, 0.5, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class WedgeJig(CADJig):
    """
    AutoCAD WEDGE Interactive Jig: Corner 1 -> Corner 2 -> Vertical Height.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: corner 1, 1: corner 2, 2: height
        self.pt1: Optional[np.ndarray] = None
        self.pt2: Optional[np.ndarray] = None
        self.dx = 20.0
        self.dy = 15.0
        self.height = 10.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "WEDGE: Specify first corner point:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"WEDGE: Specify first corner point [X: {world_pt[0]:.2f}, Y: {world_pt[1]:.2f}]:"
        elif self.stage == 1:
            p1 = self.pt1
            p2 = world_pt
            self.dx = max(0.5, float(abs(p2[0] - p1[0])))
            self.dy = max(0.5, float(abs(p2[1] - p1[1])))
            min_x = min(p1[0], p2[0])
            min_y = min(p1[1], p2[1])
            min_z = p1[2]
            self.preview_mesh = create_wedge_mesh(self.dx, self.dy, self.height)
            self.preview_pos = np.array([min_x, min_y, min_z], dtype=np.float32)
            self.prompt = f"WEDGE: Specify opposite corner [Length (X): {self.dx:.1f}, Width (Y): {self.dy:.1f}]:"
        elif self.stage == 2:
            vert_h = abs(float(world_pt[2] - self.pt1[2]))
            self.height = max(0.5, vert_h)
            min_x = min(self.pt1[0], self.pt2[0])
            min_y = min(self.pt1[1], self.pt2[1])
            min_z = self.pt1[2]
            self.preview_mesh = create_wedge_mesh(self.dx, self.dy, self.height)
            self.preview_pos = np.array([min_x, min_y, min_z], dtype=np.float32)
            self.prompt = f"WEDGE: Specify height [Height (Z): {self.height:.1f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.base_pt = self.pt1.copy()
            self.stage = 1
            self.prompt = "WEDGE: Specify opposite corner:"
            return False
        elif self.stage == 1:
            self.pt2 = world_pt.copy()
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.pt2.copy()
            self.prompt = "WEDGE: Specify height (move cursor vertically and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateWedgeCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateWedgeCommand
            min_x = float(min(self.pt1[0], self.pt2[0]))
            min_y = float(min(self.pt1[1], self.pt2[1]))
            min_z = float(self.pt1[2])
            pos = (min_x, min_y, min_z)
            cmd = CreateWedgeCommand(self.doc, dx=self.dx, dy=self.dy, dz=self.height, position=pos)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.9, 0.5, 0.2, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class TorusJig(CADJig):
    """
    AutoCAD TORUS Interactive Jig: Center -> Major Radius -> Tube Minor Radius.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: center, 1: major radius, 2: minor radius
        self.center: Optional[np.ndarray] = None
        self.pt_maj: Optional[np.ndarray] = None
        self.radius_major = 25.0
        self.radius_minor = 6.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "TORUS: Specify center point of torus:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"TORUS: Specify center point of torus [X: {world_pt[0]:.2f}, Z: {world_pt[2]:.2f}]:"
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius_major = max(1.0, r)
            self.radius_minor = max(0.3, self.radius_major * 0.2)
            self.preview_mesh = create_torus_mesh(self.radius_major, self.radius_minor)
            self.preview_pos = self.center.copy()
            self.prompt = f"TORUS: Specify major radius [Major R: {self.radius_major:.2f}]:"
        elif self.stage == 2:
            r_tube = float(np.linalg.norm(world_pt - self.pt_maj))
            self.radius_minor = max(0.2, min(self.radius_major * 0.9, r_tube))
            self.preview_mesh = create_torus_mesh(self.radius_major, self.radius_minor)
            self.preview_pos = self.center.copy()
            self.prompt = f"TORUS: Specify tube radius [Tube R: {self.radius_minor:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.base_pt = self.center.copy()
            self.stage = 1
            self.prompt = "TORUS: Specify major radius:"
            return False
        elif self.stage == 1:
            r = float(np.linalg.norm(world_pt - self.center))
            self.radius_major = max(1.0, r)
            self.pt_maj = world_pt.copy()
            self.base_pt = world_pt.copy()
            self.stage = 2
            self.prompt = "TORUS: Specify tube radius (move cursor and click to finish):"
            return False
        elif self.stage == 2:
            try:
                from ..commands.primitive_commands import CreateTorusCommand
            except (ImportError, ValueError):
                from commands.primitive_commands import CreateTorusCommand
            pos = (float(self.center[0]), float(self.center[1]), float(self.center[2]))
            cmd = CreateTorusCommand(self.doc, radius_major=self.radius_major, radius_minor=self.radius_minor, position=pos)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh:
            color = (0.7, 0.4, 1.0, 0.45)
            return self.preview_mesh, self.preview_pos, color
        return None


class MoveJig(CADJig):
    """
    AutoCAD MOVE Interactive Jig: Base Point -> Second Point with dynamic ghost entity.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 0
        self.base_pt: Optional[np.ndarray] = None
        self.obj = doc.get_object(obj_id)
        self.original_pos = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.current_pos = self.original_pos.copy()
        self.prompt = f"MOVE ({self.obj.name if self.obj else ''}): Specify base point:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 1 and self.base_pt is not None:
            delta = world_pt - self.base_pt
            if shift_held:
                # Constrain to dominant axis (X, Y, or Z in Z-up system)
                abs_d = np.abs(delta)
                max_axis = np.argmax(abs_d)
                constrained = np.zeros(3, dtype=np.float32)
                constrained[max_axis] = delta[max_axis]
                delta = constrained
            self.current_pos = self.original_pos + delta
            dist = float(np.linalg.norm(delta))
            self.prompt = f"MOVE: Specify second point [Offset: ({delta[0]:.2f}, {delta[1]:.2f}, {delta[2]:.2f}), Distance: {dist:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.base_pt = world_pt.copy()
            self.stage = 1
            self.prompt = "MOVE: Specify second point of displacement:"
            return False
        elif self.stage == 1:
            try:
                from ..commands.modify_commands import TranslateCommand
            except (ImportError, ValueError):
                from commands.modify_commands import TranslateCommand
            delta = world_pt - self.base_pt
            cmd = TranslateCommand(self.doc, self.obj_id, float(delta[0]), float(delta[1]), float(delta[2]))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.obj:
            color = (1.0, 0.8, 0.1, 0.45)
            return self.obj.mesh, self.current_pos, color
        return None


class Rotate3DJig(CADJig):
    """
    AutoCAD 3DROTATE / ROTATE3D Jig:
    Interactively rotates an object around a specified axis (Z, X, or Y) passing through base point.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int, axis_name: str = "Z"):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 0
        self.axis_name = axis_name.upper()
        self.axis_vec = {
            "X": np.array([1, 0, 0], dtype=np.float32),
            "Y": np.array([0, 1, 0], dtype=np.float32),
            "Z": np.array([0, 0, 1], dtype=np.float32),
        }.get(self.axis_name, np.array([0, 0, 1], dtype=np.float32))

        self.obj = doc.get_object(obj_id)
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.start_angle = 0.0
        self.current_angle = 0.0
        self.preview_mesh = None
        self.prompt = f"3DROTATE ({self.obj.name if self.obj else ''}): Specify base point <{self.base_pt[0]:.1f}, {self.base_pt[1]:.1f}, {self.base_pt[2]:.1f}>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 1:
            diff = world_pt - self.base_pt
            # Angle around rotation axis
            if self.axis_name == "Z":
                ang = math.atan2(float(diff[1]), float(diff[0]))
            elif self.axis_name == "Y":
                ang = math.atan2(float(diff[0]), float(diff[2]))
            else: # X
                ang = math.atan2(float(diff[2]), float(diff[1]))

            angle_delta = ang - self.start_angle
            if shift_held:
                # Snap to 15-degree increments
                deg = math.degrees(angle_delta)
                deg = round(deg / 15.0) * 15.0
                angle_delta = math.radians(deg)

            self.current_angle = angle_delta
            deg_display = math.degrees(self.current_angle) % 360.0

            # Generate real-time preview mesh
            if self.obj:
                clone = self.obj.mesh.clone()
                from core.computation_engine import ComputationEngine
                ComputationEngine.batch_rotate(clone.vertices, np.zeros(3, dtype=np.float32), self.axis_vec, self.current_angle)
                if len(clone.edges) > 0:
                    edges_flat = clone.edges.reshape(-1, 3)
                    ComputationEngine.batch_rotate(edges_flat, np.zeros(3, dtype=np.float32), self.axis_vec, self.current_angle)
                clone._cached_bb = None
                self.preview_mesh = clone

            self.prompt = f"3DROTATE [{self.axis_name}-Axis]: Specify rotation angle [Angle: {deg_display:.1f}°]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.base_pt = world_pt.copy()
            self.stage = 1
            diff = world_pt - self.base_pt
            self.start_angle = 0.0
            self.prompt = f"3DROTATE: Specify start point or rotation angle around {self.axis_name}-axis:"
            return False
        elif self.stage == 1:
            try:
                from ..commands.modify_commands import Rotate3DCommand
            except (ImportError, ValueError):
                from commands.modify_commands import Rotate3DCommand
            deg = math.degrees(self.current_angle)
            cmd = Rotate3DCommand(self.doc, self.obj_id, np.zeros(3, dtype=np.float32), self.axis_vec, deg)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh and self.obj:
            color = (0.2, 0.8, 1.0, 0.5)
            return self.preview_mesh, self.obj.position, color
        elif self.obj:
            return self.obj.mesh, self.obj.position, (0.2, 0.8, 1.0, 0.3)
        return None


class Scale3DJig(CADJig):
    """
    AutoCAD 3DSCALE Jig:
    Interactively scales an object in 3D about a base point.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 0
        self.obj = doc.get_object(obj_id)
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.init_dist = 1.0
        self.scale_factor = 1.0
        self.preview_mesh = None
        self.prompt = f"3DSCALE ({self.obj.name if self.obj else ''}): Specify base point <{self.base_pt[0]:.1f}, {self.base_pt[1]:.1f}, {self.base_pt[2]:.1f}>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 1:
            dist = float(np.linalg.norm(world_pt - self.base_pt))
            if self.init_dist > 1e-3:
                factor = max(0.01, dist / self.init_dist)
            else:
                factor = max(0.01, dist)

            if shift_held:
                factor = round(factor * 4.0) / 4.0  # 0.25 steps

            self.scale_factor = factor

            if self.obj:
                clone = self.obj.mesh.clone()
                from core.computation_engine import ComputationEngine
                ComputationEngine.batch_scale(clone.vertices, np.zeros(3, dtype=np.float32), factor, factor, factor)
                if len(clone.edges) > 0:
                    edges_flat = clone.edges.reshape(-1, 3)
                    ComputationEngine.batch_scale(edges_flat, np.zeros(3, dtype=np.float32), factor, factor, factor)
                clone._cached_bb = None
                self.preview_mesh = clone

            self.prompt = f"3DSCALE: Specify scale factor or reference point [Scale: {self.scale_factor:.2f}x]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.base_pt = world_pt.copy()
            self.stage = 1
            self.init_dist = max(1.0, float(np.linalg.norm(world_pt - self.base_pt)))
            self.prompt = "3DSCALE: Specify second point for scale factor:"
            return False
        elif self.stage == 1:
            try:
                from ..commands.modify_commands import Scale3DCommand
            except (ImportError, ValueError):
                from commands.modify_commands import Scale3DCommand
            cmd = Scale3DCommand(self.doc, self.obj_id, np.zeros(3, dtype=np.float32), self.scale_factor)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh and self.obj:
            color = (1.0, 0.6, 0.1, 0.5)
            return self.preview_mesh, self.obj.position, color
        elif self.obj:
            return self.obj.mesh, self.obj.position, (1.0, 0.6, 0.1, 0.3)
        return None


class Mirror3DJig(CADJig):
    """
    AutoCAD MIRROR3D Jig:
    Interactively mirrors an object across a vertical plane defined by 2 points.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 0
        self.obj = doc.get_object(obj_id)
        self.pt1: Optional[np.ndarray] = None
        self.plane_normal = np.array([1, 0, 0], dtype=np.float32)
        self.preview_mesh = None
        self.prompt = f"MIRROR3D ({self.obj.name if self.obj else ''}): Specify first point on mirror plane:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 1 and self.pt1 is not None:
            delta = world_pt - self.pt1
            if shift_held:
                if abs(delta[0]) > abs(delta[1]):
                    delta[1] = 0.0
                else:
                    delta[0] = 0.0

            # Normal to vertical mirror plane (cross with Z axis)
            line_dir = np.array([delta[0], delta[1], 0.0], dtype=np.float32)
            line_len = np.linalg.norm(line_dir)
            if line_len > 1e-3:
                line_dir /= line_len
                normal = np.cross(line_dir, np.array([0, 0, 1], dtype=np.float32))
                norm_len = np.linalg.norm(normal)
                if norm_len > 1e-3:
                    self.plane_normal = normal / norm_len

            if self.obj:
                clone = self.obj.mesh.clone()
                from core.computation_engine import ComputationEngine
                world_verts = clone.vertices + self.obj.position
                ComputationEngine.batch_mirror(world_verts, self.pt1, self.plane_normal)
                clone.vertices = world_verts - self.obj.position
                if len(clone.edges) > 0:
                    edges_flat = clone.edges.reshape(-1, 3) + self.obj.position
                    ComputationEngine.batch_mirror(edges_flat, self.pt1, self.plane_normal)
                    clone.edges = (edges_flat - self.obj.position).reshape(-1, 2, 3)
                clone._cached_bb = None
                self.preview_mesh = clone

            self.prompt = f"MIRROR3D: Specify second point on mirror plane [Plane Vector: ({self.plane_normal[0]:.2f}, {self.plane_normal[1]:.2f})]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.stage = 1
            self.prompt = "MIRROR3D: Specify second point on mirror plane:"
            return False
        elif self.stage == 1 and self.pt1 is not None:
            try:
                from ..commands.modify_commands import Mirror3DCommand
            except (ImportError, ValueError):
                from commands.modify_commands import Mirror3DCommand
            cmd = Mirror3DCommand(self.doc, self.obj_id, self.pt1, self.plane_normal, delete_source=False)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh and self.obj:
            color = (0.2, 1.0, 0.4, 0.5)
            return self.preview_mesh, self.obj.position, color
        return None


class UCSFaceJig(CADJig):
    """
    AutoCAD UCS Face Command:
    Allows user to hover over any 3D solid face to highlight it, and click to lock the UCS
    working construction plane directly to that face.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, viewport: Any = None):
        super().__init__(doc, cmd_mgr)
        self.viewport = viewport
        self.prompt = "UCS: Select face of 3D solid to align UCS workplane (or Esc to cancel):"
        self.hovered_plane: Optional[Any] = None

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.viewport and hasattr(self.viewport, "_raycast_face"):
            mouse_pos = getattr(self.viewport, "mouse_screen_pos", None)
            if mouse_pos:
                self.hovered_plane = self.viewport._raycast_face(mouse_pos.x(), mouse_pos.y())
                self.viewport.active_ducs_face = self.hovered_plane
                if self.hovered_plane:
                    n = self.hovered_plane.normal
                    self.prompt = f"UCS: Face highlighted [Normal: ({n[0]:.2f}, {n[1]:.2f}, {n[2]:.2f})] - Click to align workplane:"
                else:
                    self.prompt = "UCS: Select face of 3D solid to align UCS workplane (or Esc to cancel):"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.hovered_plane and self.viewport:
            self.viewport.set_active_ucs(self.hovered_plane)
            self.is_active = False
            return True
        return False

    def on_escape(self):
        if self.viewport:
            self.viewport.active_ducs_face = None
        self.is_active = False




class ExtrudeJig(CADJig):
    """
    AutoCAD EXTRUDE Interactive Jig:
    Takes source 2D profile / curve and dynamically drags extrusion height along Z / normal.
    Click or Enter commits ExtrudeCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, source_id: int):
        super().__init__(doc, cmd_mgr)
        self.source_id = source_id
        self.src_obj = doc.get_object(source_id)
        self.height = 20.0
        self.is_vertical_drag = True
        self.base_pt = self.src_obj.position.copy() if self.src_obj else np.zeros(3, dtype=np.float32)
        self.preview_mesh = None
        self.preview_pos = self.base_pt.copy()
        self.prompt = f"EXTRUDE ({self.src_obj.name if self.src_obj else ''}): Specify height of extrusion:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        vert_h = float(world_pt[2] - self.base_pt[2])
        if abs(vert_h) < 0.2:
            vert_h = 0.2 if vert_h >= 0 else -0.2
        self.height = vert_h

        k_lower = self.src_obj.kind.lower() if self.src_obj else "box"
        try:
            from ..core.geometry import create_box_mesh, create_cylinder_mesh
        except (ImportError, ValueError):
            from core.geometry import create_box_mesh, create_cylinder_mesh

        if k_lower == "circle":
            r = float(self.src_obj.parameters.get("radius", 10.0))
            self.preview_mesh = create_cylinder_mesh(r, abs(self.height), center=False)
        elif k_lower in ("rectangle", "box"):
            dx = float(self.src_obj.parameters.get("dx", 20.0))
            dy = float(self.src_obj.parameters.get("dy", 20.0))
            self.preview_mesh = create_box_mesh(dx, dy, abs(self.height), center=False)
        elif k_lower == "polygon":
            sides = int(self.src_obj.parameters.get("sides", 6))
            r = float(self.src_obj.parameters.get("radius", 15.0))
            self.preview_mesh = create_cylinder_mesh(r, abs(self.height), segments=sides, center=False)
        else:
            self.preview_mesh = create_box_mesh(20.0, 20.0, abs(self.height), center=False)

        base_z = self.base_pt[2] if self.height >= 0 else self.base_pt[2] + self.height
        self.preview_pos = np.array([self.base_pt[0], self.base_pt[1], base_z], dtype=np.float32)
        self.prompt = f"EXTRUDE: Specify height of extrusion [Height: {self.height:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        try:
            from ..commands.solid_commands import ExtrudeCommand
        except (ImportError, ValueError):
            from commands.solid_commands import ExtrudeCommand
        cmd = ExtrudeCommand(self.doc, self.source_id, height=self.height)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        if self.preview_mesh:
            return self.preview_mesh, self.preview_pos, (0.0, 0.85, 1.0, 0.5)
        return None


class PresspullJig(CADJig):
    """
    AutoCAD PRESSPULL Interactive Jig:
    Dynamically offsets or pulls 3D solid faces by distance D.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.obj = doc.get_object(obj_id)
        self.distance = 5.0
        self.is_vertical_drag = True
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"PRESSPULL ({self.obj.name if self.obj else ''}): Specify offset distance (move cursor or type distance):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        delta_z = float(world_pt[2] - self.base_pt[2])
        if abs(delta_z) < 0.1:
            delta_z = 0.1 if delta_z >= 0 else -0.1
        self.distance = delta_z
        self.prompt = f"PRESSPULL: Specify offset distance [Offset: {self.distance:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        try:
            from ..commands.solid_commands import PresspullCommand
        except (ImportError, ValueError):
            from commands.solid_commands import PresspullCommand
        cmd = PresspullCommand(self.doc, self.obj_id, distance=self.distance)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        return None


class FilletEdgeJig(CADJig):
    """
    AutoCAD FILLETEDGE Interactive Jig:
    Specifies fillet radius R with real-time prompt and commits FilletEdgeCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.obj = doc.get_object(obj_id)
        self.radius = 2.0
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"FILLETEDGE ({self.obj.name if self.obj else ''}): Specify fillet radius <{self.radius:.1f}>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        dist = float(np.linalg.norm(world_pt[:2] - self.base_pt[:2]))
        if dist > 0.1:
            self.radius = min(20.0, max(0.5, dist))
            self.prompt = f"FILLETEDGE: Specify fillet radius [Radius: {self.radius:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        try:
            from ..commands.solid_commands import FilletEdgeCommand
        except (ImportError, ValueError):
            from commands.solid_commands import FilletEdgeCommand
        cmd = FilletEdgeCommand(self.doc, self.obj_id, radius=self.radius)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        return None


class ChamferEdgeJig(CADJig):
    """
    AutoCAD CHAMFEREDGE Interactive Jig:
    Specifies chamfer distance D with real-time prompt and commits ChamferEdgeCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.obj = doc.get_object(obj_id)
        self.distance = 2.0
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"CHAMFEREDGE ({self.obj.name if self.obj else ''}): Specify chamfer distance <{self.distance:.1f}>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        dist = float(np.linalg.norm(world_pt[:2] - self.base_pt[:2]))
        if dist > 0.1:
            self.distance = min(20.0, max(0.5, dist))
            self.prompt = f"CHAMFEREDGE: Specify chamfer distance [Distance: {self.distance:.2f}]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        try:
            from ..commands.solid_commands import ChamferEdgeCommand
        except (ImportError, ValueError):
            from commands.solid_commands import ChamferEdgeCommand
        cmd = ChamferEdgeCommand(self.doc, self.obj_id, distance=self.distance)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        return None


class CommandSelectionJig(CADJig):
    """
    AutoCAD Interactive Selection Mode:
    When any command is invoked without pre-selected objects, this Jig prompts:
    "{command_name}: Select objects (Click object or drag crossing box, press Enter to finish):"
    Supports:
    - Direct single entity clicking
    - Drag / crossing box selection ("quét chọn đối tượng")
    - AutoCAD cumulative selection
    - Enter / Space / Right-click completion
    """
    is_selection_jig = True

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, command_name: str,
                 callback: Any, multi_select: bool = False,
                 prompt_text: Optional[str] = None):
        super().__init__(doc, cmd_mgr)
        self.command_name = command_name.upper()
        self.callback = callback
        self.multi_select = multi_select
        self.selected_ids: list[int] = []
        default_prompt = f"{self.command_name}: Select objects (Click or drag crossing box, press Enter to finish):" if multi_select else f"{self.command_name}: Select object to {command_name.lower()} (Click or drag box):"
        self.prompt = prompt_text or default_prompt

    def on_object_picked(self, obj_id: int) -> bool:
        """Called when user clicks directly on an entity."""
        if obj_id not in self.selected_ids:
            self.selected_ids.append(obj_id)
            self.doc.select_object(obj_id, multi=self.multi_select, additive=self.multi_select)
        if not self.multi_select:
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
            self.callback(self.selected_ids)
            return True
        else:
            self.prompt = f"{self.command_name}: {len(self.selected_ids)} object(s) selected (Click or drag box, press Enter to finish):"
            return False

    def on_objects_box_selected(self, obj_ids: list[int]) -> bool:
        """Called when user drags a crossing or window box over entities ('quét')."""
        added = False
        for oid in obj_ids:
            if oid not in self.selected_ids:
                self.selected_ids.append(oid)
                added = True
        if self.selected_ids:
            self.doc.select_objects(self.selected_ids, mode="replace")
        if not self.multi_select and self.selected_ids:
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
            self.callback([self.selected_ids[0]])
            return True
        else:
            self.prompt = f"{self.command_name}: {len(self.selected_ids)} object(s) selected (Click or drag box, press Enter to finish):"
            return False

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = None
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)
            if pick_id is None and hasattr(self.viewport, "drafting"):
                snap = getattr(self.viewport.drafting, "active_snap", None)
                if snap and getattr(snap, "obj_id", 0) > 0:
                    pick_id = snap.obj_id
            if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                self.viewport.hovered_obj_id = pick_id
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = self.viewport._raycast_pick(sx, sy) if hasattr(self.viewport, "_raycast_pick") else None
            if pick_id is not None:
                return self.on_object_picked(pick_id)
        return False

    def on_enter(self) -> bool:
        self.is_active = False
        if self.viewport:
            self.viewport.hovered_obj_id = None
        self.callback(self.selected_ids)
        return True

    def on_cancel(self):
        super().on_cancel()
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()

    def get_preview_mesh(self):
        return None


class RevolveJig(CADJig):
    """
    AutoCAD REVOLVE Interactive Jig:
    Takes 2D profile and dynamically drags revolution angle around axis (X, Y, or Z).
    Enter or click commits RevolveCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, source_id: int, axis_name: str = "Z"):
        super().__init__(doc, cmd_mgr)
        self.source_id = source_id
        self.src_obj = doc.get_object(source_id)
        self.angle_deg = 360.0
        self.axis_name = axis_name.upper()
        self.base_pt = self.src_obj.position.copy() if self.src_obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"REVOLVE ({self.src_obj.name if self.src_obj else ''}): Specify angle of revolution <360>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        dx = float(world_pt[0] - self.base_pt[0])
        dy = float(world_pt[1] - self.base_pt[1])
        angle = math.degrees(math.atan2(dy, dx))
        if angle < 0:
            angle += 360.0
        self.angle_deg = max(15.0, min(360.0, angle if angle > 5 else 360.0))
        self.prompt = f"REVOLVE: Specify angle of revolution [Angle: {self.angle_deg:.1f}°]:"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        try:
            from ..commands.solid_commands import RevolveCommand
        except (ImportError, ValueError):
            from commands.solid_commands import RevolveCommand
        axis_map = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}
        axis = axis_map.get(self.axis_name, (0, 0, 1))
        cmd = RevolveCommand(self.doc, self.source_id, angle_deg=self.angle_deg, axis=axis)
        self.cmd_mgr.execute(cmd)
        self.is_active = False
        return True

    def get_preview_mesh(self):
        return None


class SweepJig(CADJig):
    """
    AutoCAD SWEEP Interactive Two-Step Jig:
    Bước 1: Chọn đường biên dạng Profile (Circle, Arc, Polyline...).
            Thông báo rõ ràng, highlight vật thể. Có thể nhấn Enter/Space/Click để xác nhận OK.
    Bước 2: Chọn đường dẫn Path curve (Line, Arc, Spline...).
            Thông báo thành công và tự động commit SweepCommand tạo khối 3D Solid.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, profile_id: Optional[int] = None):
        super().__init__(doc, cmd_mgr)
        self.profile_id = profile_id
        self.path_id: Optional[int] = None
        self.stage = 1 if profile_id is not None else 0
        if self.stage == 0:
            self.prompt = "SWEEP [Bước 1/2]: Click chọn đường BIÊN DẠNG (Profile):"
        else:
            prof_name = doc.get_object(profile_id).name if doc.get_object(profile_id) else f"#{profile_id}"
            self.prompt = f"SWEEP [Bước 2/2] (Profile: {prof_name}): Click chọn đường DẪN (Path):"

    def _log_console(self, text: str, success: bool = False, error: bool = False):
        if self.viewport:
            win = self.viewport.window()
            if hasattr(win, "console") and win.console and hasattr(win.console, "log"):
                win.console.log(text, success=success, error=error)

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = None
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)
            if pick_id is None and hasattr(self.viewport, "drafting"):
                snap = getattr(self.viewport.drafting, "active_snap", None)
                if snap and getattr(snap, "obj_id", 0) > 0:
                    pick_id = snap.obj_id
            if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                self.viewport.hovered_obj_id = pick_id
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        pick_id = None
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)

        # 1. Fallback to active OSNAP object (e.g. Midpoint, Endpoint, Center)
        if pick_id is None and self.viewport and hasattr(self.viewport, "drafting"):
            snap = getattr(self.viewport.drafting, "active_snap", None)
            if snap and getattr(snap, "obj_id", 0) > 0:
                pick_id = snap.obj_id

        # 2. Fallback to nearest candidate object near clicked world point
        if pick_id is None and self.doc and hasattr(self.doc, "get_candidate_objects_near_point"):
            near_cands = self.doc.get_candidate_objects_near_point(world_pt, radius=50.0)
            if near_cands:
                pick_id = near_cands[0].obj_id

        # Nếu click trượt hoàn toàn:
        if pick_id is None:
            stage_name = "BIÊN DẠNG (Profile)" if self.stage == 0 else "đường DẪN (Path)"
            self._log_console(f"SWEEP: Chưa bắt trúng đối tượng nào. Vui lòng click đúng vào đường {stage_name}.", error=True)
            return False

        # --- Xử lý Stage 0: Chọn Profile ---
        if self.stage == 0:
            self.profile_id = pick_id
            self.stage = 1
            prof = self.doc.get_object(pick_id)
            prof_name = prof.name if prof else f"#{pick_id}"
            self.doc.select_object(pick_id, multi=False, additive=False)
            self._log_console(f"✔ [OK] Đã chọn Profile: '{prof_name}'.", success=True)
            self._log_console(f"SWEEP [Bước 2/2]: Hãy click chọn tiếp đường DẪN (Path curve)...")
            self.prompt = f"SWEEP [Bước 2/2] (Profile: {prof_name}): Click chọn đường DẪN (Path):"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()
            return False

        # --- Xử lý Stage 1: Chọn Path & Thực thi ---
        elif self.stage == 1:
            if pick_id == self.profile_id:
                self._log_console("SWEEP: Đường dẫn (Path) không được trùng với Profile. Vui lòng chọn đường khác!", error=True)
                return False
            self.path_id = pick_id
            prof = self.doc.get_object(self.profile_id)
            path = self.doc.get_object(pick_id)
            prof_k = getattr(prof, "kind", "").lower() if prof else ""
            path_k = getattr(path, "kind", "").lower() if path else ""
            if prof_k in ("line", "polyline", "3dpolyline") and path_k in ("circle", "ellipse"):
                self.profile_id, self.path_id = self.path_id, self.profile_id
                self._log_console(f"ℹ [Tự động đảo chiều] Nhận diện Profile: '{path.name}', Path: '{prof.name}'. Đang tạo khối 3D Solid...", success=True)
            else:
                path_name = path.name if path else f"#{pick_id}"
                self._log_console(f"✔ [OK] Đã chọn Path: '{path_name}'. Đang tạo khối 3D Solid...", success=True)
            return self.on_enter()

        return False

    def on_enter(self) -> bool:
        if self.stage == 0 and self.profile_id is not None:
            self.stage = 1
            prof = self.doc.get_object(self.profile_id)
            prof_name = prof.name if prof else f"#{self.profile_id}"
            self._log_console(f"✔ [OK] Đã xác nhận Profile '{prof_name}'. Tiếp theo: Click chọn đường DẪN (Path):", success=True)
            self.prompt = f"SWEEP [Bước 2/2]: Click chọn đường DẪN (Path):"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()
            return False

        if self.profile_id is not None and self.path_id is not None:
            try:
                from ..commands.solid_commands import SweepCommand
            except (ImportError, ValueError):
                from commands.solid_commands import SweepCommand
            cmd = SweepCommand(self.doc, self.profile_id, self.path_id)
            success = self.cmd_mgr.execute(cmd)
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
                self.viewport.update()
            if success and cmd.created_obj:
                self._log_console(f"SWEEP: Thành công! Đã tạo khối 3D Solid '{cmd.created_obj.name}'.", success=True)
            return True
        return False

    def on_cancel(self):
        super().on_cancel()
        self._log_console("SWEEP: Đã hủy lệnh.")
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()

    def get_preview_mesh(self):
        return None


class LoftJig(CADJig):
    """
    AutoCAD LOFT Interactive Jig:
    Sequentially select 2 or more cross-section curves in lofting order.
    Pressing Enter commits LoftCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.section_ids: list[int] = []
        self.prompt = "LOFT: Select cross-sections in lofting order (Click 1st section):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = None
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)
            if pick_id is None and hasattr(self.viewport, "drafting"):
                snap = getattr(self.viewport.drafting, "active_snap", None)
                if snap and getattr(snap, "obj_id", 0) > 0:
                    pick_id = snap.obj_id
            if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                self.viewport.hovered_obj_id = pick_id
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = self.viewport._raycast_pick(sx, sy) if hasattr(self.viewport, "_raycast_pick") else None
            if pick_id is not None and pick_id not in self.section_ids:
                self.section_ids.append(pick_id)
                self.doc.select_object(pick_id, multi=True, additive=True)
                self.prompt = f"LOFT: {len(self.section_ids)} cross-section(s) selected (Click next section or press Enter to create solid):"
                return False
        return False

    def on_enter(self) -> bool:
        if len(self.section_ids) >= 2:
            try:
                from ..commands.solid_commands import LoftCommand
            except (ImportError, ValueError):
                from commands.solid_commands import LoftCommand
            cmd = LoftCommand(self.doc, self.section_ids)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
            return True
        return False

    def on_cancel(self):
        super().on_cancel()
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()

    def get_preview_mesh(self):
        return None


class SectionJig(CADJig):
    """
    AutoCAD SECTION Interactive Jig:
    Stage 0: Pick 3D solid to section.
    Stage 1: Pick cutting plane origin / normal (or Enter for XY midpoint plane).
    Commits SectionCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: Optional[int] = None):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 1 if obj_id is not None else 0
        if self.stage == 0:
            self.prompt = "SECTION: Select 3D solid to create cross section (Click solid):"
        else:
            self.prompt = "SECTION: Specify first point on section plane (or press Enter for XY center plane):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0 and self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)
                if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                    self.viewport.hovered_obj_id = pick_id
                    self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
                sx = self.viewport.mouse_screen_pos.x()
                sy = self.viewport.mouse_screen_pos.y()
                pick_id = self.viewport._raycast_pick(sx, sy) if hasattr(self.viewport, "_raycast_pick") else None
                if pick_id is not None:
                    self.obj_id = pick_id
                    self.stage = 1
                    self.doc.select_object(pick_id, multi=False, additive=False)
                    self.prompt = "SECTION: Specify point on cutting plane (or press Enter for XY center plane):"
                    return False
        elif self.stage == 1:
            return self._commit(plane_pt=tuple(world_pt))
        return False

    def on_enter(self) -> bool:
        if self.obj_id is not None:
            obj = self.doc.get_object(self.obj_id)
            pos = tuple(obj.position) if obj else (0.0, 0.0, 0.0)
            return self._commit(plane_pt=pos)
        return False

    def _commit(self, plane_pt=(0.0, 0.0, 0.0), plane_normal=(0.0, 0.0, 1.0)) -> bool:
        if self.obj_id is not None:
            try:
                from ..commands.solid_commands import SectionCommand
            except (ImportError, ValueError):
                from commands.solid_commands import SectionCommand
            cmd = SectionCommand(self.doc, self.obj_id, plane_point=plane_pt, plane_normal=plane_normal)
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
            return True
        return False

    def on_cancel(self):
        super().on_cancel()
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()

    def get_preview_mesh(self):
        return None
