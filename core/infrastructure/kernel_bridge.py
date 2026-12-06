# -*- coding: utf-8 -*-
"""
MyCAD Kernel Bridge: OCCT & OpenUSD B-Rep Integration Adapter
Provides the architecture and conversion bridge between Open CASCADE Technology (OCCT),
usd-brep (OpenUSD B-Rep schema / SMLib), and analytical geometry.
"""

from __future__ import annotations
import os
import sys
import math
from typing import Optional, Any, Tuple, List
import numpy as np

try:
    from core.geometry import (
        MeshData, create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh
    )
except (ImportError, ValueError):
    from ..core.geometry import (
        MeshData, create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh
    )


def brep_to_meshdata(brep: Any) -> Optional[MeshData]:
    """
    Tessellates a usd_brep B-Rep object into MyCAD MeshData with vertices, normals,
    triangles, and sharp boundary wireframe edges.
    """
    if brep is None:
        return None
    try:
        import usd_brep
        poly = usd_brep.tessellate(brep)
        arrs = poly.to_numpy_arrays()
        pts = arrs["points"].astype(np.float32)
        norms = arrs["normals"].astype(np.float32)
        faces = arrs["faces"]

        tris: list[list[int]] = []
        i = 0
        n = len(faces)
        while i < n:
            cnt = int(faces[i])
            i += 1
            if cnt == 3:
                tris.append([int(faces[i]), int(faces[i + 1]), int(faces[i + 2])])
            elif cnt == 4:
                tris.append([int(faces[i]), int(faces[i + 1]), int(faces[i + 2])])
                tris.append([int(faces[i]), int(faces[i + 2]), int(faces[i + 3])])
            elif cnt > 4:
                for k in range(1, cnt - 1):
                    tris.append([int(faces[i]), int(faces[i + k]), int(faces[i + k + 1])])
            i += cnt

        triangles = np.array(tris, dtype=np.int32) if tris else np.zeros((0, 3), dtype=np.int32)

        # Extract topological boundary edges
        edges: list[list[list[float]]] = []
        for edge in poly.get_edges():
            try:
                v0 = edge.get_start_vertex().get_point()
                v1 = edge.get_end_vertex().get_point()
                edges.append([list(v0), list(v1)])
            except Exception:
                continue

        edges_arr = np.array(edges, dtype=np.float32) if edges else np.zeros((0, 2, 3), dtype=np.float32)

        return MeshData(
            vertices=pts,
            normals=norms,
            triangles=triangles,
            edges=edges_arr
        )
    except Exception as e:
        print(f"[KernelBridge] usd-brep tessellation error: {e}")
        return None


def occt_to_meshdata(shape: Any, deflection: Optional[float] = None) -> Optional[MeshData]:
    """Tessellates an OpenCASCADE TopoDS_Shape into MyCAD MeshData."""
    if shape is None:
        return None
    try:
        from core.occt_api import OcctEngine
        verts, norms, tris, edges = OcctEngine.tessellate_shape(shape, deflection=deflection)
        return MeshData(
            vertices=verts,
            normals=norms,
            triangles=tris,
            edges=edges
        )
    except Exception as e:
        print(f"[KernelBridge] OCCT tessellation error: {e}")
        return None


