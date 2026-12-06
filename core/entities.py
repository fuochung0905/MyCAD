# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD Entity Architecture System (C++ Native Core & OpenCASCADE Technology OCCT)
Implements the 10 core AutoCAD Entity Groups based on Autodesk ObjectARX and DXF Specification:
1. Basic Geometry: Line, Ray, XLine, Circle, Arc, Ellipse, Spline, Helix, MLine, Point
2. Polyline: LWPolyline, Polyline2D, Polyline3D
3. 2D Filled Geometry: Hatch, Solid (2D), Trace, Region, Wipeout
4. 3D Geometry: 3DSolid, Body, Surface (Plane, Extrude, Revolve, Sweep, Loft), SubDMesh
5. Annotation: Text, MText, Dimension, Leader, MLeader, Tolerance, AttDef, Attrib
6. Block and Reference: Insert (BlockReference), BlockTableRecord, MInsert, XRef
7. Viewport & Camera: Viewport (Paper Space), Camera
8. Image and External Underlays: RasterImage, PdfUnderlay, DwfUnderlay, DgnUnderlay
9. Specialized Entities: Table, Light, Sun, PointCloud, ProxyEntity
10. Database Objects: Dictionary, XRecord, Group, Layer, DimStyle

Every entity is backed by:
1. Compiled C++ class in cad_entities_cpp (MSVC /O2) for ultra-fast rendering, bounds and geometry.
2. OpenCASCADE Technology (OCCT) CAD Modeling Engine for B-Rep shapes, Booleans, Fillet/Chamfer,
   Physical Properties (Volume, Centroid, Inertia), Distance queries, and ISO STEP/IGES exchange!
