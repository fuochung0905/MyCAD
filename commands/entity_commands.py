# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD Entity Creation Commands
Implements full AutoCAD-compatible entity generation commands across all 10 core Entity Groups:
1. Basic Curves: Ray, Xline, Spline, Helix, Mline
2. Polylines & Meshes: 3DPoly, 3DFace, SubDMesh
3. 2D Filled Geometries: Hatch, Region, Solid2D, Trace, Wipeout
4. Annotations: Text, MText, Dimension (Aligned, Linear, Radial, Diametric, Angular, Arc), Leader, MLeader, Tolerance
5. Blocks & References: Block, Insert, MInsert, AttDef
6. View, Image & Underlay: Viewport, Camera, Image, Underlay (PDF/DWF/DGN)
7. Specialized: Table, Light

Each command:
- Inherits from CADCommand with complete undo/redo support.
- Leverages compiled native C++ (cad_entities_cpp) and OpenCASCADE (OCCT) topology when available.
- Renders GPU-ready tessellated MeshData for high-performance viewport display.
"""

from __future__ import annotations
import math
from typing import Optional, List, Tuple, Union, Any
import numpy as np

from .base_command import CADCommand

try:
    from ..core.geometry import (
        MeshData, create_line_mesh, create_polyline_mesh, create_rectangle_mesh,
        create_polygon_mesh, create_ray_mesh, create_xline_mesh, create_spline_mesh,
        create_helix_mesh, create_mline_mesh, create_solid2d_mesh, create_hatch_mesh,
        create_wipeout_mesh, create_leader_mesh, create_dimension_mesh,
        create_viewport_entity_mesh, create_image_mesh, create_box_mesh, create_cylinder_mesh, create_pyramid_mesh
    )
    from ..core.document import CADObject, CADDocument
    from ..core.kernel_bridge import KernelBridge
    from ..core.occt_api import OcctEngine, is_occt_available
except (ImportError, ValueError):
    from core.geometry import (
        MeshData, create_line_mesh, create_polyline_mesh, create_rectangle_mesh,
        create_polygon_mesh, create_ray_mesh, create_xline_mesh, create_spline_mesh,
        create_helix_mesh, create_mline_mesh, create_solid2d_mesh, create_hatch_mesh,
        create_wipeout_mesh, create_leader_mesh, create_dimension_mesh,
        create_viewport_entity_mesh, create_image_mesh, create_box_mesh, create_cylinder_mesh, create_pyramid_mesh
    )
    from core.document import CADObject, CADDocument
    from core.kernel_bridge import KernelBridge
    from core.occt_api import OcctEngine, is_occt_available

try:
    import cad_entities_cpp as cpp_core
    CPP_CORE_AVAILABLE = True
except ImportError:
    try:
        from core import cad_entities_cpp as cpp_core
        CPP_CORE_AVAILABLE = True
    except ImportError:
        cpp_core = None
        CPP_CORE_AVAILABLE = False


def _cpp_mesh_to_python(c_mesh) -> MeshData:
    """Converts a native C++ CppMeshData into a Python MeshData."""
    if c_mesh is None:
        return MeshData()
    v_raw = np.array(c_mesh.vertices, dtype=np.float32)
    n_raw = np.array(c_mesh.normals, dtype=np.float32)
    t_raw = np.array(c_mesh.triangles, dtype=np.uint32)
    e_raw = np.array(c_mesh.edges, dtype=np.float32)

    verts = v_raw.reshape(-1, 3) if len(v_raw) >= 3 else np.zeros((0, 3), dtype=np.float32)
    norms = n_raw.reshape(-1, 3) if len(n_raw) >= 3 else np.zeros((0, 3), dtype=np.float32)
    tris = t_raw.reshape(-1, 3) if len(t_raw) >= 3 else np.zeros((0, 3), dtype=np.uint32)
    edges = e_raw.reshape(-1, 2, 3) if len(e_raw) >= 6 else np.zeros((0, 2, 3), dtype=np.float32)
    return MeshData(vertices=verts, normals=norms, triangles=tris, edges=edges)


# =============================================================================
# GROUP 1: BASIC CURVES (RAY, XLINE, SPLINE, HELIX, MLINE)
# =============================================================================

class CreateRayCommand(CADCommand):
    """AutoCAD RAY Command: Semi-infinite line originating from base point."""

    def __init__(self, doc: CADDocument,
                 base_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 direction: tuple[float, float, float] = (1.0, 0.0, 0.0),
                 length: float = 10000.0, name: str = ""):
        super().__init__(doc, "Create Ray")
        self.base_point = np.array(base_point, dtype=np.float32)
        dir_vec = np.array(direction, dtype=np.float32)
        norm = np.linalg.norm(dir_vec)
        self.direction = dir_vec / (norm if norm > 1e-6 else 1.0)
        self.length = float(length)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_ray_mesh(self.base_point, self.direction, self.length)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "ray"]) + 1
            name = self.custom_name or f"Ray_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            
            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbRay(
                    cpp_core.Vec3(float(self.base_point[0]), float(self.base_point[1]), float(self.base_point[2])),
                    cpp_core.Vec3(float(self.direction[0]), float(self.direction[1]), float(self.direction[2]))
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Ray",
                mesh=mesh,
                position=self.base_point.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "base_point": tuple(float(x) for x in self.base_point),
                    "direction": tuple(float(x) for x in self.direction),
                    "length": self.length,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateXlineCommand(CADCommand):
    """AutoCAD XLINE / XL Command: Infinite construction line passing through base point."""

    def __init__(self, doc: CADDocument,
                 base_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 direction: tuple[float, float, float] = (1.0, 0.0, 0.0),
                 half_length: float = 10000.0, name: str = ""):
        super().__init__(doc, "Create Xline")
        self.base_point = np.array(base_point, dtype=np.float32)
        dir_vec = np.array(direction, dtype=np.float32)
        norm = np.linalg.norm(dir_vec)
        self.direction = dir_vec / (norm if norm > 1e-6 else 1.0)
        self.half_length = float(half_length)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_xline_mesh(self.base_point, self.direction, self.half_length)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "xline"]) + 1
            name = self.custom_name or f"Xline_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            
            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbXline(
                    cpp_core.Vec3(float(self.base_point[0]), float(self.base_point[1]), float(self.base_point[2])),
                    cpp_core.Vec3(float(self.direction[0]), float(self.direction[1]), float(self.direction[2]))
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Xline",
                mesh=mesh,
                position=self.base_point.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "base_point": tuple(float(x) for x in self.base_point),
                    "direction": tuple(float(x) for x in self.direction),
                    "half_length": self.half_length,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateSplineCommand(CADCommand):
    """AutoCAD SPLINE Command: Non-Uniform Rational B-Spline (NURBS) curve."""

    def __init__(self, doc: CADDocument,
                 control_points: list[tuple[float, float, float] | np.ndarray],
                 degree: int = 3, is_closed: bool = False, name: str = ""):
        super().__init__(doc, "Create Spline")
        self.control_points = [np.array(p, dtype=np.float32) for p in control_points]
        self.degree = int(degree)
        self.is_closed = bool(is_closed)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_spline_mesh(self.control_points, self.degree)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "spline"]) + 1
            name = self.custom_name or f"Spline_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.control_points]
                cpp_obj = cpp_core.AcDbSpline(cpp_pts, self.degree, self.is_closed)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Spline",
                mesh=mesh,
                position=self.control_points[0].copy() if self.control_points else np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "control_points": [tuple(float(x) for x in p) for p in self.control_points],
                    "degree": self.degree,
                    "is_closed": self.is_closed,
                    "num_points": len(self.control_points),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateHelixCommand(CADCommand):
    """AutoCAD HELIX Command: 3D spiral curve with base radius, top radius, height, and turns."""

    def __init__(self, doc: CADDocument,
                 base_center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 radius_base: float = 20.0, radius_top: float = 20.0,
                 height: float = 50.0, turns: float = 5.0, name: str = ""):
        super().__init__(doc, "Create Helix")
        self.base_center = np.array(base_center, dtype=np.float32)
        self.radius_base = float(radius_base)
        self.radius_top = float(radius_top)
        self.height = float(height)
        self.turns = float(turns)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_helix_mesh(self.base_center, self.radius_base, self.radius_top, self.height, self.turns)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "helix"]) + 1
            name = self.custom_name or f"Helix_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbHelix(
                    cpp_core.Vec3(float(self.base_center[0]), float(self.base_center[1]), float(self.base_center[2])),
                    self.radius_base, self.radius_top, self.height, self.turns
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Helix",
                mesh=mesh,
                position=self.base_center.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "base_center": tuple(float(x) for x in self.base_center),
                    "radius_base": self.radius_base,
                    "radius_top": self.radius_top,
                    "height": self.height,
                    "turns": self.turns,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateMlineCommand(CADCommand):
    """AutoCAD MLINE Command: Multiple parallel lines with offsets."""

    def __init__(self, doc: CADDocument,
                 vertices: list[tuple[float, float, float] | np.ndarray],
                 offsets: list[float] = [-5.0, 5.0], name: str = ""):
        super().__init__(doc, "Create MLine")
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.offsets = [float(o) for o in offsets]
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_mline_mesh(self.vertices, self.offsets)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "mline"]) + 1
            name = self.custom_name or f"MLine_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(v[0]), float(v[1]), float(v[2])) for v in self.vertices]
                cpp_obj = cpp_core.AcDbMline(cpp_pts, self.offsets)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="MLine",
                mesh=mesh,
                position=self.vertices[0].copy() if self.vertices else np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "vertices": [tuple(float(x) for x in v) for v in self.vertices],
                    "offsets": self.offsets,
                    "lines_count": len(self.offsets),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 2: POLYLINES & MESHES (3DPOLY, 3DFACE, SUBDMESH)
# =============================================================================

class Create3dPolylineCommand(CADCommand):
    """AutoCAD 3DPOLY Command: 3D polyline connecting arbitrary 3D vertices."""

    def __init__(self, doc: CADDocument,
                 points: list[tuple[float, float, float] | np.ndarray],
                 is_closed: bool = False, name: str = ""):
        super().__init__(doc, "Create 3D Polyline")
        self.points = [np.array(p, dtype=np.float32) for p in points]
        self.is_closed = bool(is_closed)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_polyline_mesh(self.points, closed=self.is_closed)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "3dpolyline"]) + 1
            name = self.custom_name or f"3DPoly_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.points]
                cpp_obj = cpp_core.AcDb3dPolyline(cpp_pts, self.is_closed)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="3DPolyline",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "points": [tuple(float(x) for x in p) for p in self.points],
                    "is_closed": self.is_closed,
                    "num_points": len(self.points),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateFaceCommand(CADCommand):
    """AutoCAD 3DFACE Command: 3-point or 4-point planar surface patch."""

    def __init__(self, doc: CADDocument,
                 pt1: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 pt2: tuple[float, float, float] = (20.0, 0.0, 0.0),
                 pt3: tuple[float, float, float] = (20.0, 20.0, 0.0),
                 pt4: Optional[tuple[float, float, float]] = None,
                 name: str = ""):
        super().__init__(doc, "Create 3DFace")
        self.p1 = np.array(pt1, dtype=np.float32)
        self.p2 = np.array(pt2, dtype=np.float32)
        self.p3 = np.array(pt3, dtype=np.float32)
        self.p4 = np.array(pt4 if pt4 is not None else pt3, dtype=np.float32)
        self.is_quad = pt4 is not None and not np.allclose(pt3, pt4)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            if self.is_quad:
                pts = [self.p1, self.p2, self.p3, self.p4]
                tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
                edges = np.array([
                    [self.p1, self.p2], [self.p2, self.p3],
                    [self.p3, self.p4], [self.p4, self.p1]
                ], dtype=np.float32)
            else:
                pts = [self.p1, self.p2, self.p3]
                tris = np.array([[0, 1, 2]], dtype=np.uint32)
                edges = np.array([
                    [self.p1, self.p2], [self.p2, self.p3], [self.p3, self.p1]
                ], dtype=np.float32)

            v_arr = np.array(pts, dtype=np.float32)
            n_val = np.cross(self.p2 - self.p1, self.p3 - self.p1)
            norm = np.linalg.norm(n_val)
            norm_v = n_val / (norm if norm > 1e-6 else 1.0)
            n_arr = np.tile(norm_v, (len(pts), 1)).astype(np.float32)
            mesh = MeshData(vertices=v_arr, normals=n_arr, triangles=tris, edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "3dface"]) + 1
            name = self.custom_name or f"3DFace_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbFace(
                    cpp_core.Vec3(float(self.p1[0]), float(self.p1[1]), float(self.p1[2])),
                    cpp_core.Vec3(float(self.p2[0]), float(self.p2[1]), float(self.p2[2])),
                    cpp_core.Vec3(float(self.p3[0]), float(self.p3[1]), float(self.p3[2])),
                    cpp_core.Vec3(float(self.p4[0]), float(self.p4[1]), float(self.p4[2]))
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="3DFace",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "pt1": tuple(float(x) for x in self.p1),
                    "pt2": tuple(float(x) for x in self.p2),
                    "pt3": tuple(float(x) for x in self.p3),
                    "pt4": tuple(float(x) for x in self.p4),
                    "is_quad": self.is_quad,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateSubDMeshCommand(CADCommand):
    """AutoCAD MESH / SUBDMESH Command: Sub-division polygon mesh primitive."""

    def __init__(self, doc: CADDocument,
                 mesh_type: str = "Box",
                 size: tuple[float, float, float] = (20.0, 20.0, 20.0),
                 subdiv_level: int = 1,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create SubD Mesh ({mesh_type})")
        self.mesh_type = mesh_type
        self.size = tuple(float(x) for x in size)
        self.subdiv_level = int(subdiv_level)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            if self.mesh_type.lower() == "box":
                mesh = create_box_mesh(self.size[0], self.size[1], self.size[2])
            elif self.mesh_type.lower() == "cylinder":
                mesh = create_cylinder_mesh(self.size[0] * 0.5, self.size[2])
            else:
                mesh = create_box_mesh(self.size[0], self.size[1], self.size[2])

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "mesh"]) + 1
            name = self.custom_name or f"SubDMesh_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in mesh.vertices]
                cpp_faces = [[int(t[0]), int(t[1]), int(t[2])] for t in mesh.triangles]
                cpp_obj = cpp_core.AcDbSubDMesh(cpp_pts, cpp_faces)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Mesh",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "mesh_type": self.mesh_type,
                    "subdiv_level": self.subdiv_level,
                    "vertex_count": len(mesh.vertices),
                    "face_count": len(mesh.triangles),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 3: 2D FILLED GEOMETRIES (HATCH, REGION, SOLID 2D, TRACE, WIPEOUT)
# =============================================================================

class CreateHatchCommand(CADCommand):
    """AutoCAD HATCH Command: Associative 2D pattern fill."""

    def __init__(self, doc: CADDocument,
                 boundary_points: list[tuple[float, float, float] | np.ndarray],
                 pattern: str = "ANSI31", scale: float = 1.0, angle_deg: float = 45.0,
                 name: str = ""):
        super().__init__(doc, f"Create Hatch ({pattern})")
        self.boundary_points = [np.array(p, dtype=np.float32) for p in boundary_points]
        self.pattern = pattern
        self.scale = float(scale)
        self.angle_deg = float(angle_deg)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_hatch_mesh(self.boundary_points, self.pattern, self.scale, self.angle_deg)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "hatch"]) + 1
            name = self.custom_name or f"Hatch_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.boundary_points]
                cpp_obj = cpp_core.AcDbHatch(cpp_pts, self.pattern, self.scale)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Hatch",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "pattern": self.pattern,
                    "scale": self.scale,
                    "angle_deg": self.angle_deg,
                    "boundary_points": [tuple(float(x) for x in p) for p in self.boundary_points],
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateRegionCommand(CADCommand):
    """AutoCAD REGION Command: Converts closed 2D curves into a planar B-Rep surface."""

    def __init__(self, doc: CADDocument,
                 boundary_points: list[tuple[float, float, float] | np.ndarray],
                 name: str = ""):
        super().__init__(doc, "Create Region")
        self.boundary_points = [np.array(p, dtype=np.float32) for p in boundary_points]
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            # Generate mesh polygon
            pts = self.boundary_points
            n = len(pts)
            if n < 3:
                return False

            v_arr = np.array(pts, dtype=np.float32)
            tris = []
            for i in range(1, n - 1):
                tris.append([0, i, i + 1])
            tris_arr = np.array(tris, dtype=np.uint32)

            edges = []
            for i in range(n):
                edges.append([pts[i], pts[(i + 1) % n]])
            edges_arr = np.array(edges, dtype=np.float32)
            n_arr = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (n, 1))

            mesh = MeshData(vertices=v_arr, normals=n_arr, triangles=tris_arr, edges=edges_arr)

            # Generate OCCT planar B-Rep Face
            brep_shape = None
            if is_occt_available():
                try:
                    brep_shape = OcctEngine.shape_from_polygon(pts)
                except Exception:
                    pass

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "region"]) + 1
            name = self.custom_name or f"Region_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.boundary_points]
                cpp_obj = cpp_core.AcDbRegion(cpp_pts)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Region",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                brep=brep_shape,
                parameters={
                    "boundary_points": [tuple(float(x) for x in p) for p in self.boundary_points],
                    "area": float(cpp_obj.area()) if cpp_obj else 0.0,
                    "perimeter": float(cpp_obj.perimeter()) if cpp_obj else 0.0,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateSolid2dCommand(CADCommand):
    """AutoCAD SOLID (2D) Command: Filled quadrilateral or triangular 2D solid."""

    def __init__(self, doc: CADDocument,
                 points: list[tuple[float, float, float] | np.ndarray],
                 name: str = ""):
        super().__init__(doc, "Create Solid2D")
        self.points = [np.array(p, dtype=np.float32) for p in points]
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_solid2d_mesh(self.points)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "solid2d"]) + 1
            name = self.custom_name or f"Solid2D_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.points]
                cpp_obj = cpp_core.AcDbSolid2d(cpp_pts)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Solid2d",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "points": [tuple(float(x) for x in p) for p in self.points],
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateTraceCommand(CADCommand):
    """AutoCAD TRACE Command: Solid filled lines of constant width."""

    def __init__(self, doc: CADDocument,
                 start: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 end: tuple[float, float, float] = (50.0, 0.0, 0.0),
                 width: float = 5.0, name: str = ""):
        super().__init__(doc, f"Create Trace (W={width:g})")
        self.p1 = np.array(start, dtype=np.float32)
        self.p2 = np.array(end, dtype=np.float32)
        self.width = float(width)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            d = self.p2 - self.p1
            norm = np.linalg.norm(d[:2])
            if norm < 1e-6:
                return False
            perp = np.array([-d[1], d[0], 0.0], dtype=np.float32) / norm * (self.width * 0.5)
            pts = [
                self.p1 - perp,
                self.p1 + perp,
                self.p2 + perp,
                self.p2 - perp
            ]
            mesh = create_solid2d_mesh(pts)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "trace"]) + 1
            name = self.custom_name or f"Trace_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in pts]
                cpp_obj = cpp_core.AcDbTrace(cpp_pts[0], cpp_pts[1], cpp_pts[2], cpp_pts[3])

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Trace",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "start": tuple(float(x) for x in self.p1),
                    "end": tuple(float(x) for x in self.p2),
                    "width": self.width,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateWipeoutCommand(CADCommand):
    """AutoCAD WIPEOUT Command: Polygonal blanking mask that conceals underlying geometry."""

    def __init__(self, doc: CADDocument,
                 boundary_points: list[tuple[float, float, float] | np.ndarray],
                 name: str = ""):
        super().__init__(doc, "Create Wipeout")
        self.boundary_points = [np.array(p, dtype=np.float32) for p in boundary_points]
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_wipeout_mesh(self.boundary_points)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "wipeout"]) + 1
            name = self.custom_name or f"Wipeout_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.1, 0.1, 0.1, 1.0) # Mask background color

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.boundary_points]
                cpp_obj = cpp_core.AcDbWipeout(cpp_pts)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Wipeout",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "boundary_points": [tuple(float(x) for x in p) for p in self.boundary_points],
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 4: ANNOTATIONS & DIMENSIONS
# =============================================================================

class CreateTextCommand(CADCommand):
    """AutoCAD TEXT / DTEXT / DT Command: Single-line database text entity."""

    def __init__(self, doc: CADDocument,
                 text: str = "Standard Text",
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 height: float = 2.5, rotation: float = 0.0, name: str = ""):
        super().__init__(doc, f"Create Text '{text}'")
        self.text = str(text)
        self.position = np.array(position, dtype=np.float32)
        self.height = float(height)
        self.rotation = float(rotation)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            w = len(self.text) * self.height * 0.7
            h = self.height
            # Tessellate text wireframe rectangle bounding outline
            pts = np.array([
                [0.0, 0.0, 0.0],
                [w, 0.0, 0.0],
                [w, h, 0.0],
                [0.0, h, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "text"]) + 1
            name = self.custom_name or f"Text_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbText(
                    self.text,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.height, self.rotation
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Text",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "text": self.text,
                    "height": self.height,
                    "rotation": self.rotation,
                    "width": w,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateMTextCommand(CADCommand):
    """AutoCAD MTEXT / MT / T Command: Multi-line formatted text block."""

    def __init__(self, doc: CADDocument,
                 text: str = "Multi-line Text",
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 height: float = 2.5, width: float = 50.0,
                 rotation: float = 0.0, name: str = ""):
        super().__init__(doc, f"Create MText '{text[:15]}...'")
        self.text = str(text)
        self.position = np.array(position, dtype=np.float32)
        self.height = float(height)
        self.width = float(width)
        self.rotation = float(rotation)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            lines = self.text.split("\n")
            total_h = max(1, len(lines)) * self.height * 1.4
            pts = np.array([
                [0.0, 0.0, 0.0],
                [self.width, 0.0, 0.0],
                [self.width, -total_h, 0.0],
                [0.0, -total_h, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "mtext"]) + 1
            name = self.custom_name or f"MText_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbMText(
                    self.text,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.height, self.width
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="MText",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "text": self.text,
                    "height": self.height,
                    "width": self.width,
                    "rotation": self.rotation,
                    "line_count": len(lines),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateDimensionCommand(CADCommand):
    """
    AutoCAD DIMENSION Commands:
    Supports Aligned (DIMALIGNED), Linear/Rotated (DIMLINEAR),
    Radial (DIMRADIUS), Diametric (DIMDIAMETER), Angular (DIMANGULAR), and Arc (DIMARC).
    """

    def __init__(self, doc: CADDocument,
                 p1: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 p2: tuple[float, float, float] = (50.0, 0.0, 0.0),
                 dim_pt: tuple[float, float, float] = (25.0, 15.0, 0.0),
                 dim_type: str = "ALIGNED", name: str = ""):
        super().__init__(doc, f"Create Dimension ({dim_type})")
        self.p1 = np.array(p1, dtype=np.float32)
        self.p2 = np.array(p2, dtype=np.float32)
        self.dim_pt = np.array(dim_pt, dtype=np.float32)
        self.dim_type = dim_type.upper()
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_dimension_mesh(self.p1, self.p2, self.dim_pt)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "dimension"]) + 1
            name = self.custom_name or f"Dim_{self.dim_type}_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                v1 = cpp_core.Vec3(float(self.p1[0]), float(self.p1[1]), float(self.p1[2]))
                v2 = cpp_core.Vec3(float(self.p2[0]), float(self.p2[1]), float(self.p2[2]))
                vd = cpp_core.Vec3(float(self.dim_pt[0]), float(self.dim_pt[1]), float(self.dim_pt[2]))
                if self.dim_type == "ALIGNED":
                    cpp_obj = cpp_core.AcDbAlignedDimension(v1, v2, vd)
                elif self.dim_type in ("ROTATED", "LINEAR"):
                    cpp_obj = cpp_core.AcDbRotatedDimension(v1, v2, vd, 0.0)
                elif self.dim_type == "RADIAL":
                    cpp_obj = cpp_core.AcDbRadialDimension(v1, v2, 15.0)
                elif self.dim_type == "DIAMETRIC":
                    cpp_obj = cpp_core.AcDbDiametricDimension(v1, v2, 15.0)
                elif self.dim_type == "ANGULAR":
                    cpp_obj = cpp_core.AcDb3PointAngularDimension(v1, v2, vd, vd)
                elif self.dim_type == "ARC":
                    cpp_obj = cpp_core.AcDbArcDimension(v1, v2, vd, vd)
                else:
                    cpp_obj = cpp_core.AcDbAlignedDimension(v1, v2, vd)

            measured_val = float(np.linalg.norm(self.p2 - self.p1))
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Dimension",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "dim_type": self.dim_type,
                    "p1": tuple(float(x) for x in self.p1),
                    "p2": tuple(float(x) for x in self.p2),
                    "dim_pt": tuple(float(x) for x in self.dim_pt),
                    "measured_value": measured_val,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateLeaderCommand(CADCommand):
    """AutoCAD LEADER Command: Annotation pointer line with arrowhead."""

    def __init__(self, doc: CADDocument,
                 vertices: list[tuple[float, float, float] | np.ndarray],
                 arrow_size: float = 3.0, name: str = ""):
        super().__init__(doc, "Create Leader")
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.arrow_size = float(arrow_size)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_leader_mesh(self.vertices, self.arrow_size)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "leader"]) + 1
            name = self.custom_name or f"Leader_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.vertices]
                cpp_obj = cpp_core.AcDbLeader(cpp_pts, self.arrow_size)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Leader",
                mesh=mesh,
                position=self.vertices[0].copy() if self.vertices else np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "vertices": [tuple(float(x) for x in p) for p in self.vertices],
                    "arrow_size": self.arrow_size,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateMLeaderCommand(CADCommand):
    """AutoCAD MLEADER / MLD Command: Multileader object combining leader line and text."""

    def __init__(self, doc: CADDocument,
                 vertices: list[tuple[float, float, float] | np.ndarray],
                 content: str = "Multileader Note",
                 arrow_size: float = 3.0, name: str = ""):
        super().__init__(doc, f"Create MLeader '{content[:12]}'")
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.content = str(content)
        self.arrow_size = float(arrow_size)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_leader_mesh(self.vertices, self.arrow_size)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "mleader"]) + 1
            name = self.custom_name or f"MLeader_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.vertices]
                cpp_obj = cpp_core.AcDbMLeader(cpp_pts, self.content)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="MLeader",
                mesh=mesh,
                position=self.vertices[0].copy() if self.vertices else np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "content": self.content,
                    "vertices": [tuple(float(x) for x in p) for p in self.vertices],
                    "arrow_size": self.arrow_size,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateToleranceCommand(CADCommand):
    """AutoCAD TOLERANCE / TOL / FCF Command: Geometric Dimensioning & Tolerancing (GD&T) Feature Control Frame."""

    def __init__(self, doc: CADDocument,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 fcf_text: str = "[ // | 0.02 | A | B ]",
                 height: float = 3.5, name: str = ""):
        super().__init__(doc, "Create Tolerance (FCF)")
        self.position = np.array(position, dtype=np.float32)
        self.fcf_text = str(fcf_text)
        self.height = float(height)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            w = len(self.fcf_text) * self.height * 0.8
            h = self.height * 1.5
            pts = np.array([
                [0.0, 0.0, 0.0],
                [w, 0.0, 0.0],
                [w, h, 0.0],
                [0.0, h, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "tolerance"]) + 1
            name = self.custom_name or f"FCF_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbFcf(
                    self.fcf_text,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    cpp_core.Vec3(1.0, 0.0, 0.0),
                    self.height
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Tolerance",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "fcf_text": self.fcf_text,
                    "height": self.height,
                    "width": w,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 5: BLOCKS & REFERENCES (BLOCK, INSERT, MINSERT, ATTDEF)
# =============================================================================

class CreateBlockCommand(CADCommand):
    """AutoCAD BLOCK / B Command: Defines a named block definition from selected entities."""

    def __init__(self, doc: CADDocument,
                 block_name: str,
                 base_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 object_ids: Optional[list[int]] = None):
        super().__init__(doc, f"Create Block Definition '{block_name}'")
        self.block_name = str(block_name)
        self.base_point = np.array(base_point, dtype=np.float32)
        self.object_ids = list(object_ids or [])
        self.backup_objects: list[CADObject] = []

    def execute(self) -> bool:
        if not hasattr(self.doc, "blocks"):
            self.doc.blocks = {}

        objs = [self.doc.get_object(oid) for oid in self.object_ids]
        objs = [o for o in objs if o is not None]
        self.backup_objects = objs

        # Store block definition in doc.blocks
        self.doc.blocks[self.block_name] = {
            "name": self.block_name,
            "base_point": tuple(float(x) for x in self.base_point),
            "entities": [o.parameters for o in objs],
            "count": len(objs)
        }
        return True

    def undo(self):
        if hasattr(self.doc, "blocks") and self.block_name in self.doc.blocks:
            del self.doc.blocks[self.block_name]


class InsertBlockCommand(CADCommand):
    """AutoCAD INSERT / I Command: Inserts an instance of a block definition."""

    def __init__(self, doc: CADDocument,
                 block_name: str,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
                 rotation: float = 0.0, name: str = ""):
        super().__init__(doc, f"Insert Block '{block_name}'")
        self.block_name = str(block_name)
        self.position = np.array(position, dtype=np.float32)
        self.scale = tuple(float(x) for x in scale)
        self.rotation = float(rotation)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            # Build bounding visual indicator for the inserted block
            s = 15.0 * self.scale[0]
            pts = np.array([
                [-s, -s, 0.0], [s, -s, 0.0], [s, s, 0.0], [-s, s, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]],
                [pts[0], pts[2]], [pts[1], pts[3]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "insert"]) + 1
            name = self.custom_name or f"Insert_{self.block_name}_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbBlockReference(
                    self.block_name,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    cpp_core.Vec3(float(self.scale[0]), float(self.scale[1]), float(self.scale[2])),
                    self.rotation
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Insert",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "block_name": self.block_name,
                    "scale": self.scale,
                    "rotation": self.rotation,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateMInsertBlockCommand(CADCommand):
    """AutoCAD MINSERT Command: Inserts multiple block references in a rectangular grid pattern."""

    def __init__(self, doc: CADDocument,
                 block_name: str,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 rows: int = 2, cols: int = 2,
                 row_spacing: float = 20.0, col_spacing: float = 20.0,
                 name: str = ""):
        super().__init__(doc, f"MInsert Block '{block_name}' ({rows}x{cols})")
        self.block_name = str(block_name)
        self.position = np.array(position, dtype=np.float32)
        self.rows = int(rows)
        self.cols = int(cols)
        self.row_spacing = float(row_spacing)
        self.col_spacing = float(col_spacing)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            # Build grid wireframe mesh
            w = (self.cols - 1) * self.col_spacing + 10.0
            h = (self.rows - 1) * self.row_spacing + 10.0
            pts = np.array([
                [0.0, 0.0, 0.0], [w, 0.0, 0.0], [w, h, 0.0], [0.0, h, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "minsert"]) + 1
            name = self.custom_name or f"MInsert_{self.block_name}_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbMInsertBlock(
                    self.block_name,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.rows, self.cols, self.row_spacing, self.col_spacing
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="MInsert",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "block_name": self.block_name,
                    "rows": self.rows,
                    "cols": self.cols,
                    "row_spacing": self.row_spacing,
                    "col_spacing": self.col_spacing,
                    "total_items": self.rows * self.cols,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateAttributeDefCommand(CADCommand):
    """AutoCAD ATTDEF Command: Defines an attribute template with tag, prompt, and default value."""

    def __init__(self, doc: CADDocument,
                 tag: str = "TAG1", prompt: str = "Enter Attribute Value",
                 default_val: str = "DEFAULT",
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 height: float = 2.5, name: str = ""):
        super().__init__(doc, f"Create AttributeDef '{tag}'")
        self.tag = str(tag)
        self.prompt = str(prompt)
        self.default_val = str(default_val)
        self.position = np.array(position, dtype=np.float32)
        self.height = float(height)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            w = len(self.tag) * self.height * 0.8
            h = self.height
            pts = np.array([
                [0.0, 0.0, 0.0], [w, 0.0, 0.0], [w, h, 0.0], [0.0, h, 0.0]
            ], dtype=np.float32)
            edges = np.array([
                [pts[0], pts[1]], [pts[1], pts[2]],
                [pts[2], pts[3]], [pts[3], pts[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "attdef"]) + 1
            name = self.custom_name or f"AttDef_{self.tag}_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbAttributeDefinition(
                    self.tag, self.prompt, self.default_val,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.height
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="AttDef",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "tag": self.tag,
                    "prompt": self.prompt,
                    "default_value": self.default_val,
                    "height": self.height,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 6: VIEW, IMAGE & UNDERLAYS (VIEWPORT, CAMERA, IMAGE, UNDERLAYS)
# =============================================================================

class CreateViewportCommand(CADCommand):
    """AutoCAD MVIEW / VIEWPORT Command: Paper Space layout viewport boundary entity."""

    def __init__(self, doc: CADDocument,
                 center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 width: float = 120.0, height: float = 80.0, name: str = ""):
        super().__init__(doc, "Create Viewport")
        self.center = np.array(center, dtype=np.float32)
        self.width = float(width)
        self.height = float(height)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_viewport_entity_mesh(self.center, self.width, self.height)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "viewport"]) + 1
            name = self.custom_name or f"Viewport_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbViewport(
                    cpp_core.Vec3(float(self.center[0]), float(self.center[1]), float(self.center[2])),
                    self.width, self.height
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Viewport",
                mesh=mesh,
                position=self.center.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "width": self.width,
                    "height": self.height,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateCameraCommand(CADCommand):
    """AutoCAD CAMERA Command: 3D perspective camera entity with location and target."""

    def __init__(self, doc: CADDocument,
                 position: tuple[float, float, float] = (100.0, 100.0, 100.0),
                 target: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 lens_length: float = 50.0, name: str = ""):
        super().__init__(doc, "Create Camera")
        self.position = np.array(position, dtype=np.float32)
        self.target = np.array(target, dtype=np.float32)
        self.lens_length = float(lens_length)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            # Wireframe camera frustum representation
            p = self.position
            t = self.target
            dir_v = t - p
            dist = np.linalg.norm(dir_v)
            dir_norm = dir_v / (dist if dist > 1e-6 else 1.0)
            
            # Simple frustum cone/pyramid indicator
            mesh = create_pyramid_mesh(4, 10.0, 20.0)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "camera"]) + 1
            name = self.custom_name or f"Camera_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.9, 0.7, 0.2, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbCamera(
                    cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])),
                    cpp_core.Vec3(float(t[0]), float(t[1]), float(t[2])),
                    self.lens_length
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Camera",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "position": tuple(float(x) for x in self.position),
                    "target": tuple(float(x) for x in self.target),
                    "lens_length": self.lens_length,
                    "distance": float(dist),
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class AttachImageCommand(CADCommand):
    """AutoCAD IMAGEATTACH / IMAGE Command: Attaches a raster image entity."""

    def __init__(self, doc: CADDocument,
                 filepath: str,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 width: float = 100.0, height: float = 100.0, name: str = ""):
        super().__init__(doc, f"Attach Image '{filepath}'")
        self.filepath = str(filepath)
        self.position = np.array(position, dtype=np.float32)
        self.width = float(width)
        self.height = float(height)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_image_mesh(self.position, (self.width, 0.0, 0.0), (0.0, self.height, 0.0))
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "image"]) + 1
            name = self.custom_name or f"Image_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbRasterImage(
                    self.filepath,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    cpp_core.Vec3(self.width, 0.0, 0.0),
                    cpp_core.Vec3(0.0, self.height, 0.0)
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Image",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "filepath": self.filepath,
                    "width": self.width,
                    "height": self.height,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class AttachUnderlayCommand(CADCommand):
    """AutoCAD PDFATTACH / DWFATTACH / DGNATTACH Command: Attaches external vector underlay."""

    def __init__(self, doc: CADDocument,
                 underlay_type: str = "PDF",
                 filepath: str = "document.pdf",
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 scale: float = 1.0, name: str = ""):
        super().__init__(doc, f"Attach {underlay_type} Underlay")
        self.underlay_type = underlay_type.upper()
        self.filepath = str(filepath)
        self.position = np.array(position, dtype=np.float32)
        self.scale = float(scale)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            w = 210.0 * self.scale
            h = 297.0 * self.scale # A4 sheet default
            mesh = create_rectangle_mesh(w, h)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "underlay"]) + 1
            name = self.custom_name or f"{self.underlay_type}_Underlay_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.8, 0.8, 0.8, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                pos_v = cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2]))
                if self.underlay_type == "PDF":
                    cpp_obj = cpp_core.AcDbPdfReference(self.filepath, pos_v)
                elif self.underlay_type == "DWF":
                    cpp_obj = cpp_core.AcDbDwfReference(self.filepath, pos_v)
                elif self.underlay_type == "DGN":
                    cpp_obj = cpp_core.AcDbDgnReference(self.filepath, pos_v)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Underlay",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "underlay_type": self.underlay_type,
                    "filepath": self.filepath,
                    "scale": self.scale,
                    "width": w,
                    "height": h,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# =============================================================================
# GROUP 7: SPECIALIZED ENTITIES (TABLE, LIGHT)
# =============================================================================

class CreateTableCommand(CADCommand):
    """AutoCAD TABLE Command: Grid database table entity with rows and columns."""

    def __init__(self, doc: CADDocument,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 num_rows: int = 4, num_cols: int = 4,
                 row_height: float = 8.0, col_width: float = 25.0, name: str = ""):
        super().__init__(doc, f"Create Table ({num_rows}x{num_cols})")
        self.position = np.array(position, dtype=np.float32)
        self.num_rows = int(num_rows)
        self.num_cols = int(num_cols)
        self.row_height = float(row_height)
        self.col_width = float(col_width)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            total_w = self.num_cols * self.col_width
            total_h = self.num_rows * self.row_height

            edges = []
            # Horizontal lines
            for r in range(self.num_rows + 1):
                y = -r * self.row_height
                edges.append([[0.0, y, 0.0], [total_w, y, 0.0]])
            # Vertical lines
            for c in range(self.num_cols + 1):
                x = c * self.col_width
                edges.append([[x, 0.0, 0.0], [x, -total_h, 0.0]])

            edges_arr = np.array(edges, dtype=np.float32)
            pts = edges_arr.reshape(-1, 3)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges_arr)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "table"]) + 1
            name = self.custom_name or f"Table_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbTable(
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.num_rows, self.num_cols, self.row_height, self.col_width
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Table",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "rows": self.num_rows,
                    "cols": self.num_cols,
                    "row_height": self.row_height,
                    "col_width": self.col_width,
                    "total_width": total_w,
                    "total_height": total_h,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateLightCommand(CADCommand):
    """AutoCAD LIGHT Command: Lighting source entity (Point, Spot, Distant)."""

    def __init__(self, doc: CADDocument,
                 light_type: str = "Point",
                 position: tuple[float, float, float] = (0.0, 0.0, 50.0),
                 intensity: float = 1000.0,
                 color: tuple[float, float, float, float] = (1.0, 1.0, 0.8, 1.0),
                 name: str = ""):
        super().__init__(doc, f"Create Light ({light_type})")
        self.light_type = light_type
        self.position = np.array(position, dtype=np.float32)
        self.intensity = float(intensity)
        self.light_color = tuple(float(x) for x in color)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            # Wireframe sun / starburst icon
            r = 5.0
            edges = [
                [[-r, 0, 0], [r, 0, 0]],
                [[0, -r, 0], [0, r, 0]],
                [[0, 0, -r], [0, 0, r]],
                [[-r * 0.7, -r * 0.7, 0], [r * 0.7, r * 0.7, 0]],
                [[-r * 0.7, r * 0.7, 0], [r * 0.7, -r * 0.7, 0]]
            ]
            edges_arr = np.array(edges, dtype=np.float32)
            pts = edges_arr.reshape(-1, 3)
            mesh = MeshData(vertices=pts, normals=np.zeros_like(pts), edges=edges_arr)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "light"]) + 1
            name = self.custom_name or f"Light_{self.light_type}_{count}"
            layer = getattr(self.doc, "current_layer", "0")

            cpp_obj = None
            if CPP_CORE_AVAILABLE:
                cpp_obj = cpp_core.AcDbLight(
                    self.light_type,
                    cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2])),
                    self.intensity
                )

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Light",
                mesh=mesh,
                position=self.position.copy(),
                color=self.light_color,
                layer=layer,
                parameters={
                    "light_type": self.light_type,
                    "intensity": self.intensity,
                    "light_color": self.light_color,
                    "cpp_entity": cpp_obj
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