def ensure_occt_shape(obj_or_shape: Any, mesh_fallback: Optional[MeshData] = None) -> Any:
    """Ensures input is a valid OpenCASCADE TopoDS_Shape with safe entity resolution."""
    if obj_or_shape is None:
        if mesh_fallback is not None and len(mesh_fallback.vertices) > 0 and len(mesh_fallback.triangles) > 0:
            try:
                from core.occt_api import OcctEngine
                return OcctEngine.mesh_to_brep_solid(mesh_fallback.vertices.tolist(), mesh_fallback.triangles.tolist())
            except Exception:
                pass
        return None

    # Already an OCCT TopoDS Shape
    if hasattr(obj_or_shape, "ShapeType") or "TopoDS" in type(obj_or_shape).__name__:
        return obj_or_shape

    # Has pre-built BRep shape
    if hasattr(obj_or_shape, "brep") and obj_or_shape.brep is not None:
        shape = ensure_occt_shape(obj_or_shape.brep)
        if shape is not None:
            return shape

    # Convert CADObject (Line, Circle, Arc, Polyline, Solid) to native OCCT shape
    try:
        from core.occt_api import OcctEngine, OCCT_AVAILABLE
        if OCCT_AVAILABLE:
            import OCP
            from OCP.gp import gp_Pnt, gp_Dir, gp_Ax2, gp_Circ
            from OCP.GC import GC_MakeSegment, GC_MakeCircle, GC_MakeArcOfCircle
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace

            kind = getattr(obj_or_shape, "kind", "").lower()
            mesh = getattr(obj_or_shape, "mesh", None) or mesh_fallback
            pos = getattr(obj_or_shape, "position", np.zeros(3))
            params = getattr(obj_or_shape, "parameters", {})

            # 1. Line entity
            if kind == "line" or (mesh is not None and len(mesh.vertices) == 2 and len(mesh.triangles) == 0):
                p1_coords = params.get("start", mesh.vertices[0] if mesh is not None and len(mesh.vertices) > 0 else (0,0,0))
                p2_coords = params.get("end", mesh.vertices[1] if mesh is not None and len(mesh.vertices) > 1 else (0,0,10))
                pt1 = gp_Pnt(float(p1_coords[0] + pos[0]), float(p1_coords[1] + pos[1]), float(p1_coords[2] + pos[2]))
                pt2 = gp_Pnt(float(p2_coords[0] + pos[0]), float(p2_coords[1] + pos[1]), float(p2_coords[2] + pos[2]))
                if pt1.Distance(pt2) > 1e-5:
                    seg_m = GC_MakeSegment(pt1, pt2)
                    if seg_m.IsDone():
                        e_m = BRepBuilderAPI_MakeEdge(seg_m.Value())
                        if e_m.IsDone():
                            w_m = BRepBuilderAPI_MakeWire(e_m.Edge())
                            if w_m.IsDone():
                                return w_m.Wire()

            # 2. Circle entity
            if kind == "circle":
                radius = float(params.get("radius", 5.0))
                center = gp_Pnt(float(pos[0]), float(pos[1]), float(pos[2]))
                normal = gp_Dir(0.0, 0.0, 1.0)
                ax2 = gp_Ax2(center, normal)
                circ = gp_Circ(ax2, max(0.01, radius))
                e_m = BRepBuilderAPI_MakeEdge(circ)
                if e_m.IsDone():
                    w_m = BRepBuilderAPI_MakeWire(e_m.Edge())
                    if w_m.IsDone():
                        wire = w_m.Wire()
                        try:
                            mk_face = BRepBuilderAPI_MakeFace(wire, True)
                            if mk_face.IsDone():
                                return mk_face.Face()
                        except Exception:
                            pass
                        return wire

            # 3. Arc entity
            if kind == "arc":
                radius = float(params.get("radius", 5.0))
                sa = float(params.get("start_angle", 0.0))
                ea = float(params.get("end_angle", 180.0))
                center = gp_Pnt(float(pos[0]), float(pos[1]), float(pos[2]))
                normal = gp_Dir(0.0, 0.0, 1.0)
                ax2 = gp_Ax2(center, normal)
                circ = gp_Circ(ax2, max(0.01, radius))
                mk_arc = GC_MakeArcOfCircle(circ, math.radians(sa), math.radians(ea), True)
                if mk_arc.IsDone():
                    e_m = BRepBuilderAPI_MakeEdge(mk_arc.Value())
                    if e_m.IsDone():
                        w_m = BRepBuilderAPI_MakeWire(e_m.Edge())
                        if w_m.IsDone():
                            return w_m.Wire()

            # 4. Polyline / Spline / Ellipse with ordered points or edges
            if kind in ("polyline", "3dpolyline") and "points" in params and len(params["points"]) >= 2:
                pts_list = params["points"]
                mk_wire = BRepBuilderAPI_MakeWire()
                added = 0
                for i in range(len(pts_list) - 1):
                    p_a = pts_list[i]
                    p_b = pts_list[i + 1]
                    pt1 = gp_Pnt(float(p_a[0] + pos[0]), float(p_a[1] + pos[1]), float(p_a[2] + pos[2]))
                    pt2 = gp_Pnt(float(p_b[0] + pos[0]), float(p_b[1] + pos[1]), float(p_b[2] + pos[2]))
                    if pt1.Distance(pt2) < 1e-5:
                        continue
                    seg_m = GC_MakeSegment(pt1, pt2)
                    if not seg_m.IsDone():
                        continue
                    e_m = BRepBuilderAPI_MakeEdge(seg_m.Value())
                    if not e_m.IsDone():
                        continue
                    mk_wire.Add(e_m.Edge())
                    added += 1
                if bool(params.get("closed", False)) and len(pts_list) > 2:
                    p_last = pts_list[-1]
                    p_first = pts_list[0]
                    pt1 = gp_Pnt(float(p_last[0] + pos[0]), float(p_last[1] + pos[1]), float(p_last[2] + pos[2]))
                    pt2 = gp_Pnt(float(p_first[0] + pos[0]), float(p_first[1] + pos[1]), float(p_first[2] + pos[2]))
                    if pt1.Distance(pt2) >= 1e-5:
                        seg_m = GC_MakeSegment(pt1, pt2)
                        if seg_m.IsDone():
                            e_m = BRepBuilderAPI_MakeEdge(seg_m.Value())
                            if e_m.IsDone():
                                mk_wire.Add(e_m.Edge())
                                added += 1
                if added > 0 and mk_wire.IsDone():
                    return mk_wire.Wire()

            if mesh is not None and len(mesh.edges) > 0:
                mk_wire = BRepBuilderAPI_MakeWire()
                added = 0
                for edge_pts in mesh.edges:
                    pt1 = gp_Pnt(float(edge_pts[0][0] + pos[0]), float(edge_pts[0][1] + pos[1]), float(edge_pts[0][2] + pos[2]))
                    pt2 = gp_Pnt(float(edge_pts[1][0] + pos[0]), float(edge_pts[1][1] + pos[1]), float(edge_pts[1][2] + pos[2]))
                    if pt1.Distance(pt2) < 1e-5:
                        continue
                    seg_m = GC_MakeSegment(pt1, pt2)
                    if not seg_m.IsDone():
                        continue
                    e_m = BRepBuilderAPI_MakeEdge(seg_m.Value())
                    if not e_m.IsDone():
                        continue
                    mk_wire.Add(e_m.Edge())
                    added += 1
                if added > 0 and mk_wire.IsDone():
                    return mk_wire.Wire()

            # 5. 3D Triangular Mesh (Box, Cylinder, Sphere, Solid)
            if mesh is not None and len(mesh.vertices) > 0 and len(mesh.triangles) > 0:
                try:
                    return OcctEngine.mesh_to_brep_solid(mesh.vertices.tolist(), mesh.triangles.tolist())
                except Exception:
                    pass
    except Exception as e:
        print(f"[KernelBridge] ensure_occt_shape conversion warning: {e}")

    return None


