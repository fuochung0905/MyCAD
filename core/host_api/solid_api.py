# -*- coding: utf-8 -*-
"""
AutoCAD-compatible Solid3d & ISolidFactory implementation backed by OpenCASCADE (OCP).
Supports in-memory solid lifecycle (create, transform, boolean unite/subtract/intersect,
clone, slice, section, interference check, mass properties) and tessellation to MyCAD MeshData.
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from OCP.gp import gp_Pnt, gp_Dir, gp_Ax1, gp_Ax2, gp_Ax3, gp_Vec, gp_Trsf, gp_Pln
from OCP.TopoDS import TopoDS_Shape, TopoDS_Compound, TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_SOLID, TopAbs_VERTEX
from OCP.BRep import BRep_Tool
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakeSphere,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakePrism,
    BRepPrimAPI_MakeRevol,
)
from OCP.BRepAlgoAPI import (
    BRepAlgoAPI_Fuse,
    BRepAlgoAPI_Cut,
    BRepAlgoAPI_Common,
    BRepAlgoAPI_Section,
)
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_Transform,
    BRepBuilderAPI_Sewing,
    BRepBuilderAPI_MakeSolid,
    BRepBuilderAPI_Copy,
)
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopLoc import TopLoc_Location
from OCP.GC import GC_MakeCircle, GC_MakeArcOfCircle
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Line, GeomAbs_Circle
from OCP.ShapeFix import ShapeFix_Face

from core.domain.geometry import MeshData


def _matrix4_to_trsf(m: List[float]) -> gp_Trsf:
    """Converts a 16-element row-major 4x4 matrix (AutoCAD Matrix3d.ToArray() convention) to gp_Trsf."""
    trsf = gp_Trsf()
    # gp_Trsf.SetValues takes 3x4: (a11, a12, a13, a14, a21, a22, a23, a24, a31, a32, a33, a34)
    trsf.SetValues(
        float(m[0]), float(m[1]), float(m[2]), float(m[3]),
        float(m[4]), float(m[5]), float(m[6]), float(m[7]),
        float(m[8]), float(m[9]), float(m[10]), float(m[11]),
    )
    return trsf


def _is_shape_empty(shape: Optional[TopoDS_Shape]) -> bool:
    if shape is None or shape.IsNull():
        return True
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    return not exp.More()


def _build_wire_from_loop(loop: Dict[str, Any]) -> Tuple[Any, gp_Pln]:
    """Builds an OCCT TopoDS_Wire and gp_Pln from a Cad.Host.ProfileLoop dict."""
    origin = loop.get("PlaneOrigin", [0.0, 0.0, 0.0])
    x_axis = loop.get("PlaneXAxis", [1.0, 0.0, 0.0])
    normal = loop.get("PlaneNormal", [0.0, 0.0, 1.0])

    p0 = gp_Pnt(float(origin[0]), float(origin[1]), float(origin[2]))
    vz = gp_Dir(float(normal[0]), float(normal[1]), float(normal[2]))
    vx = gp_Dir(float(x_axis[0]), float(x_axis[1]), float(x_axis[2]))
    vy = vz.Crossed(vx)
    ax3 = gp_Ax3(p0, vz, vx)
    pln = gp_Pln(ax3)

    def ocs_to_wcs(u: float, v: float) -> gp_Pnt:
        return gp_Pnt(
            p0.X() + u * vx.X() + v * vy.X(),
            p0.Y() + u * vx.Y() + v * vy.Y(),
            p0.Z() + u * vx.Z() + v * vy.Z(),
        )

    is_circle = bool(loop.get("IsCircle", False))
    if is_circle:
        cc = loop.get("CircleCenter", [0.0, 0.0])
        r = float(loop.get("CircleRadius", 1.0))
        center_3d = ocs_to_wcs(float(cc[0]), float(cc[1]))
        circ = GC_MakeCircle(gp_Ax2(center_3d, vz, vx), r).Value()
        edge = BRepBuilderAPI_MakeEdge(circ).Edge()
        wire = BRepBuilderAPI_MakeWire(edge).Wire()
        return wire, pln

    verts = loop.get("Vertices", [])
    n = len(verts)
    if n < 2:
        raise ValueError("ProfileLoop requires at least 2 vertices.")

    wb = BRepBuilderAPI_MakeWire()
    for i in range(n):
        v1 = verts[i]
        v2 = verts[(i + 1) % n]
        x1, y1, bulge = float(v1["X"]), float(v1["Y"]), float(v1.get("Bulge", 0.0))
        x2, y2 = float(v2["X"]), float(v2["Y"])
        p1 = ocs_to_wcs(x1, y1)
        p2 = ocs_to_wcs(x2, y2)
        if p1.Distance(p2) < 1e-9:
            continue
        if abs(bulge) < 1e-9:
            edge = BRepBuilderAPI_MakeEdge(p1, p2).Edge()
        else:
            # Bulge = tan(sweep/4); midpoint on arc
            dx, dy = x2 - x1, y2 - y1
            chord = math.hypot(dx, dy)
            sagitta = bulge * chord * 0.5
            mx = (x1 + x2) * 0.5 + sagitta * (dy / chord)
            my = (y1 + y2) * 0.5 - sagitta * (dx / chord)
            # Note: standard AutoCAD bulge > 0 is CCW, so midpoint is offset to the right of chord->p2?
            # Actually for CCW (bulge > 0): perpendicular right is (+dy, -dx)
            pm = ocs_to_wcs(mx, my)
            arc = GC_MakeArcOfCircle(p1, pm, p2).Value()
            edge = BRepBuilderAPI_MakeEdge(arc).Edge()
        wb.Add(edge)

    return wb.Wire(), pln


def shape_to_mesh_data(shape: TopoDS_Shape, deflection: float = 0.05) -> MeshData:
    """Tessellates an OCCT TopoDS_Shape into MyCAD's MeshData (vertices, faces, edges)."""
    if _is_shape_empty(shape):
        return MeshData(
            vertices=np.zeros((0, 3), dtype=np.float32),
            normals=np.zeros((0, 3), dtype=np.float32),
            triangles=np.zeros((0, 3), dtype=np.uint32),
            edges=np.zeros((0, 2, 3), dtype=np.float32),
        )

    BRepMesh_IncrementalMesh(shape, deflection, False, 0.5, True)

    all_verts: List[List[float]] = []
    all_faces: List[List[int]] = []
    vert_offset = 0

    face_exp = TopExp_Explorer(shape, TopAbs_FACE)
    while face_exp.More():
        face = TopoDS.Face(face_exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            nb_nodes = tri.NbNodes()
            for i in range(1, nb_nodes + 1):
                pt = tri.Node(i).Transformed(trsf)
                all_verts.append([pt.X(), pt.Y(), pt.Z()])

            nb_tris = tri.NbTriangles()
            is_rev = (face.Orientation() == 1)  # TopAbs_REVERSED
            for i in range(1, nb_tris + 1):
                t = tri.Triangle(i)
                n1, n2, n3 = t.Get()
                idx1 = vert_offset + (n1 - 1)
                idx2 = vert_offset + (n2 - 1)
                idx3 = vert_offset + (n3 - 1)
                if is_rev:
                    all_faces.append([idx1, idx3, idx2])
                else:
                    all_faces.append([idx1, idx2, idx3])
            vert_offset += nb_nodes
        face_exp.Next()

    # Extract wireframe edges
    all_edges: List[List[List[float]]] = []
    edge_exp = TopExp_Explorer(shape, TopAbs_EDGE)
    while edge_exp.More():
        edge = TopoDS.Edge(edge_exp.Current())
        try:
            adaptor = BRepAdaptor_Curve(edge)
            p_start = adaptor.Value(adaptor.FirstParameter())
            p_end = adaptor.Value(adaptor.LastParameter())
            all_edges.append([
                [p_start.X(), p_start.Y(), p_start.Z()],
                [p_end.X(), p_end.Y(), p_end.Z()],
            ])
        except Exception:
            pass
        edge_exp.Next()

    verts_np = np.array(all_verts, dtype=np.float32) if all_verts else np.zeros((0, 3), dtype=np.float32)
    norms_np = np.zeros_like(verts_np)
    faces_np = np.array(all_faces, dtype=np.uint32) if all_faces else np.zeros((0, 3), dtype=np.uint32)
    edges_np = np.array(all_edges, dtype=np.float32) if all_edges else np.zeros((0, 2, 3), dtype=np.float32)
    return MeshData(vertices=verts_np, normals=norms_np, triangles=faces_np, edges=edges_np)


@dataclass
class SolidHandleRecord:
    solid_id: str
    shape: Optional[TopoDS_Shape]
    in_drawing: bool = False
    entity_id: int = 0


class SolidApiService:
    """
    Manages in-memory and drawing-backed OCCT 3D solids matching Cad.Host.ISolidFactory & ICadSolid.
    """

    def __init__(self) -> None:
        self._solids: Dict[str, SolidHandleRecord] = {}

    def _register(self, shape: Optional[TopoDS_Shape], in_drawing: bool = False, entity_id: int = 0) -> str:
        sid = uuid.uuid4().hex
        self._solids[sid] = SolidHandleRecord(solid_id=sid, shape=shape, in_drawing=in_drawing, entity_id=entity_id)
        return sid

    def get_record(self, solid_id: str) -> SolidHandleRecord:
        rec = self._solids.get(solid_id)
        if rec is None:
            raise KeyError(f"Solid '{solid_id}' not found or already disposed.")
        return rec

    def dispose_solid(self, solid_id: str) -> None:
        rec = self._solids.pop(solid_id, None)
        if rec is not None and not rec.in_drawing:
            rec.shape = None

    # ---- Factory methods (AutoCAD Solid3d equivalents) ----

    def create_box(self, length_x: float, width_y: float, height_z: float) -> str:
        """Creates a box centered at origin, matching AutoCAD Solid3d.CreateBox."""
        hx, hy, hz = float(length_x) * 0.5, float(width_y) * 0.5, float(height_z) * 0.5
        p1 = gp_Pnt(-hx, -hy, -hz)
        p2 = gp_Pnt(hx, hy, hz)
        shape = BRepPrimAPI_MakeBox(p1, p2).Shape()
        return self._register(shape)

    def create_frustum(self, height: float, bottom_radius: float, top_radius: float) -> str:
        """Creates a frustum/cylinder centered at origin along Z axis, matching AutoCAD Solid3d.CreateFrustum."""
        h = float(height)
        r1 = float(bottom_radius)
        r2 = float(top_radius)
        ax = gp_Ax2(gp_Pnt(0, 0, -h * 0.5), gp_Dir(0, 0, 1))
        if abs(r1 - r2) < 1e-9:
            shape = BRepPrimAPI_MakeCylinder(ax, r1, h).Shape()
        else:
            shape = BRepPrimAPI_MakeCone(ax, r1, r2, h).Shape()
        return self._register(shape)

    def create_cylinder(self, radius: float, height: float) -> str:
        return self.create_frustum(height, radius, radius)

    def create_sphere(self, radius: float) -> str:
        shape = BRepPrimAPI_MakeSphere(gp_Pnt(0, 0, 0), float(radius)).Shape()
        return self._register(shape)

    def _make_face_with_holes(self, loops: List[Dict[str, Any]]):
        outer_wire, pln = _build_wire_from_loop(loops[0])
        face = BRepBuilderAPI_MakeFace(pln, outer_wire, True).Face()
        if len(loops) > 1:
            face_maker = BRepBuilderAPI_MakeFace(pln, outer_wire, True)
            for hole_loop in loops[1:]:
                hole_wire, _ = _build_wire_from_loop(hole_loop)
                face_maker.Add(TopoDS.Wire(hole_wire.Reversed()))
            fixer = ShapeFix_Face(face_maker.Face())
            fixer.FixOrientation()
            fixer.Perform()
            face = fixer.Face()
        return face, pln

    def create_extruded(self, loops: List[Dict[str, Any]], height: float, taper_angle: float = 0.0) -> str:
        if not loops:
            raise ValueError("CreateExtruded requires at least one loop.")
        face, pln = self._make_face_with_holes(loops)
        normal = pln.Axis().Direction()
        vec = gp_Vec(normal.X() * float(height), normal.Y() * float(height), normal.Z() * float(height))
        shape = BRepPrimAPI_MakePrism(face, vec).Shape()
        return self._register(shape)

    def create_revolved(self, loops: List[Dict[str, Any]], axis_point: List[float], axis_dir: List[float], angle: float) -> str:
        if not loops:
            raise ValueError("CreateRevolved requires at least one loop.")
        face, _ = self._make_face_with_holes(loops)
        ax = gp_Ax1(
            gp_Pnt(float(axis_point[0]), float(axis_point[1]), float(axis_point[2])),
            gp_Dir(float(axis_dir[0]), float(axis_dir[1]), float(axis_dir[2])),
        )
        shape = BRepPrimAPI_MakeRevol(face, ax, float(angle)).Shape()
        return self._register(shape)

    def create_from_mesh(self, vertices: List[List[float]], faces: List[List[int]], smooth: bool = False) -> Optional[str]:
        if not vertices or not faces:
            return None
        sew = BRepBuilderAPI_Sewing(1e-4)
        for tri in faces:
            if len(tri) < 3:
                continue
            pts = [gp_Pnt(float(vertices[idx][0]), float(vertices[idx][1]), float(vertices[idx][2])) for idx in tri[:3]]
            if pts[0].Distance(pts[1]) < 1e-7 or pts[1].Distance(pts[2]) < 1e-7 or pts[2].Distance(pts[0]) < 1e-7:
                continue
            wb = BRepBuilderAPI_MakeWire()
            wb.Add(BRepBuilderAPI_MakeEdge(pts[0], pts[1]).Edge())
            wb.Add(BRepBuilderAPI_MakeEdge(pts[1], pts[2]).Edge())
            wb.Add(BRepBuilderAPI_MakeEdge(pts[2], pts[0]).Edge())
            face = BRepBuilderAPI_MakeFace(wb.Wire()).Face()
            sew.Add(face)
        sew.Perform()
        sewed = sew.SewedShape()
        if _is_shape_empty(sewed):
            return None
        try:
            solid_maker = BRepBuilderAPI_MakeSolid()
            from OCP.TopAbs import TopAbs_SHELL
            shell_exp = TopExp_Explorer(sewed, TopAbs_SHELL)
            has_shell = False
            while shell_exp.More():
                solid_maker.Add(TopoDS.Shell(shell_exp.Current()))
                has_shell = True
                shell_exp.Next()
            if has_shell and solid_maker.IsDone():
                return self._register(solid_maker.Solid())
        except Exception:
            pass
        return self._register(sewed)

    # ---- Solid properties & operations ----

    def get_properties(self, solid_id: str) -> Dict[str, Any]:
        rec = self.get_record(solid_id)
        if _is_shape_empty(rec.shape):
            return {
                "IsEmpty": True,
                "Volume": 0.0,
                "Centroid": [0.0, 0.0, 0.0],
                "Bounds": {"Min": [0.0, 0.0, 0.0], "Max": [0.0, 0.0, 0.0]},
            }
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(rec.shape, props)
        vol = float(props.Mass())
        c = props.CentreOfMass()

        bbox = Bnd_Box()
        BRepBndLib.Add_s(rec.shape, bbox)
        cmin = bbox.CornerMin()
        cmax = bbox.CornerMax()
        xmin, ymin, zmin = cmin.X(), cmin.Y(), cmin.Z()
        xmax, ymax, zmax = cmax.X(), cmax.Y(), cmax.Z()
        return {
            "IsEmpty": False,
            "Volume": vol,
            "Centroid": [float(c.X()), float(c.Y()), float(c.Z())],
            "Bounds": {
                "Min": [float(xmin), float(ymin), float(zmin)],
                "Max": [float(xmax), float(ymax), float(zmax)],
            },
        }

    def transform(self, solid_id: str, matrix4: List[float]) -> None:
        rec = self.get_record(solid_id)
        if _is_shape_empty(rec.shape):
            return
        trsf = _matrix4_to_trsf(matrix4)
        rec.shape = BRepBuilderAPI_Transform(rec.shape, trsf, True).Shape()

    def _boolean(self, target_id: str, tool_id: str, op: str) -> None:
        target = self.get_record(target_id)
        tool = self.get_record(tool_id)
        if _is_shape_empty(target.shape) or _is_shape_empty(tool.shape):
            if op == "intersect":
                target.shape = None
            tool.shape = None
            return

        if op == "unite":
            algo = BRepAlgoAPI_Fuse(target.shape, tool.shape)
        elif op == "subtract":
            algo = BRepAlgoAPI_Cut(target.shape, tool.shape)
        elif op == "intersect":
            algo = BRepAlgoAPI_Common(target.shape, tool.shape)
        else:
            raise ValueError(f"Unknown boolean op: {op}")

        algo.Build()
        if algo.IsDone():
            res = algo.Shape()
            target.shape = None if _is_shape_empty(res) else res
        # AutoCAD BooleanOperations empties the tool solid
        tool.shape = None

    def unite(self, target_id: str, tool_id: str) -> None:
        self._boolean(target_id, tool_id, "unite")

    def subtract(self, target_id: str, tool_id: str) -> None:
        self._boolean(target_id, tool_id, "subtract")

    def intersect(self, target_id: str, tool_id: str) -> None:
        self._boolean(target_id, tool_id, "intersect")

    def clone(self, solid_id: str) -> str:
        rec = self.get_record(solid_id)
        if _is_shape_empty(rec.shape):
            return self._register(None)
        copied = BRepBuilderAPI_Copy(rec.shape).Shape()
        return self._register(copied)

    def slice_solid(self, solid_id: str, plane_origin: List[float], plane_normal: List[float], return_other_half: bool) -> Optional[str]:
        """Slices solid by plane; keeps positive normal side; optionally returns negative normal side."""
        rec = self.get_record(solid_id)
        if _is_shape_empty(rec.shape):
            return None

        ox, oy, oz = float(plane_origin[0]), float(plane_origin[1]), float(plane_origin[2])
        nx, ny, nz = float(plane_normal[0]), float(plane_normal[1]), float(plane_normal[2])
        norm = math.sqrt(nx * nx + ny * ny + nz * nz)
        if norm < 1e-12:
            raise ValueError("Plane normal cannot be zero.")
        nx, ny, nz = nx / norm, ny / norm, nz / norm

        # Construct large half-space boxes on +normal and -normal sides
        size = 1e4
        vz = gp_Dir(nx, ny, nz)
        vx = gp_Dir(0, 1, 0) if abs(nx) > 0.9 else gp_Dir(1, 0, 0)
        vy = vz.Crossed(vx)
        vx = vy.Crossed(vz)

        def make_half_box(sign: float) -> TopoDS_Shape:
            center_shift = sign * (size * 0.5)
            p_corner = gp_Pnt(
                ox + vz.X() * center_shift - vx.X() * (size * 0.5) - vy.X() * (size * 0.5) - vz.X() * (size * 0.5),
                oy + vz.Y() * center_shift - vx.Y() * (size * 0.5) - vy.Y() * (size * 0.5) - vz.Y() * (size * 0.5),
                oz + vz.Z() * center_shift - vx.Z() * (size * 0.5) - vy.Z() * (size * 0.5) - vz.Z() * (size * 0.5),
            )
            ax2 = gp_Ax2(p_corner, vz, vx)
            return BRepPrimAPI_MakeBox(ax2, size, size, size).Shape()

        pos_box = make_half_box(+1.0)
        other_id: Optional[str] = None
        if return_other_half:
            neg_box = make_half_box(-1.0)
            neg_cut = BRepAlgoAPI_Common(rec.shape, neg_box)
            neg_cut.Build()
            if neg_cut.IsDone() and not _is_shape_empty(neg_cut.Shape()):
                other_id = self._register(neg_cut.Shape())

        pos_cut = BRepAlgoAPI_Common(rec.shape, pos_box)
        pos_cut.Build()
        if pos_cut.IsDone():
            res = pos_cut.Shape()
            rec.shape = None if _is_shape_empty(res) else res

        return other_id

    def section_solid(self, solid_id: str, plane_origin: List[float], plane_normal: List[float]) -> Dict[str, Any]:
        """Computes planar section of solid: area and boundary edges."""
        rec = self.get_record(solid_id)
        if _is_shape_empty(rec.shape):
            return {"Area": 0.0, "Edges": []}

        pln = gp_Pln(
            gp_Pnt(float(plane_origin[0]), float(plane_origin[1]), float(plane_origin[2])),
            gp_Dir(float(plane_normal[0]), float(plane_normal[1]), float(plane_normal[2])),
        )
        pln_face = BRepBuilderAPI_MakeFace(pln, -1e4, 1e4, -1e4, 1e4).Face()
        common = BRepAlgoAPI_Common(rec.shape, pln_face)
        common.Build()

        area = 0.0
        edges_info: List[Dict[str, Any]] = []
        if common.IsDone() and not _is_shape_empty(common.Shape()):
            props = GProp_GProps()
            BRepGProp.SurfaceProperties_s(common.Shape(), props)
            area = float(props.Mass())

            edge_exp = TopExp_Explorer(common.Shape(), TopAbs_EDGE)
            while edge_exp.More():
                edge = TopoDS.Edge(edge_exp.Current())
                try:
                    adaptor = BRepAdaptor_Curve(edge)
                    p1 = adaptor.Value(adaptor.FirstParameter())
                    p2 = adaptor.Value(adaptor.LastParameter())
                    edges_info.append({
                        "Kind": "Line",
                        "StartPoint": [float(p1.X()), float(p1.Y()), float(p1.Z())],
                        "EndPoint": [float(p2.X()), float(p2.Y()), float(p2.Z())],
                        "Length": float(p1.Distance(p2)),
                        "IsCurve": True,
                    })
                except Exception:
                    pass
                edge_exp.Next()

        return {"Area": area, "Edges": edges_info}

    def check_interference(self, solid_id: str, other_id: str, create_common_solid: bool) -> Dict[str, Any]:
        rec1 = self.get_record(solid_id)
        rec2 = self.get_record(other_id)
        if _is_shape_empty(rec1.shape) or _is_shape_empty(rec2.shape):
            return {"Interferes": False, "CommonSolidId": None}

        common = BRepAlgoAPI_Common(rec1.shape, rec2.shape)
        common.Build()
        if not common.IsDone() or _is_shape_empty(common.Shape()):
            return {"Interferes": False, "CommonSolidId": None}

        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(common.Shape(), props)
        if props.Mass() <= 1e-9:
            return {"Interferes": False, "CommonSolidId": None}

        common_id = self._register(common.Shape()) if create_common_solid else None
        return {"Interferes": True, "CommonSolidId": common_id}