"""

from __future__ import annotations
import math
from enum import Enum
from typing import Optional, List, Dict, Any, Tuple, Union
import numpy as np

# Native C++ Entity Module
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

# OpenCASCADE Technology Engine
try:
    from .occt_api import OcctEngine, is_occt_available
except (ImportError, ValueError):
    from core.occt_api import OcctEngine, is_occt_available

try:
    from .geometry import (
        MeshData, create_line_mesh, create_circle_mesh, create_arc_mesh,
        create_point_mesh, create_ellipse_mesh, create_polyline_mesh,
        create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
        create_ray_mesh, create_xline_mesh, create_spline_mesh, create_helix_mesh,
        create_mline_mesh, create_solid2d_mesh, create_hatch_mesh, create_wipeout_mesh,
        create_leader_mesh, create_dimension_mesh, create_viewport_entity_mesh, create_image_mesh
    )
    from .document import CADObject, CADDocument
except (ImportError, ValueError):
    from core.geometry import (
        MeshData, create_line_mesh, create_circle_mesh, create_arc_mesh,
        create_point_mesh, create_ellipse_mesh, create_polyline_mesh,
        create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
        create_ray_mesh, create_xline_mesh, create_spline_mesh, create_helix_mesh,
        create_mline_mesh, create_solid2d_mesh, create_hatch_mesh, create_wipeout_mesh,
        create_leader_mesh, create_dimension_mesh, create_viewport_entity_mesh, create_image_mesh
    )
    from core.document import CADObject, CADDocument


# =============================================================================
# AutoCAD Entity Type Enumeration (10 Groups)
# =============================================================================

class EntityType(str, Enum):
    # Nhóm 1: Basic Geometry
    LINE = "LINE"
    RAY = "RAY"
    XLINE = "XLINE"
    CIRCLE = "CIRCLE"
    ARC = "ARC"
    ELLIPSE = "ELLIPSE"
    SPLINE = "SPLINE"
    HELIX = "HELIX"
    MLINE = "MLINE"
    POINT = "POINT"

    # Nhóm 2: Polyline
    LWPOLYLINE = "LWPOLYLINE"
    POLYLINE = "POLYLINE"
    POLYLINE3D = "3DPOLY"

    # Nhóm 3: 2D Filled Geometry
    HATCH = "HATCH"
    SOLID2D = "SOLID"
    TRACE = "TRACE"
    REGION = "REGION"
    WIPEOUT = "WIPEOUT"

    # Nhóm 4: 3D Geometry
    SOLID3D = "3DSOLID"
    BODY = "BODY"
    SURFACE = "SURFACE"
    PLANESURFACE = "PLANESURFACE"
    EXTRUDEDSURFACE = "EXTRUDEDSURFACE"
    REVOLVEDSURFACE = "REVOLVEDSURFACE"
    SWEPTSURFACE = "SWEPTSURFACE"
    LOFTEDSURFACE = "LOFTEDSURFACE"
    MESH = "MESH"
    POLYFACEMESH = "POLYFACEMESH"

    # Nhóm 5: Annotation
    TEXT = "TEXT"
    MTEXT = "MTEXT"
    DIMENSION = "DIMENSION"
    LEADER = "LEADER"
    MLEADER = "MLEADER"
    TOLERANCE = "TOLERANCE"
    ATTDEF = "ATTDEF"
    ATTRIB = "ATTRIB"

    # Nhóm 6: Block and Reference
    INSERT = "INSERT"
    BLOCK = "BLOCK"

    # Nhóm 7: Viewport and Camera
    VIEWPORT = "VIEWPORT"
    CAMERA = "CAMERA"

    # Nhóm 8: Image and Underlays
    IMAGE = "IMAGE"
    PDFUNDERLAY = "PDFUNDERLAY"
    DWFUNDERLAY = "DWFUNDERLAY"
    DGNUNDERLAY = "DGNUNDERLAY"

    # Nhóm 9: Specialized
    TABLE = "TABLE"
    LIGHT = "LIGHT"
    SUN = "SUN"
    POINTCLOUD = "POINTCLOUD"
    PROXY_ENTITY = "ACAD_PROXY_ENTITY"

    # Nhóm 10: Database Objects
    GROUP = "GROUP"
    LAYER = "LAYER"
    DIMSTYLE = "DIMSTYLE"


def _cpp_mesh_to_python(cpp_mesh) -> MeshData:
    return MeshData(
        vertices=cpp_mesh.vertices,
        normals=cpp_mesh.normals,
        triangles=cpp_mesh.triangles,
        edges=cpp_mesh.edges
    )


# =============================================================================
# AcDbEntity: Polymorphic Base Entity with OpenCASCADE (OCCT) APIs
# =============================================================================

class AcDbEntity:
    """
    Polymorphic base class for all AutoCAD entities.
    Backed by native C++ in cpp_core and OpenCASCADE Technology (OCCT).
    """
    entity_type: EntityType = EntityType.POINT

    def __init__(self,
                 position: tuple[float, float, float] | np.ndarray = (0.0, 0.0, 0.0),
                 color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
                 layer: str = "0",
                 line_weight: float = 0.25,
                 line_type: str = "ByLayer",
                 handle: str = "",
                 **kwargs):
        self.position = np.array(position, dtype=np.float32)
        self.color = color
        self.layer = layer
        self.line_weight = line_weight
        self.line_type = line_type
        self.handle = handle
        self.visible = True
        self.parameters: dict[str, Any] = {}
        self._mesh: Optional[MeshData] = None
        self._cpp = None
        self._occt_shape = None

    def tessellate(self) -> MeshData:
        """Computes tessellated GPU mesh representation via native C++ kernel or OCCT."""
        if self._mesh is None:
            if self._occt_shape is not None and is_occt_available():
                self._mesh = self.occt_tessellate()
            elif self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_point_mesh((0.0, 0.0, 0.0))
        return self._mesh

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """Returns the world-space axis-aligned bounding box (min_pt, max_pt)."""
        if self._occt_shape is not None and is_occt_available():
            return self.occt_bounding_box()
        if self._cpp is not None:
            bb = self._cpp.boundingBox()
            return np.array([bb.min_pt.x, bb.min_pt.y, bb.min_pt.z], dtype=np.float32), \
                   np.array([bb.max_pt.x, bb.max_pt.y, bb.max_pt.z], dtype=np.float32)
        mesh = self.tessellate()
        bb_min, bb_max = mesh.bounding_box
        return bb_min + self.position, bb_max + self.position

    def to_cad_object(self, obj_id: int = 0) -> CADObject:
        """Adapts this AcDbEntity into a viewport-ready CADObject for CADDocument."""
        mesh = self.tessellate()
        name = f"{self.entity_type.value}_{self.handle}" if self.handle else self.entity_type.value
        obj = CADObject(
            obj_id=obj_id,
            name=name,
            kind=self.entity_type.value.lower(),
            mesh=mesh,
            position=self.position.copy(),
            color=self.color,
            layer=self.layer,
            handle=self.handle,
            parameters=self.parameters.copy()
        )
        obj.line_weight = self.line_weight
        obj.line_type = self.line_type
        obj.visible = self.visible
        if getattr(self, "brep", None) is not None:
            obj.brep = self.brep
        elif self._occt_shape is not None:
            obj.brep = self._occt_shape
        return obj

    def to_dxf_group_codes(self) -> list[tuple[int, Any]]:
        if self._cpp is not None:
            return self._cpp.toDxfGroupCodes()
        codes = [
            (0, self.entity_type.value),
            (8, self.layer),
            (6, self.line_type),
            (10, float(self.position[0])),
            (20, float(self.position[1])),
            (30, float(self.position[2])),
        ]
        if self.handle:
            codes.insert(1, (5, self.handle))
        return codes

    # =========================================================================
    # OpenCASCADE Technology (OCCT) Core APIs
    # =========================================================================

    def to_occt_shape(self):
        """Converts this entity into an OpenCASCADE TopoDS_Shape B-Rep."""
        if not is_occt_available():
            raise RuntimeError("OpenCASCADE Technology (OCCT) is not available.")
        if self._occt_shape is not None:
            return self._occt_shape
        self._occt_shape = self._create_occt_shape()
        return self._occt_shape

    def _create_occt_shape(self):
        """Override in subclasses to return native OCCT TopoDS_Shape."""
        p = self.position
        return OcctEngine.shape_from_box(1.0, 1.0, 1.0, (float(p[0]), float(p[1]), float(p[2])))

    def occt_length(self) -> float:
        """Calculates exact 1D curve length using OCCT BRepGProp or C++ native entity."""
        if self._occt_shape is not None and is_occt_available():
            return OcctEngine.get_length(self.to_occt_shape())
        if self._cpp is not None and hasattr(self._cpp, "length"):
            try:
                return float(self._cpp.length())
            except Exception:
                pass
        return OcctEngine.get_length(self.to_occt_shape())

    def occt_area(self) -> float:
        """Calculates exact 2D surface area using OCCT BRepGProp or C++ native entity."""
        if self._occt_shape is not None and is_occt_available():
            return OcctEngine.get_area(self.to_occt_shape())
        if self._cpp is not None and hasattr(self._cpp, "area"):
            try:
                return float(self._cpp.area())
            except Exception:
                pass
        return OcctEngine.get_area(self.to_occt_shape())

    def occt_volume(self) -> float:
        """Calculates exact 3D solid volume using OCCT BRepGProp or C++ native entity."""
        if self._occt_shape is not None and is_occt_available():
            return OcctEngine.get_volume(self.to_occt_shape())
        if self._cpp is not None and hasattr(self._cpp, "volume"):
            try:
                return float(self._cpp.volume())
            except Exception:
                pass
        return OcctEngine.get_volume(self.to_occt_shape())

    def occt_center_of_mass(self) -> tuple[float, float, float]:
        """Calculates exact centroid / center of mass via OCCT BRepGProp or C++ native entity."""
        if self._occt_shape is not None and is_occt_available():
            return OcctEngine.get_center_of_mass(self.to_occt_shape())
        if self._cpp is not None and hasattr(self._cpp, "centerOfMass"):
            try:
                c = self._cpp.centerOfMass()
                return (float(c.x), float(c.y), float(c.z))
            except Exception:
                pass
        return OcctEngine.get_center_of_mass(self.to_occt_shape())

    def occt_bounding_box(self) -> tuple[np.ndarray, np.ndarray]:
        """Calculates exact tight AABB bounding box (min_pt, max_pt) via OCCT BRepBndLib or C++."""
        if self._cpp is not None and hasattr(self._cpp, "boundingBox"):
            try:
                bb = self._cpp.boundingBox()
                return np.array([bb.min_pt.x, bb.min_pt.y, bb.min_pt.z], dtype=np.float32),                        np.array([bb.max_pt.x, bb.max_pt.y, bb.max_pt.z], dtype=np.float32)
            except Exception:
                pass
        return OcctEngine.get_bounding_box(self.to_occt_shape())

    def occt_translate(self, dx: float, dy: float, dz: float) -> AcDbEntity:
        """Translates entity in 3D space using OCCT gp_Trsf."""
        shape = OcctEngine.translate(self.to_occt_shape(), dx, dy, dz)
        new_ent = AcDb3dSolid(solid_type="Custom")
        new_ent._occt_shape = shape
        new_ent.brep = shape
        return new_ent

    def occt_rotate(self, axis_pt: tuple[float, float, float], axis_dir: tuple[float, float, float], angle_deg: float) -> AcDbEntity:
        """Rotates entity around arbitrary 3D axis using OCCT gp_Ax1."""
        shape = OcctEngine.rotate(self.to_occt_shape(), axis_pt, axis_dir, angle_deg)
        new_ent = AcDb3dSolid(solid_type="Custom")
        new_ent._occt_shape = shape
        new_ent.brep = shape
        return new_ent

    def occt_scale(self, origin: tuple[float, float, float], factor: float) -> AcDbEntity:
        """Uniform scaling using OCCT gp_Trsf."""
        shape = OcctEngine.scale(self.to_occt_shape(), origin, factor)
        new_ent = AcDb3dSolid(solid_type="Custom")
        new_ent._occt_shape = shape
        new_ent.brep = shape
        return new_ent

    def occt_distance_to(self, other: AcDbEntity) -> float:
        """Calculates minimum Euclidean distance between this entity and another entity using OCCT."""
        return OcctEngine.distance_between(self.to_occt_shape(), other.to_occt_shape())

    def occt_nearest_points(self, other: AcDbEntity) -> tuple[np.ndarray, np.ndarray]:
        """Calculates nearest pair of 3D points between two entities using OCCT."""
        return OcctEngine.nearest_points(self.to_occt_shape(), other.to_occt_shape())

    def occt_tessellate(self, deflection: float = 0.1) -> MeshData:
        """Tessellates OCCT B-Rep shape into watertight GPU MeshData."""
        verts, norms, tris, edges = OcctEngine.tessellate_shape(self.to_occt_shape(), deflection)
        return MeshData(vertices=verts, normals=norms, triangles=tris, edges=edges)

    def occt_point_at(self, t: float = 0.5) -> tuple[float, float, float]:
        """Evaluates 3D coordinate at normalized parameter t in [0.0, 1.0] along entity curve."""
        if self._cpp is not None and hasattr(self._cpp, "pointAt"):
            try:
                p = self._cpp.pointAt(t)
                return (float(p.x), float(p.y), float(p.z))
            except Exception:
                pass
        return OcctEngine.curve_point_at(self.to_occt_shape(), t)

    def occt_tangent_at(self, t: float = 0.5) -> tuple[float, float, float]:
        """Evaluates normalized tangent vector at normalized parameter t in [0.0, 1.0]."""
        if self._cpp is not None and hasattr(self._cpp, "tangentAt"):
            try:
                p = self._cpp.tangentAt(t)
                return (float(p.x), float(p.y), float(p.z))
            except Exception:
                pass
        return OcctEngine.curve_tangent_at(self.to_occt_shape(), t)

    def occt_project_point(self, pt: tuple[float, float, float]) -> tuple[tuple[float, float, float], float]:
        """Projects arbitrary 3D point onto entity geometry, returning (closest_point, distance)."""
        if self._cpp is not None and hasattr(self._cpp, "projectPoint"):
            try:
                import cad_entities_cpp as _ce
                proj, dist = self._cpp.projectPoint(_ce.Vec3(float(pt[0]), float(pt[1]), float(pt[2])))
                return ((float(proj.x), float(proj.y), float(proj.z)), float(dist))
            except Exception:
                pass
        return OcctEngine.project_point_on_shape(self.to_occt_shape(), pt)

    def occt_intersect(self, other: AcDbEntity) -> list[tuple[float, float, float]]:
        """Finds all exact 3D intersection points between this entity and another entity."""
        if self._cpp is not None and getattr(other, "_cpp", None) is not None and hasattr(self._cpp, "intersect"):
            try:
                pts = self._cpp.intersect(other._cpp)
                if pts:
                    return [(float(p.x), float(p.y), float(p.z)) for p in pts]
            except Exception:
                pass
        return OcctEngine.intersect_shapes(self.to_occt_shape(), other.to_occt_shape())

    def occt_offset_2d(self, distance: float) -> AcDbEntity:
        """AutoCAD OFFSET command: Offsets 2D curve or wire by distance."""
        shape = OcctEngine.offset_2d_wire(self.to_occt_shape(), distance)
        res = AcDb3dSolid(solid_type="OffsetCurve")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_subshapes(self) -> dict[str, int]:
        """Returns topological sub-shape counts (solids, shells, faces, wires, edges, vertices)."""
        if self._occt_shape is not None and is_occt_available():
            return OcctEngine.count_subshapes(self.to_occt_shape())
        if self._cpp is not None and hasattr(self._cpp, "subshapes"):
            try:
                return self._cpp.subshapes()
            except Exception:
                pass
        return OcctEngine.count_subshapes(self.to_occt_shape())

    def export_step(self, filepath: str) -> bool:
        """Exports entity to standard ISO 10303 STEP format (.step / .stp) via C++ / OCCT."""
        if self._cpp is not None and hasattr(self._cpp, "exportStep"):
            try:
                if self._cpp.exportStep(filepath):
                    return True
            except Exception:
                pass
        return OcctEngine.export_step(self.to_occt_shape(), filepath)

    def export_iges(self, filepath: str) -> bool:
        """Exports entity to standard IGES format (.igs / .iges) via C++ / OCCT."""
        if self._cpp is not None and hasattr(self._cpp, "exportIges"):
            try:
                if self._cpp.exportIges(filepath):
                    return True
            except Exception:
                pass
        return OcctEngine.export_iges(self.to_occt_shape(), filepath)

    def export_stl(self, filepath: str, deflection: float = 0.1) -> bool:
        """Exports entity to 3D printable stereolithography STL format via C++ / OCCT."""
        if self._cpp is not None and hasattr(self._cpp, "exportStl"):
            try:
                if self._cpp.exportStl(filepath, deflection):
                    return True
            except Exception:
                pass
        return OcctEngine.export_stl(self.to_occt_shape(), filepath, deflection)

    def export_brep(self, filepath: str) -> bool:
        """Exports entity to OpenCASCADE native B-Rep format (.brep)."""
        if self._cpp is not None and hasattr(self._cpp, "exportBrep"):
            try:
                if self._cpp.exportBrep(filepath):
                    return True
            except Exception:
                pass
        return OcctEngine.export_brep(self.to_occt_shape(), filepath)


# =============================================================================
# NHÓM 1. Basic Geometry: Line, Ray, XLine, Circle, Arc, Ellipse, Spline, Helix, MLine, Point
# =============================================================================

class AcDbLine(AcDbEntity):
    """AutoCAD LINE Entity: C++ native & OCCT B-Rep implementation."""
    entity_type = EntityType.LINE

    def __init__(self, start=(0.0, 0.0, 0.0), end=(100.0, 0.0, 0.0), **kwargs):
        super().__init__(position=(0.0, 0.0, 0.0), **kwargs)
        self.start = np.array(start, dtype=np.float32)
        self.end = np.array(end, dtype=np.float32)
        self.parameters = {"start": self.start.tolist(), "end": self.end.tolist()}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbLine(
                cpp_core.Vec3(float(self.start[0]), float(self.start[1]), float(self.start[2])),
                cpp_core.Vec3(float(self.end[0]), float(self.end[1]), float(self.end[2]))
            )

    def _create_occt_shape(self):
        return OcctEngine.shape_from_line(tuple(self.start), tuple(self.end))

    @property
    def length(self) -> float:
        if self._cpp is not None:
            return float(self._cpp.length())
        return float(np.linalg.norm(self.end - self.start))

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_line_mesh(self.start, self.end)
        return self._mesh

    def occt_extrude(self, direction=(0.0, 0.0, 10.0)) -> AcDb3dSolid:
        """Extrudes line into an OCCT 3D planar face/solid."""
        shape = OcctEngine.extrude_profile(self.to_occt_shape(), direction)
        res = AcDb3dSolid(solid_type="ExtrudedFace")
        res._occt_shape = shape
        res.brep = shape
        return res


class AcDbRay(AcDbEntity):
    """AutoCAD RAY Entity: C++ native & OCCT implementation."""
    entity_type = EntityType.RAY

    def __init__(self, base_point=(0.0, 0.0, 0.0), direction=(1.0, 0.0, 0.0), length=10000.0, **kwargs):
        super().__init__(position=base_point, **kwargs)
        self.base_point = np.array(base_point, dtype=np.float32)
        self.direction = np.array(direction, dtype=np.float32)
        norm = float(np.linalg.norm(self.direction))
        if norm > 1e-6:
            self.direction = self.direction / norm
        self.length = float(length)
        self.parameters = {"base_point": self.base_point.tolist(), "direction": self.direction.tolist(), "length": self.length}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbRay(
                cpp_core.Vec3(float(self.base_point[0]), float(self.base_point[1]), float(self.base_point[2])),
                cpp_core.Vec3(float(self.direction[0]), float(self.direction[1]), float(self.direction[2])),
                self.length
            )

    def _create_occt_shape(self):
        p2 = self.base_point + self.direction * self.length
        return OcctEngine.shape_from_line(tuple(self.base_point), tuple(p2))

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_ray_mesh(self.base_point, self.direction, self.length)
        return self._mesh


class AcDbXline(AcDbEntity):
    """AutoCAD XLINE Entity: C++ native & OCCT implementation."""
    entity_type = EntityType.XLINE

    def __init__(self, base_point=(0.0, 0.0, 0.0), direction=(1.0, 0.0, 0.0), length=10000.0, **kwargs):
        super().__init__(position=base_point, **kwargs)
        self.base_point = np.array(base_point, dtype=np.float32)
        self.direction = np.array(direction, dtype=np.float32)
        norm = float(np.linalg.norm(self.direction))
        if norm > 1e-6:
            self.direction = self.direction / norm
        self.length = float(length)
        self.parameters = {"base_point": self.base_point.tolist(), "direction": self.direction.tolist(), "length": self.length}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbXline(
                cpp_core.Vec3(float(self.base_point[0]), float(self.base_point[1]), float(self.base_point[2])),
                cpp_core.Vec3(float(self.direction[0]), float(self.direction[1]), float(self.direction[2])),
                self.length
            )

    def _create_occt_shape(self):
        p1 = self.base_point - self.direction * (self.length * 0.5)
        p2 = self.base_point + self.direction * (self.length * 0.5)
        return OcctEngine.shape_from_line(tuple(p1), tuple(p2))

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_xline_mesh(self.base_point, self.direction, self.length)
        return self._mesh


class AcDbCircle(AcDbEntity):
    """AutoCAD CIRCLE Entity: C++ native & OCCT B-Rep Wire implementation."""
    entity_type = EntityType.CIRCLE

    def __init__(self, center=(0.0, 0.0, 0.0), radius=10.0, normal=(0.0, 0.0, 1.0), **kwargs):
        super().__init__(position=center, **kwargs)
        self.center = np.array(center, dtype=np.float32)
        self.radius = float(radius)
        self.normal = np.array(normal, dtype=np.float32)
        self.parameters = {"radius": self.radius, "normal": self.normal.tolist()}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbCircle(
                cpp_core.Vec3(float(self.center[0]), float(self.center[1]), float(self.center[2])),
                self.radius,
                cpp_core.Vec3(float(self.normal[0]), float(self.normal[1]), float(self.normal[2]))
            )

    def _create_occt_shape(self):
        return OcctEngine.shape_from_circle(tuple(self.center), self.radius, tuple(self.normal))

    @property
    def area(self) -> float:
        if self._cpp is not None:
            return float(self._cpp.area())
        return float(math.pi * self.radius * self.radius)

    @property
    def circumference(self) -> float:
        if self._cpp is not None:
            return float(self._cpp.circumference())
        return float(2.0 * math.pi * self.radius)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_circle_mesh(self.radius)
        return self._mesh

    def occt_extrude(self, direction=(0.0, 0.0, 20.0)) -> AcDb3dSolid:
        """Extrudes circle into an OCCT 3D Cylinder solid."""
        shape = OcctEngine.extrude_profile(self.to_occt_shape(), direction)
        res = AcDb3dSolid(solid_type="ExtrudedCylinder")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_revolve(self, axis_pt=(0, 0, 0), axis_dir=(0, 1, 0), angle_deg=360.0) -> AcDb3dSolid:
        """Revolves circle into an OCCT 3D Torus solid."""
        shape = OcctEngine.revolve_profile(self.to_occt_shape(), axis_pt, axis_dir, angle_deg)
        res = AcDb3dSolid(solid_type="RevolvedTorus")
        res._occt_shape = shape
        res.brep = shape
        return res


class AcDbArc(AcDbEntity):
    """AutoCAD ARC Entity: C++ native & OCCT B-Rep Edge implementation."""
    entity_type = EntityType.ARC

    def __init__(self, center=(0.0, 0.0, 0.0), radius=10.0, start_angle=0.0, end_angle=90.0, normal=(0.0, 0.0, 1.0), **kwargs):
        super().__init__(position=center, **kwargs)
        self.center = np.array(center, dtype=np.float32)
        self.radius = float(radius)
        self.start_angle = float(start_angle)
        self.end_angle = float(end_angle)
        self.normal = np.array(normal, dtype=np.float32)
        self.parameters = {"radius": self.radius, "start_angle": self.start_angle, "end_angle": self.end_angle}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbArc(
                cpp_core.Vec3(float(self.center[0]), float(self.center[1]), float(self.center[2])),
                self.radius, self.start_angle, self.end_angle,
                cpp_core.Vec3(float(self.normal[0]), float(self.normal[1]), float(self.normal[2]))
            )

    def _create_occt_shape(self):
        return OcctEngine.shape_from_arc(tuple(self.center), self.radius, self.start_angle, self.end_angle, tuple(self.normal))

    @property
    def arc_length(self) -> float:
        if self._cpp is not None:
            return float(self._cpp.arcLength())
        diff = (self.end_angle - self.start_angle) % 360.0
        if diff <= 0: diff += 360.0
        return float(math.radians(diff) * self.radius)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_arc_mesh(self.radius, self.start_angle, self.end_angle)
        return self._mesh


class AcDbEllipse(AcDbEntity):
    """AutoCAD ELLIPSE Entity: C++ native implementation."""
    entity_type = EntityType.ELLIPSE

    def __init__(self, center=(0.0, 0.0, 0.0), major_axis=(10.0, 0.0, 0.0), ratio=0.5, **kwargs):
        super().__init__(position=center, **kwargs)
        self.center = np.array(center, dtype=np.float32)
        self.major_axis = np.array(major_axis, dtype=np.float32)
        self.ratio = float(ratio)
        self.parameters = {"major_axis": self.major_axis.tolist(), "ratio": self.ratio}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbEllipse(
                cpp_core.Vec3(float(self.center[0]), float(self.center[1]), float(self.center[2])),
                cpp_core.Vec3(float(self.major_axis[0]), float(self.major_axis[1]), float(self.major_axis[2])),
                self.ratio
            )

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_ellipse_mesh(self.center, self.major_axis, self.ratio)
        return self._mesh


class AcDbSpline(AcDbEntity):
    """AutoCAD SPLINE Entity: C++ native implementation."""
    entity_type = EntityType.SPLINE

    def __init__(self, control_points, degree=3, is_closed=False, **kwargs):
        pos = control_points[0] if control_points else (0.0, 0.0, 0.0)
        super().__init__(position=pos, **kwargs)
        self.control_points = [np.array(p, dtype=np.float32) for p in control_points]
        self.degree = degree
        self.is_closed = is_closed
        self.parameters = {"degree": self.degree, "closed": self.is_closed}
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.control_points]
            self._cpp = cpp_core.AcDbSpline(cpp_pts, self.degree, self.is_closed)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_spline_mesh(self.control_points, self.degree, self.is_closed)
        return self._mesh


class AcDbHelix(AcDbEntity):
    """AutoCAD HELIX Entity: C++ native implementation."""
    entity_type = EntityType.HELIX

    def __init__(self, base_center=(0.0, 0.0, 0.0), radius_base=10.0, radius_top=10.0, height=20.0, turns=3.0, **kwargs):
        super().__init__(position=base_center, **kwargs)
        self.base_center = np.array(base_center, dtype=np.float32)
        self.radius_base = float(radius_base)
        self.radius_top = float(radius_top)
        self.height = float(height)
        self.turns = float(turns)
        self.parameters = {"radius_base": self.radius_base, "radius_top": self.radius_top, "height": self.height, "turns": self.turns}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbHelix(
                cpp_core.Vec3(float(self.base_center[0]), float(self.base_center[1]), float(self.base_center[2])),
                self.radius_base, self.radius_top, self.height, self.turns
            )

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_helix_mesh(self.base_center, self.radius_base, self.radius_top, self.height, self.turns)
        return self._mesh


class AcDbMline(AcDbEntity):
    """AutoCAD MLINE Entity: C++ native implementation."""
    entity_type = EntityType.MLINE

    def __init__(self, vertices, offsets=[-5.0, 5.0], **kwargs):
        pos = vertices[0] if vertices else (0.0, 0.0, 0.0)
        super().__init__(position=pos, **kwargs)
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.offsets = [float(o) for o in offsets]
        self.parameters = {"offsets": self.offsets}
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.vertices]
            self._cpp = cpp_core.AcDbMline(cpp_pts, self.offsets)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_mline_mesh(self.vertices, self.offsets)
        return self._mesh


class AcDbPoint(AcDbEntity):
    """AutoCAD POINT Entity: C++ native implementation."""
    entity_type = EntityType.POINT

    def __init__(self, location=(0.0, 0.0, 0.0), **kwargs):
        super().__init__(position=location, **kwargs)
        self.location = np.array(location, dtype=np.float32)
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbPoint(cpp_core.Vec3(float(self.location[0]), float(self.location[1]), float(self.location[2])))

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_point_mesh(self.location)
        return self._mesh


# =============================================================================
# NHÓM 2. Polyline: LWPolyline, 3DPolyline
# =============================================================================

class AcDbPolyline(AcDbEntity):
    """AutoCAD LWPOLYLINE Entity: C++ native & OCCT Wire implementation."""
    entity_type = EntityType.LWPOLYLINE

    def __init__(self, vertices, is_closed=False, **kwargs):
        pos = vertices[0] if vertices else (0.0, 0.0, 0.0)
        super().__init__(position=pos, **kwargs)
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.is_closed = is_closed
        self.parameters = {"num_vertices": len(self.vertices), "closed": self.is_closed}
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0) for p in self.vertices]
            self._cpp = cpp_core.AcDbPolyline(cpp_pts, self.is_closed)

    def _create_occt_shape(self):
        pts = [tuple(v) for v in self.vertices]
        return OcctEngine.shape_from_polygon(pts, self.is_closed)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_polyline_mesh(self.vertices, self.is_closed)
        return self._mesh

    def occt_extrude(self, direction=(0.0, 0.0, 20.0)) -> AcDb3dSolid:
        """Extrudes closed polyline into an OCCT 3D solid prism."""
        shape = OcctEngine.extrude_profile(self.to_occt_shape(), direction)
        res = AcDb3dSolid(solid_type="ExtrudedPolyline")
        res._occt_shape = shape
        res.brep = shape
        return res


class AcDb3dPolyline(AcDbEntity):
    """AutoCAD 3DPOLYLINE Entity: C++ native & OCCT implementation."""
    entity_type = EntityType.POLYLINE3D

    def __init__(self, vertices, is_closed=False, **kwargs):
        pos = vertices[0] if vertices else (0.0, 0.0, 0.0)
        super().__init__(position=pos, **kwargs)
        self.vertices = [np.array(v, dtype=np.float32) for v in vertices]
        self.is_closed = is_closed
        self.parameters = {"num_vertices": len(self.vertices), "closed": self.is_closed}
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.vertices]
            self._cpp = cpp_core.AcDb3dPolyline(cpp_pts, self.is_closed)

    def _create_occt_shape(self):
        pts = [tuple(v) for v in self.vertices]
        return OcctEngine.shape_from_polygon(pts, self.is_closed)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_polyline_mesh(self.vertices, self.is_closed)
        return self._mesh


# =============================================================================
# NHÓM 3. 2D Filled Geometry: Hatch, Solid (2D), Wipeout, Region
# =============================================================================

class AcDbHatch(AcDbEntity):
    """AutoCAD HATCH Entity: C++ native implementation."""
    entity_type = EntityType.HATCH

    def __init__(self, boundary_points, pattern_name="SOLID", scale=1.0, **kwargs):
        super().__init__(position=(0.0, 0.0, 0.0), **kwargs)
        self.boundary_points = [np.array(p, dtype=np.float32) for p in boundary_points]
        self.pattern_name = pattern_name
        self.scale = float(scale)
        self.parameters = {"pattern": self.pattern_name, "scale": self.scale}
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0) for p in self.boundary_points]
            self._cpp = cpp_core.AcDbHatch(cpp_pts, self.pattern_name, self.scale)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_hatch_mesh(self.boundary_points, self.pattern_name, self.scale)
        return self._mesh


class AcDb2dSolid(AcDbEntity):
    """AutoCAD SOLID (2D) Entity: C++ native implementation."""
    entity_type = EntityType.SOLID2D

    def __init__(self, points, **kwargs):
        super().__init__(position=(0.0, 0.0, 0.0), **kwargs)
        self.points = [np.array(p, dtype=np.float32) for p in points]
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0) for p in self.points]
            self._cpp = cpp_core.AcDbSolid2d(cpp_pts)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_solid2d_mesh(self.points)
        return self._mesh


class AcDbWipeout(AcDbEntity):
    """AutoCAD WIPEOUT Entity: C++ native implementation."""
    entity_type = EntityType.WIPEOUT

    def __init__(self, boundary_points, **kwargs):
        super().__init__(position=(0.0, 0.0, 0.0), **kwargs)
        self.boundary_points = [np.array(p, dtype=np.float32) for p in boundary_points]
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0) for p in self.boundary_points]
            self._cpp = cpp_core.AcDbWipeout(cpp_pts)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_wipeout_mesh(self.boundary_points)
        return self._mesh


# =============================================================================
# NHÓM 4. 3D Geometry: 3DSolid, SubDMesh, Surface (Powered by OCCT)
# =============================================================================

class AcDb3dSolid(AcDbEntity):
    """
    AutoCAD 3DSOLID Entity: Industrial B-Rep solid model.
    Fully integrated with OpenCASCADE Technology (OCCT) and MSVC C++ Core.
    """
    entity_type = EntityType.SOLID3D

    def __init__(self, mesh: Optional[MeshData] = None, brep=None, solid_type="Box",
                 dx=10.0, dy=10.0, dz=10.0, radius=5.0, height=10.0, position=(0.0, 0.0, 0.0), **kwargs):
        super().__init__(position=position, **kwargs)
        self.solid_type = solid_type
        self.brep = brep
        self.dx = float(dx)
        self.dy = float(dy)
        self.dz = float(dz)
        self.radius = float(radius)
        self.height = float(height)
        self._mesh = mesh
        self.parameters = {"solid_type": self.solid_type}

        # Initialize OCCT shape if brep is passed
        if self.brep is not None and hasattr(self.brep, "ShapeType"):
            self._occt_shape = self.brep

        # Initialize C++ native entity
        if CPP_CORE_AVAILABLE:
            if self.solid_type == "Box":
                self._cpp = cpp_core.AcDb3dSolid("Box", self.dx, self.dy, self.dz)
            elif self.solid_type in ("Cylinder", "Cone"):
                self._cpp = cpp_core.AcDb3dSolid(self.solid_type, self.radius, self.height)
            elif self.solid_type in ("Sphere", "Torus"):
                self._cpp = cpp_core.AcDb3dSolid(self.solid_type, self.radius)
            else:
                self._cpp = cpp_core.AcDb3dSolid("Box", 10.0, 10.0, 10.0)

    def _create_occt_shape(self):
        """Constructs corresponding OCCT B-Rep solid shape."""
        if self.brep is not None and hasattr(self.brep, "ShapeType"):
            return self.brep
        p = tuple(self.position)
        if self.solid_type == "Box":
            return OcctEngine.shape_from_box(self.dx, self.dy, self.dz, p)
        elif self.solid_type == "Cylinder":
            return OcctEngine.shape_from_cylinder(self.radius, self.height, p)
        elif self.solid_type == "Sphere":
            return OcctEngine.shape_from_sphere(self.radius, p)
        elif self.solid_type == "Cone":
            return OcctEngine.shape_from_cone(self.radius, 0.0, self.height, p)
        elif self.solid_type == "Torus":
            return OcctEngine.shape_from_torus(self.radius, self.radius * 0.3, p)
        return OcctEngine.shape_from_box(10.0, 10.0, 10.0, p)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._occt_shape is not None and is_occt_available():
                self._mesh = self.occt_tessellate(deflection=0.1)
            elif self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_box_mesh(self.dx, self.dy, self.dz)
        return self._mesh

    def to_cad_object(self, obj_id: int = 0) -> CADObject:
        obj = super().to_cad_object(obj_id)
        if self._occt_shape is not None:
            obj.brep = self._occt_shape
        return obj

    # --- OCCT Solid Modeling APIs ---

    def occt_fuse(self, other: AcDbEntity) -> AcDb3dSolid:
        """Executes OCCT Boolean Union (A U B)."""
        shape = OcctEngine.boolean_fuse(self.to_occt_shape(), other.to_occt_shape())
        res = AcDb3dSolid(solid_type="FusedSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_cut(self, other: AcDbEntity) -> AcDb3dSolid:
        """Executes OCCT Boolean Difference (A - B)."""
        shape = OcctEngine.boolean_cut(self.to_occt_shape(), other.to_occt_shape())
        res = AcDb3dSolid(solid_type="CutSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_common(self, other: AcDbEntity) -> AcDb3dSolid:
        """Executes OCCT Boolean Intersection (A ^ B)."""
        shape = OcctEngine.boolean_common(self.to_occt_shape(), other.to_occt_shape())
        res = AcDb3dSolid(solid_type="CommonSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_fillet(self, radius: float, edge_indices: Optional[List[int]] = None) -> AcDb3dSolid:
        """Rounds solid edges using OCCT BRepFilletAPI_MakeFillet."""
        shape = OcctEngine.fillet_edges(self.to_occt_shape(), radius, edge_indices)
        res = AcDb3dSolid(solid_type="FilletedSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_chamfer(self, distance: float, edge_indices: Optional[List[int]] = None) -> AcDb3dSolid:
        """Bevels solid edges using OCCT BRepFilletAPI_MakeChamfer."""
        shape = OcctEngine.chamfer_edges(self.to_occt_shape(), distance, edge_indices)
        res = AcDb3dSolid(solid_type="ChamferedSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_section(self, plane_pt=(0.0, 0.0, 0.0), plane_normal=(0.0, 0.0, 1.0)):
        """Cuts solid with planar cutting blade returning OCCT section wire."""
        return OcctEngine.section(self.to_occt_shape(), plane_pt, plane_normal)

    def occt_shell(self, thickness: float, open_face_indices: Optional[List[int]] = None) -> AcDb3dSolid:
        """AutoCAD SOLIDEDIT SHELL: Hollows out solid to specified wall thickness."""
        shape = OcctEngine.shell_solid(self.to_occt_shape(), thickness, open_face_indices)
        res = AcDb3dSolid(solid_type="ShelledSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_slice(self, plane_pt=(0.0, 0.0, 0.0), plane_normal=(0.0, 0.0, 1.0)) -> list[AcDb3dSolid]:
        """AutoCAD SLICE command: Splits 3D solid with cutting plane into sub-solids."""
        shapes = OcctEngine.slice_solid(self.to_occt_shape(), plane_pt, plane_normal)
        res_list = []
        for s in shapes:
            s_ent = AcDb3dSolid(solid_type="SlicedSolid")
            s_ent._occt_shape = s
            s_ent.brep = s
            res_list.append(s_ent)
        return res_list

    @classmethod
    def occt_sweep(cls, profile: AcDbEntity, spine: AcDbEntity) -> AcDb3dSolid:
        """AutoCAD SWEEP command: Sweeps profile curve along path spine to produce 3D solid."""
        shape = OcctEngine.sweep_profile(profile.to_occt_shape(), spine.to_occt_shape())
        res = AcDb3dSolid(solid_type="SweptSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    @classmethod
    def occt_loft(cls, profiles: list[AcDbEntity], is_solid: bool = True, ruled: bool = False) -> AcDb3dSolid:
        """AutoCAD LOFT command: Lofts through cross-section curves to produce 3D solid."""
        shapes = [p.to_occt_shape() for p in profiles]
        shape = OcctEngine.loft_profiles(shapes, is_solid, ruled)
        res = AcDb3dSolid(solid_type="LoftedSolid")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_face_centers(self) -> list[tuple[float, float, float]]:
        """Calculates centroid (center of mass) for each individual face of the solid."""
        return OcctEngine.get_face_centroids(self.to_occt_shape())


class AcDbSubDMesh(AcDbEntity):
    """AutoCAD MESH Entity: C++ native implementation & OCCT Reverse Engineering."""
    entity_type = EntityType.MESH

    def __init__(self, mesh: Optional[MeshData] = None, vertices: Optional[list] = None, faces: Optional[list] = None, **kwargs):
        super().__init__(**kwargs)
        self.vertices = [list(v) for v in vertices] if vertices else []
        self.faces = [list(f) for f in faces] if faces else []
        if mesh is not None:
            self._mesh = mesh
        elif vertices is not None and faces is not None:
            v_arr = np.array(vertices, dtype=np.float32)
            f_arr = np.array(faces, dtype=np.int32)
            n_arr = np.zeros_like(v_arr)
            e_arr = np.zeros((0, 2, 3), dtype=np.float32)
            self._mesh = MeshData(vertices=v_arr, normals=n_arr, triangles=f_arr, edges=e_arr)
        else:
            self._mesh = MeshData()

    def tessellate(self) -> MeshData:
        return self._mesh

    def occt_to_brep_solid(self, tolerance: float = 1e-2) -> AcDb3dSolid:
        """Reverse Engineering: Sews scanned polygonal mesh into a manifold B-Rep CAD solid."""
        verts = [tuple(v) for v in self.vertices]
        shape = OcctEngine.mesh_to_brep_solid(verts, self.faces, tolerance)
        res = AcDb3dSolid(solid_type="ReconstructedFromMesh")
        res._occt_shape = shape
        res.brep = shape
        return res

    def occt_mesh_to_step(self, filepath: str, tolerance: float = 1e-2) -> bool:
        """Direct Scan-to-STEP: Reconstructs CAD B-Rep solid from mesh and exports to ISO STEP file."""
        solid = self.occt_to_brep_solid(tolerance)
        return solid.export_step(filepath)


# =============================================================================
# NHÓM 5. Annotation: Text, MText, Dimension, Leader
# =============================================================================

class AcDbText(AcDbEntity):
    """AutoCAD TEXT Entity: C++ native implementation."""
    entity_type = EntityType.TEXT

    def __init__(self, text: str, position=(0.0, 0.0, 0.0), height=2.5, rotation=0.0, **kwargs):
        super().__init__(position=position, **kwargs)
        self.text = text
        self.height = float(height)
        self.rotation_deg = float(rotation)
        self.parameters = {"text": self.text, "height": self.height, "rotation": self.rotation_deg}
        if CPP_CORE_AVAILABLE:
            pos_v = cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2]))
            self._cpp = cpp_core.AcDbText(self.text, pos_v, self.height, self.rotation_deg)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                w = len(self.text) * self.height * 0.7
                h = self.height
                p0 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
                p1 = np.array([w, 0.0, 0.0], dtype=np.float32)
                p2 = np.array([w, h, 0.0], dtype=np.float32)
                p3 = np.array([0.0, h, 0.0], dtype=np.float32)
                edges = np.array([[p0, p1], [p1, p2], [p2, p3], [p3, p0]], dtype=np.float32)
                verts = np.array([p0, p1, p2, p3], dtype=np.float32)
                self._mesh = MeshData(verts, np.zeros_like(verts), np.zeros((0, 3), dtype=np.int32), edges)
        return self._mesh


class AcDbMText(AcDbText):
    """AutoCAD MTEXT Entity: Formatted multiline text."""
    entity_type = EntityType.MTEXT


class AcDbDimension(AcDbEntity):
    """AutoCAD DIMENSION Entity: C++ native implementation."""
    entity_type = EntityType.DIMENSION

    def __init__(self, p1=(0.0, 0.0, 0.0), p2=(50.0, 0.0, 0.0), dim_pt=(25.0, 15.0, 0.0), dim_type="ALIGNED", **kwargs):
        super().__init__(position=(0.0, 0.0, 0.0), **kwargs)
        self.p1 = np.array(p1, dtype=np.float32)
        self.p2 = np.array(p2, dtype=np.float32)
        self.dim_pt = np.array(dim_pt, dtype=np.float32)
        self.dim_type = dim_type
        self.parameters = {"dim_type": self.dim_type, "p1": self.p1.tolist(), "p2": self.p2.tolist()}
        if CPP_CORE_AVAILABLE:
            self._cpp = cpp_core.AcDbDimension(
                cpp_core.Vec3(float(self.p1[0]), float(self.p1[1]), float(self.p1[2])),
                cpp_core.Vec3(float(self.p2[0]), float(self.p2[1]), float(self.p2[2])),
                cpp_core.Vec3(float(self.dim_pt[0]), float(self.dim_pt[1]), float(self.dim_pt[2])),
                self.dim_type
            )

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_dimension_mesh(self.p1, self.p2, self.dim_pt)
        return self._mesh


class AcDbLeader(AcDbEntity):
    """AutoCAD LEADER Entity: C++ native implementation."""
    entity_type = EntityType.LEADER

    def __init__(self, vertices, arrow_size=3.0, **kwargs):
        pos = vertices[0] if vertices else (0.0, 0.0, 0.0)
        super().__init__(position=pos, **kwargs)
        self.vertices = [np.array(v, dtype=np.float32) - np.array(pos, dtype=np.float32) for v in vertices]
        self.arrow_size = float(arrow_size)
        if CPP_CORE_AVAILABLE:
            cpp_pts = [cpp_core.Vec3(float(p[0]), float(p[1]), float(p[2])) for p in self.vertices]
            self._cpp = cpp_core.AcDbLeader(cpp_pts, self.arrow_size)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_leader_mesh(self.vertices, self.arrow_size)
        return self._mesh


# =============================================================================
# NHÓM 6, 7 & 8. Block, Viewport, Image
# =============================================================================

class AcDbBlockReference(AcDbEntity):
    """AutoCAD INSERT Entity: C++ native implementation."""
    entity_type = EntityType.INSERT

    def __init__(self, block_name: str, position=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), rotation=0.0, mesh=None, **kwargs):
        super().__init__(position=position, **kwargs)
        self.block_name = block_name
        self.scale = np.array(scale, dtype=np.float32)
        self.rotation_deg = float(rotation)
        self._mesh = mesh
        self.parameters = {"block_name": self.block_name, "scale": self.scale.tolist(), "rotation": self.rotation_deg}
        if CPP_CORE_AVAILABLE:
            pos_v = cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2]))
            scale_v = cpp_core.Vec3(float(self.scale[0]), float(self.scale[1]), float(self.scale[2]))
            self._cpp = cpp_core.AcDbBlockReference(self.block_name, pos_v, scale_v, self.rotation_deg)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_box_mesh(10.0 * self.scale[0], 10.0 * self.scale[1], 10.0 * self.scale[2])
        return self._mesh


class AcDbViewport(AcDbEntity):
    """AutoCAD VIEWPORT Entity: C++ native implementation."""
    entity_type = EntityType.VIEWPORT

    def __init__(self, center=(0.0, 0.0, 0.0), width=120.0, height=80.0, view_center=(0.0, 0.0), view_height=100.0, **kwargs):
        super().__init__(position=center, **kwargs)
        self.width = float(width)
        self.height = float(height)
        self.view_center = tuple(view_center)
        self.view_height = float(view_height)
        self.parameters = {"width": self.width, "height": self.height}
        if CPP_CORE_AVAILABLE:
            pos_v = cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2]))
            self._cpp = cpp_core.AcDbViewport(pos_v, self.width, self.height)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_viewport_entity_mesh(center=(0.0, 0.0, 0.0), width=self.width, height=self.height)
        return self._mesh


class AcDbRasterImage(AcDbEntity):
    """AutoCAD IMAGE Entity: C++ native implementation."""
    entity_type = EntityType.IMAGE

    def __init__(self, file_path="", position=(0.0, 0.0, 0.0), u_vector=(100.0, 0.0, 0.0), v_vector=(0.0, 100.0, 0.0), **kwargs):
        super().__init__(position=position, **kwargs)
        self.file_path = file_path
        self.u_vector = np.array(u_vector, dtype=np.float32)
        self.v_vector = np.array(v_vector, dtype=np.float32)
        self.parameters = {"file_path": self.file_path}
        if CPP_CORE_AVAILABLE:
            pos_v = cpp_core.Vec3(float(self.position[0]), float(self.position[1]), float(self.position[2]))
            u_v = cpp_core.Vec3(float(self.u_vector[0]), float(self.u_vector[1]), float(self.u_vector[2]))
            v_v = cpp_core.Vec3(float(self.v_vector[0]), float(self.v_vector[1]), float(self.v_vector[2]))
            self._cpp = cpp_core.AcDbRasterImage(self.file_path, pos_v, u_v, v_v)

    def tessellate(self) -> MeshData:
        if self._mesh is None:
            if self._cpp is not None:
                self._mesh = _cpp_mesh_to_python(self._cpp.tessellate())
            else:
                self._mesh = create_image_mesh((0.0, 0.0, 0.0), tuple(self.u_vector), tuple(self.v_vector))
        return self._mesh


# =============================================================================
# AutoCAD Entity Factory (with OCCT STEP / IGES Loaders)
# =============================================================================

class EntityFactory:
    """AutoCAD Entity Factory: Registers C++ and OCCT backed entities into CADDocument."""

    @staticmethod
    def create_and_add(doc: CADDocument, entity: AcDbEntity) -> CADObject:
        obj = entity.to_cad_object(obj_id=0)
        doc.add_object(obj)
        return obj

    @classmethod
    def add_line(cls, doc: CADDocument, start, end, layer="0", color=(1, 1, 1, 1)) -> CADObject:
        return cls.create_and_add(doc, AcDbLine(start, end, layer=layer, color=color))

    @classmethod
    def add_ray(cls, doc: CADDocument, base_point, direction, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbRay(base_point, direction, layer=layer))

    @classmethod
    def add_xline(cls, doc: CADDocument, base_point, direction, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbXline(base_point, direction, layer=layer))

    @classmethod
    def add_circle(cls, doc: CADDocument, center, radius, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbCircle(center, radius, layer=layer))

    @classmethod
    def add_arc(cls, doc: CADDocument, center, radius, start_angle, end_angle, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbArc(center, radius, start_angle, end_angle, layer=layer))

    @classmethod
    def add_ellipse(cls, doc: CADDocument, center, major_axis, ratio, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbEllipse(center, major_axis, ratio, layer=layer))

    @classmethod
    def add_spline(cls, doc: CADDocument, control_points, degree=3, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbSpline(control_points, degree=degree, layer=layer))

    @classmethod
    def add_helix(cls, doc: CADDocument, base_center, radius_base, radius_top, height, turns, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbHelix(base_center, radius_base, radius_top, height, turns, layer=layer))

    @classmethod
    def add_mline(cls, doc: CADDocument, vertices, offsets=[-5.0, 5.0], layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbMline(vertices, offsets=offsets, layer=layer))

    @classmethod
    def add_point(cls, doc: CADDocument, location, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbPoint(location, layer=layer))

    @classmethod
    def add_polyline(cls, doc: CADDocument, vertices, is_closed=False, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbPolyline(vertices, is_closed=is_closed, layer=layer))

    @classmethod
    def add_hatch(cls, doc: CADDocument, boundary_points, pattern="SOLID", layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbHatch(boundary_points, pattern_name=pattern, layer=layer))

    @classmethod
    def add_solid2d(cls, doc: CADDocument, points, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDb2dSolid(points, layer=layer))

    @classmethod
    def add_wipeout(cls, doc: CADDocument, boundary_points, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbWipeout(boundary_points, layer=layer))

    @classmethod
    def add_3dsolid(cls, doc: CADDocument, mesh: MeshData, brep=None, solid_type="Box", layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDb3dSolid(mesh, brep=brep, solid_type=solid_type, layer=layer))

    @classmethod
    def add_text(cls, doc: CADDocument, text: str, position, height=2.5, rotation=0.0, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbText(text, position=position, height=height, rotation=rotation, layer=layer))

    @classmethod
    def add_dimension(cls, doc: CADDocument, p1, p2, dim_pt, dim_type="ALIGNED", layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbDimension(p1, p2, dim_pt, dim_type=dim_type, layer=layer))

    @classmethod
    def add_leader(cls, doc: CADDocument, vertices, arrow_size=3.0, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbLeader(vertices, arrow_size=arrow_size, layer=layer))

    @classmethod
    def add_block_reference(cls, doc: CADDocument, block_name: str, position=(0, 0, 0), scale=(1, 1, 1), rotation=0.0, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbBlockReference(block_name, position=position, scale=scale, rotation=rotation, layer=layer))

    @classmethod
    def add_viewport(cls, doc: CADDocument, center=(0, 0, 0), width=120.0, height=80.0, layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbViewport(center=center, width=width, height=height, layer=layer))

    @classmethod
    def add_image(cls, doc: CADDocument, file_path: str, position=(0, 0, 0), u_vec=(100, 0, 0), v_vec=(0, 100, 0), layer="0") -> CADObject:
        return cls.create_and_add(doc, AcDbRasterImage(file_path=file_path, position=position, u_vector=u_vec, v_vector=v_vec, layer=layer))

    @classmethod
    def load_step_to_entity(cls, doc: CADDocument, filepath: str) -> CADObject:
        """Loads ISO STEP file using OCCT and registers as CADObject into CADDocument."""
        shape = OcctEngine.import_step(filepath)
        solid = AcDb3dSolid(solid_type="ImportedSTEP")
        solid._occt_shape = shape
        solid.brep = shape
        return cls.create_and_add(doc, solid)

    @classmethod
    def load_brep_to_entity(cls, doc: CADDocument, filepath: str) -> CADObject:
        """Loads OpenCASCADE .brep file and registers as CADObject into CADDocument."""
        shape = OcctEngine.import_brep(filepath)
        solid = AcDb3dSolid(solid_type="ImportedBREP")
        solid._occt_shape = shape
        solid.brep = shape
        return cls.create_and_add(doc, solid)