class KernelBridge:
    """
    Bridge adapter connecting the CAD application to OpenCASCADE (OCCT) and usd-brep.
    
    Architecture:
    [AutoCAD Commands] <---> [KernelBridge] <---> [OCCT / OpenCASCADE (OCP)]
                                           <---> [usd-brep / SMLib]
                                           <---> [Analytical Mesh Engine Fallback]
    """

    _instance: Optional[KernelBridge] = None

    @classmethod
    def get_instance(cls) -> KernelBridge:
        if cls._instance is None:
            cls._instance = KernelBridge()
        return cls._instance

    def __init__(self):
        self._has_occt = False
        self._has_usd_brep = False
        self._detect_backends()

    def _detect_backends(self):
        # 1. Check usd-brep
        try:
            import usd_brep
            self._has_usd_brep = True
        except Exception:
            self._has_usd_brep = False

        # 2. Check OCCT (via core.occt_api / OCP)
        try:
            from core.occt_api import is_occt_available
            self._has_occt = is_occt_available()
        except Exception:
            try:
                from ..core.occt_api import is_occt_available
                self._has_occt = is_occt_available()
            except Exception:
                self._has_occt = False

    @property
    def has_usd_brep(self) -> bool:
        return self._has_usd_brep

    @property
    def has_occt(self) -> bool:
        return self._has_occt

    # --- 3D Solid Primitives ---

    def create_box(self, dx: float, dy: float, dz: float,
                   pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Box solid via OCCT / usd_brep (or analytical fallback)."""
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.shape_from_box(float(dx), float(dy), float(dz), pos=pos)
                mesh = occt_to_meshdata(shape)
                if mesh is not None:
                    return mesh, shape
            except Exception as e:
                print(f"[KernelBridge] OCCT create_box error: {e}")
        if self._has_usd_brep:
            try:
                import usd_brep
                brep = usd_brep.create_box(pos, float(dx), float(dy), float(dz))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        return create_box_mesh(dx, dy, dz, center=False), None

    def create_cylinder(self, radius: float, height: float,
                        pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Cylinder solid via OCCT / usd_brep (or analytical fallback)."""
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.shape_from_cylinder(float(radius), float(height), pos=pos)
                mesh = occt_to_meshdata(shape)
                if mesh is not None:
                    return mesh, shape
            except Exception as e:
                print(f"[KernelBridge] OCCT create_cylinder error: {e}")
        if self._has_usd_brep:
            try:
                import usd_brep
                brep = usd_brep.create_cylinder(pos, float(radius), float(height))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        return create_cylinder_mesh(radius, height, center=False), None

    def create_sphere(self, radius: float,
                      pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Sphere solid via OCCT / usd_brep (or analytical fallback)."""
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.shape_from_sphere(float(radius), pos=pos)
                mesh = occt_to_meshdata(shape)
                if mesh is not None:
                    return mesh, shape
            except Exception as e:
                print(f"[KernelBridge] OCCT create_sphere error: {e}")
        if self._has_usd_brep:
            try:
                import usd_brep
                brep = usd_brep.create_sphere(pos, float(radius))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        return create_sphere_mesh(radius), None

    def create_cone(self, r_base: float, r_top: float, height: float,
                    pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Cone solid via OCCT / usd_brep (or analytical fallback)."""
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.shape_from_cone(float(r_base), float(r_top), float(height), pos=pos)
                mesh = occt_to_meshdata(shape)
                if mesh is not None:
                    return mesh, shape
            except Exception as e:
                print(f"[KernelBridge] OCCT create_cone error: {e}")
        if self._has_usd_brep:
            try:
                import usd_brep
                brep = usd_brep.create_cone(pos, float(r_base), float(r_top), float(height))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        return create_cone_mesh(r_base, r_top, height), None

    def create_pyramid(self, sides: int, radius: float, height: float,
                       pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Pyramid solid."""
        if self._has_usd_brep and sides == 4:
            try:
                import usd_brep
                brep = usd_brep.create_pyramid(pos, float(radius * 1.414), float(height))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        mesh = create_pyramid_mesh(sides, radius, height)
        shape = None
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.mesh_to_brep_solid(mesh.vertices.tolist(), mesh.triangles.tolist())
            except Exception:
                pass
        return mesh, shape

    def create_wedge(self, dx: float, dy: float, dz: float,
                     pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Wedge solid."""
        mesh = create_wedge_mesh(dx, dy, dz)
        shape = None
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.mesh_to_brep_solid(mesh.vertices.tolist(), mesh.triangles.tolist())
            except Exception:
                pass
        return mesh, shape

    def create_torus(self, r_major: float, r_minor: float,
                     pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Any]:
        """Creates a 3D Torus solid via OCCT / usd_brep (or analytical fallback)."""
        if self._has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = OcctEngine.shape_from_torus(float(r_major), float(r_minor), pos=pos)
                mesh = occt_to_meshdata(shape)
                if mesh is not None:
                    return mesh, shape
            except Exception as e:
                print(f"[KernelBridge] OCCT create_torus error: {e}")
        if self._has_usd_brep:
            try:
                import usd_brep
                brep = usd_brep.create_torus(pos, float(r_major), float(r_minor))
                mesh = brep_to_meshdata(brep)
                if mesh is not None:
                    return mesh, brep
            except Exception:
                pass
        return create_torus_mesh(r_major, r_minor), None

    # --- 3D B-Rep Boolean Operations (AutoCAD UNION, SUBTRACT, INTERSECT) ---

    def boolean_union(self, brep1: Any, brep2: Any,
                      mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """Performs AutoCAD UNION on two B-Rep solids via OCCT / usd_brep."""
        if self._has_occt:
            s1 = ensure_occt_shape(brep1, mesh_fallback)
            s2 = ensure_occt_shape(brep2)
            if s1 is not None and s2 is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.boolean_fuse(s1, s2)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT boolean_fuse failed: {e}")

        if self._has_usd_brep and brep1 is not None and brep2 is not None:
            try:
                import usd_brep
                b1 = usd_brep.brep_copy(brep1)
                b2 = usd_brep.brep_copy(brep2)
                res = usd_brep.boolean_union(b1, b2)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep boolean_union failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10), None

    def boolean_subtract(self, base_brep: Any, tool_brep: Any,
                         mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """Performs AutoCAD SUBTRACT (base - tool) on two B-Rep solids via OCCT / usd_brep."""
        if self._has_occt:
            s1 = ensure_occt_shape(base_brep, mesh_fallback)
            s2 = ensure_occt_shape(tool_brep)
            if s1 is not None and s2 is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.boolean_cut(s1, s2)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT boolean_cut failed: {e}")

        if self._has_usd_brep and base_brep is not None and tool_brep is not None:
            try:
                import usd_brep
                b1 = usd_brep.brep_copy(base_brep)
                b2 = usd_brep.brep_copy(tool_brep)
                res = usd_brep.boolean_difference(b1, b2)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep boolean_subtract failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10), None

    def boolean_intersect(self, brep1: Any, brep2: Any,
                          mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """Performs AutoCAD INTERSECT (common volume) on two B-Rep solids via OCCT / usd_brep."""
        if self._has_occt:
            s1 = ensure_occt_shape(brep1, mesh_fallback)
            s2 = ensure_occt_shape(brep2)
            if s1 is not None and s2 is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.boolean_common(s1, s2)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT boolean_common failed: {e}")

        if self._has_usd_brep and brep1 is not None and brep2 is not None:
            try:
                import usd_brep
                b1 = usd_brep.brep_copy(brep1)
                b2 = usd_brep.brep_copy(brep2)
                res = usd_brep.boolean_intersection(b1, b2)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep boolean_intersect failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10), None

    # --- 3D Sweeps: Extrude & Revolve ---

    def extrude_profile(self, curves: list, height: float,
                        direction: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> Tuple[MeshData, Any]:
        """AutoCAD EXTRUDE: Linear sweep of curves along normal by height."""
        if self._has_occt and curves:
            try:
                from core.occt_api import OcctEngine
                first = curves[0] if isinstance(curves, list) else curves
                shape = ensure_occt_shape(first)
                if shape is not None:
                    vec = (float(direction[0] * height), float(direction[1] * height), float(direction[2] * height))
                    res = OcctEngine.extrude_profile(shape, vec)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
            except Exception as e:
                print(f"[KernelBridge] OCCT extrude failed: {e}")

        if self._has_usd_brep and curves:
            try:
                import usd_brep
                sweep = usd_brep.linear_sweep(curves, direction, float(height), cap_ends=True)
                m = brep_to_meshdata(sweep)
                if m is not None:
                    return m, sweep
            except Exception as e:
                print(f"[KernelBridge] usd_brep extrude failed: {e}")

        return create_cylinder_mesh(10.0, height), None

    def revolve_profile(self, curves: list, base_pt: tuple[float, float, float] = (0.0, 0.0, 0.0),
                        axis: tuple[float, float, float] = (0.0, 0.0, 1.0),
                        angle_deg: float = 360.0) -> Tuple[MeshData, Any]:
        """AutoCAD REVOLVE: Rotational sweep of curves around an axis."""
        if self._has_occt and curves:
            try:
                from core.occt_api import OcctEngine
                first = curves[0] if isinstance(curves, list) else curves
                shape = ensure_occt_shape(first)
                if shape is not None:
                    res = OcctEngine.revolve_profile(shape, base_pt, axis, float(angle_deg))
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
            except Exception as e:
                print(f"[KernelBridge] OCCT revolve failed: {e}")

        if self._has_usd_brep and curves:
            try:
                import usd_brep
                sweep = usd_brep.rotational_sweep(curves, base_pt, axis, float(angle_deg), cap_ends=True)
                m = brep_to_meshdata(sweep)
                if m is not None:
                    return m, sweep
            except Exception as e:
                print(f"[KernelBridge] usd_brep revolve failed: {e}")

        return create_torus_mesh(20.0, 5.0), None

    # --- 3D Blends & Solid Editing: Fillet, Chamfer, Sweep, Loft, Presspull, Section ---

    def fillet_solid(self, brep: Any, radius: float = 2.0,
                     mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """AutoCAD FILLETEDGE: Rounds edges of a 3D solid with radius R."""
        if self._has_occt:
            shape = ensure_occt_shape(brep, mesh_fallback)
            if shape is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.fillet_edges(shape, float(radius))
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT fillet_solid failed: {e}")

        if self._has_usd_brep and brep is not None:
            try:
                import usd_brep
                b = usd_brep.brep_copy(brep)
                r = max(0.01, float(radius))
                try:
                    res = usd_brep.circular_fillet(b, r)
                except Exception:
                    res = usd_brep.fillet_edges(b, b.edges(), radius=r, xsect_type=1)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep fillet_solid failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10, center=False), brep

    def chamfer_solid(self, brep: Any, distance: float = 2.0,
                      mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """AutoCAD CHAMFEREDGE: Bevels edges of a 3D solid with distance D."""
        if self._has_occt:
            shape = ensure_occt_shape(brep, mesh_fallback)
            if shape is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.chamfer_edges(shape, float(distance))
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT chamfer_solid failed: {e}")

        if self._has_usd_brep and brep is not None:
            try:
                import usd_brep
                b = usd_brep.brep_copy(brep)
                d = max(0.01, float(distance))
                try:
                    res = usd_brep.chamfer_fillet(b, d)
                except Exception:
                    res = usd_brep.fillet_edges(b, b.edges(), radius=d, xsect_type=0)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep chamfer_solid failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10, center=False), brep

    def presspull_solid(self, brep: Any, distance: float = 5.0,
                        mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """AutoCAD PRESSPULL: Dynamically offsets or pulls 3D solid faces by distance D."""
        if self._has_occt:
            shape = ensure_occt_shape(brep, mesh_fallback)
            if shape is not None:
                try:
                    from core.occt_api import OcctEngine
                    res = OcctEngine.shell_solid(shape, float(distance))
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
                except Exception as e:
                    print(f"[KernelBridge] OCCT presspull_solid failed: {e}")

        if self._has_usd_brep and brep is not None:
            try:
                import usd_brep
                b = usd_brep.brep_copy(brep)
                res = usd_brep.offset_brep(b, float(distance))
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep presspull_solid failed: {e}")

        return mesh_fallback or create_box_mesh(10, 10, 10, center=False), brep

    def sweep_profile(self, profile_curves: list, path_curves: list,
                      mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """AutoCAD SWEEP: Sweeps a 2D profile along an open or closed 3D path curve."""
        if self._has_occt and profile_curves and path_curves:
            try:
                from core.occt_api import OcctEngine
                prof_shape = ensure_occt_shape(profile_curves[0] if isinstance(profile_curves, list) else profile_curves)
                path_shape = ensure_occt_shape(path_curves[0] if isinstance(path_curves, list) else path_curves)
                if prof_shape is not None and path_shape is not None:
                    res = OcctEngine.sweep_profile(prof_shape, path_shape)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
            except Exception as e:
                print(f"[KernelBridge] OCCT sweep failed: {e}")

        if self._has_usd_brep and profile_curves and path_curves:
            try:
                import usd_brep
                res = usd_brep.sweep_along_planar_path(profile_curves, path_curves)
                m = brep_to_meshdata(res)
                if m is not None:
                    return m, res
            except Exception as e:
                print(f"[KernelBridge] usd_brep sweep failed: {e}")

        return mesh_fallback or create_cylinder_mesh(5.0, 30.0, center=False), None

    def loft_profiles(self, profiles: list,
                      mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """AutoCAD LOFT: Generates a 3D solid/surface passing smoothly through cross-section curves."""
        if self._has_occt and len(profiles) >= 2:
            try:
                from core.occt_api import OcctEngine
                occt_profs = [ensure_occt_shape(p) for p in profiles]
                occt_profs = [p for p in occt_profs if p is not None]
                if len(occt_profs) >= 2:
                    res = OcctEngine.loft_profiles(occt_profs, is_solid=True)
                    m = occt_to_meshdata(res)
                    if m is not None:
                        return m, res
            except Exception as e:
                print(f"[KernelBridge] OCCT loft failed: {e}")

        if self._has_usd_brep and len(profiles) >= 2:
            try:
                import usd_brep
                if len(profiles) == 2:
                    surf = usd_brep.create_ruled_surface(profiles[0], profiles[1])
                else:
                    surf = usd_brep.create_skin_surface(profiles)
                if surf is not None:
                    try:
                        solid = usd_brep.stitch_into_solid([surf])
                        m = brep_to_meshdata(solid)
                        if m is not None:
                            return m, solid
                    except Exception:
                        pass
            except Exception as e:
                print(f"[KernelBridge] usd_brep loft failed: {e}")

        return mesh_fallback or create_cone_mesh(15.0, 5.0, 30.0), None

    def section_solid(self, brep: Any,
                      plane_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                      plane_normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> list[np.ndarray]:
        """
        AutoCAD SECTION: Intersects a 3D solid with a cutting plane and extracts 2D/3D cross section loops.
        Returns a list of Nx3 vertex arrays, each representing a continuous closed/open curve.
        """
        results: list[np.ndarray] = []
        if self._has_occt:
            shape = ensure_occt_shape(brep)
            if shape is not None:
                try:
                    from core.occt_api import OcctEngine
                    from OCP.TopExp import TopExp_Explorer
                    from OCP.TopAbs import TopAbs_EDGE
                    from OCP.TopoDS import TopoDS
                    from OCP.BRepAdaptor import BRepAdaptor_Curve

                    sec_shape = OcctEngine.section(shape, plane_point, plane_normal)
                    exp = TopExp_Explorer(sec_shape, TopAbs_EDGE)
                    while exp.More():
                        edge = TopoDS.Edge(exp.Current())
                        curve = BRepAdaptor_Curve(edge)
                        f = curve.FirstParameter()
                        l = curve.LastParameter()
                        pts = []
                        for t in np.linspace(f, l, 16):
                            p = curve.Value(t)
                            pts.append([p.X(), p.Y(), p.Z()])
                        if pts:
                            results.append(np.array(pts, dtype=np.float32))
                        exp.Next()
                    if results:
                        return results
                except Exception as e:
                    print(f"[KernelBridge] OCCT section failed: {e}")

        if self._has_usd_brep and brep is not None:
            try:
                import usd_brep
                curves = usd_brep.intersect_brep_with_plane(brep, plane_point, plane_normal)
                for c in curves:
                    rng = c.parameter_range()
                    t0, t1 = float(rng[0]), float(rng[1])
                    pts = [list(c.evaluate(t)) for t in np.linspace(t0, t1, 16)]
                    results.append(np.array(pts, dtype=np.float32))
            except Exception as e:
                print(f"[KernelBridge] usd_brep section failed: {e}")

        return results

    # --- OpenUSD B-Rep Exchange ---

    def export_usd_brep(self, brep: Any, filepath: str) -> bool:
        """Exports a B-Rep solid to an OpenUSD file (.usda or .usd)."""
        if not self._has_usd_brep or brep is None:
            return False
        try:
            import usd_brep
            usd_brep.usd.export_brep(brep, filepath)
            return True
        except Exception as e:
            print(f"[KernelBridge] export_usd_brep failed: {e}")
            return False

    def import_usd_brep(self, filepath: str) -> List[Tuple[MeshData, Any]]:
        """Imports B-Rep solids from an OpenUSD file (.usda or .usd)."""
        results: list[Tuple[MeshData, Any]] = []
        if not self._has_usd_brep:
            return results
        try:
            import usd_brep
            breps = usd_brep.usd.import_breps(filepath)
            for b in breps:
                m = brep_to_meshdata(b)
                if m is not None:
                    results.append((m, b))
        except Exception as e:
            print(f"[KernelBridge] import_usd_brep failed: {e}")
        return results
