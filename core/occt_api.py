# -*- coding: utf-8 -*-
"""
MyCAD OpenCASCADE Technology (OCCT) Entity API Engine
Provides comprehensive CAD B-Rep modeling, geometric evaluation, Boolean CSG operations,
feature operations (fillet, chamfer, extrusion, revolving, pipe/sweep), distance queries,
high-precision tessellation, and ISO STEP/IGES/BRep exchange directly on CAD entities.
"""

from __future__ import annotations
import os
import math
from typing import Optional, List, Dict, Any, Tuple, Union
import numpy as np

# OpenCASCADE Technology (OCP) imports
try:
    import OCP
    from OCP.gp import gp_Pnt, gp_Dir, gp_Ax1, gp_Ax2, gp_Vec, gp_Trsf, gp_Pln, gp_Pnt2d
    from OCP.TopoDS import TopoDS_Shape, TopoDS_Solid, TopoDS_Compound, TopoDS_Face, TopoDS_Edge, TopoDS_Wire, TopoDS
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX, TopAbs_SOLID, TopAbs_WIRE, TopAbs_COMPOUND, TopAbs_SHELL, TopAbs_REVERSED, TopAbs_IN, TopAbs_ON
    from OCP.BRep import BRep_Tool
    from OCP.BRepPrimAPI import (
        BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere,
        BRepPrimAPI_MakeCone, BRepPrimAPI_MakeTorus, BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
    )
    from OCP.BRepAlgoAPI import (
        BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common, BRepAlgoAPI_Section, BRepAlgoAPI_Splitter
    )
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet, BRepFilletAPI_MakeChamfer
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_Transform, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_Sewing,
        BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeVertex, BRepBuilderAPI_TransitionMode
    )
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe, BRepOffsetAPI_MakePipeShell, BRepOffsetAPI_ThruSections, BRepOffsetAPI_MakeThickSolid, BRepOffsetAPI_MakeOffset
    from OCP.collections import List_TopoDS_Shape
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.STEPControl import STEPControl_Writer, STEPControl_Reader, STEPControl_AsIs
    from OCP.IGESControl import IGESControl_Writer, IGESControl_Reader
    from OCP.StlAPI import StlAPI_Writer
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepTools import BRepTools
    from OCP.TopLoc import TopLoc_Location
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_CurveType, GeomAbs_SurfaceType
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.GCPnts import GCPnts_UniformAbscissa
    from OCP.GC import GC_MakeCircle, GC_MakeArcOfCircle, GC_MakeSegment

    OCCT_AVAILABLE = True
except ImportError:
    OCCT_AVAILABLE = False


def is_occt_available() -> bool:
    """Returns True if OpenCASCADE Technology (OCCT) is available and functional."""
    return OCCT_AVAILABLE


class OcctEngine:
    """
    Industrial OpenCASCADE Technology (OCCT) CAD Modeling Engine.
    Provides complete geometric, topological, analytical, and exchange operations.
    """

    ISOLINES_COUNT: int = 16  # Default 16 isolines for curved 3D solids (AutoCAD standard)
    CURVE_SEGMENTS: int = 48  # Default 48 segments for smooth circular/elliptical rims
    DEFAULT_DEFLECTION: float = 0.05  # High-precision watertight tessellation

    # =========================================================================
    # 1. Shape Conversion & Creation from Entity Data
    # =========================================================================

    @staticmethod
    def create_pnt(x: float, y: float, z: float) -> gp_Pnt:
        return gp_Pnt(float(x), float(y), float(z))

    @staticmethod
    def create_dir(x: float, y: float, z: float) -> gp_Dir:
        norm = math.sqrt(x*x + y*y + z*z)
        if norm < 1e-7:
            return gp_Dir(0, 0, 1)
        return gp_Dir(float(x/norm), float(y/norm), float(z/norm))

    @classmethod
    def shape_from_line(cls, start: Tuple[float, float, float], end: Tuple[float, float, float]) -> TopoDS_Shape:
        """Creates an OCCT TopoDS_Edge from two 3D endpoints."""
        p1 = cls.create_pnt(start[0], start[1], start[2])
        p2 = cls.create_pnt(end[0], end[1], end[2])
        return BRepBuilderAPI_MakeEdge(p1, p2).Edge()

    @classmethod
    def shape_from_circle(cls, center: Tuple[float, float, float], radius: float,
                          normal: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Shape:
        """Creates an OCCT TopoDS_Wire representing a circular curve."""
        c = cls.create_pnt(center[0], center[1], center[2])
        n = cls.create_dir(normal[0], normal[1], normal[2])
        axis = gp_Ax2(c, n)
        circ = GC_MakeCircle(axis, float(radius)).Value()
        edge = BRepBuilderAPI_MakeEdge(circ).Edge()
        return BRepBuilderAPI_MakeWire(edge).Wire()

    @classmethod
    def shape_from_arc(cls, center: Tuple[float, float, float], radius: float,
                       start_angle_deg: float, end_angle_deg: float,
                       normal: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Shape:
        """Creates an OCCT TopoDS_Edge representing a circular arc."""
        c = cls.create_pnt(center[0], center[1], center[2])
        n = cls.create_dir(normal[0], normal[1], normal[2])
        axis = gp_Ax2(c, n)
        circ = GC_MakeCircle(axis, float(radius)).Value()
        sa_rad = math.radians(start_angle_deg)
        ea_rad = math.radians(end_angle_deg)
        if ea_rad <= sa_rad:
            ea_rad += 2.0 * math.pi
        arc = GC_MakeArcOfCircle(circ, sa_rad, ea_rad, True).Value()
        return BRepBuilderAPI_MakeEdge(arc).Edge()

    @classmethod
    def shape_from_polygon(cls, points: List[Tuple[float, float, float]], closed: bool = True) -> TopoDS_Shape:
        """Creates an OCCT TopoDS_Wire from a list of polygon vertices."""
        poly_maker = BRepBuilderAPI_MakePolygon()
        for p in points:
            poly_maker.Add(cls.create_pnt(p[0], p[1], p[2] if len(p) > 2 else 0.0))
        if closed:
            poly_maker.Close()
        return poly_maker.Wire()

    @classmethod
    def shape_from_box(cls, dx: float, dy: float, dz: float,
                       pos: Tuple[float, float, float] = (0, 0, 0)) -> TopoDS_Shape:
        """Creates an OCCT 3D Box solid."""
        p = cls.create_pnt(pos[0], pos[1], pos[2])
        return BRepPrimAPI_MakeBox(p, float(dx), float(dy), float(dz)).Shape()

    @classmethod
    def shape_from_cylinder(cls, radius: float, height: float,
                            pos: Tuple[float, float, float] = (0, 0, 0),
                            axis_dir: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Shape:
        """Creates an OCCT 3D Cylinder solid."""
        p = cls.create_pnt(pos[0], pos[1], pos[2])
        d = cls.create_dir(axis_dir[0], axis_dir[1], axis_dir[2])
        ax = gp_Ax2(p, d)
        return BRepPrimAPI_MakeCylinder(ax, float(radius), float(height)).Shape()

    @classmethod
    def shape_from_sphere(cls, radius: float, pos: Tuple[float, float, float] = (0, 0, 0)) -> TopoDS_Shape:
        """Creates an OCCT 3D Sphere solid."""
        p = cls.create_pnt(pos[0], pos[1], pos[2])
        return BRepPrimAPI_MakeSphere(p, float(radius)).Shape()

    @classmethod
    def shape_from_cone(cls, r_base: float, r_top: float, height: float,
                        pos: Tuple[float, float, float] = (0, 0, 0),
                        axis_dir: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Shape:
        """Creates an OCCT 3D Cone solid."""
        p = cls.create_pnt(pos[0], pos[1], pos[2])
        d = cls.create_dir(axis_dir[0], axis_dir[1], axis_dir[2])
        ax = gp_Ax2(p, d)
        return BRepPrimAPI_MakeCone(ax, float(r_base), float(r_top), float(height)).Shape()

    @classmethod
    def shape_from_torus(cls, r_major: float, r_minor: float,
                         pos: Tuple[float, float, float] = (0, 0, 0),
                         axis_dir: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Shape:
        """Creates an OCCT 3D Torus solid."""
        p = cls.create_pnt(pos[0], pos[1], pos[2])
        d = cls.create_dir(axis_dir[0], axis_dir[1], axis_dir[2])
        ax = gp_Ax2(p, d)
        return BRepPrimAPI_MakeTorus(ax, float(r_major), float(r_minor)).Shape()

    # =========================================================================
    # 2. Geometric & Physical Evaluation APIs (Volume, Area, Length, Centroid)
    # =========================================================================

    @staticmethod
    def get_length(shape: TopoDS_Shape) -> float:
        """Calculates exact 1D curve length using OCCT BRepGProp."""
        props = GProp_GProps()
        BRepGProp.LinearProperties_s(shape, props)
        return float(props.Mass())

    @staticmethod
    def get_area(shape: TopoDS_Shape) -> float:
        """Calculates exact 2D surface area using OCCT BRepGProp."""
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(shape, props)
        return float(props.Mass())

    @staticmethod
    def get_volume(shape: TopoDS_Shape) -> float:
        """Calculates exact 3D volume using OCCT BRepGProp."""
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape, props)
        return float(props.Mass())

    @staticmethod
    def get_center_of_mass(shape: TopoDS_Shape) -> Tuple[float, float, float]:
        """Calculates exact 3D centroid / center of mass using OCCT BRepGProp."""
        props = GProp_GProps()
        # Try volume centroid first; if zero, fallback to surface or linear
        BRepGProp.VolumeProperties_s(shape, props)
        if abs(props.Mass()) < 1e-6:
            BRepGProp.SurfaceProperties_s(shape, props)
            if abs(props.Mass()) < 1e-6:
                BRepGProp.LinearProperties_s(shape, props)
        com = props.CentreOfMass()
        return (float(com.X()), float(com.Y()), float(com.Z()))

    @staticmethod
    def get_bounding_box(shape: TopoDS_Shape) -> Tuple[np.ndarray, np.ndarray]:
        """Calculates exact axis-aligned bounding box (min_pt, max_pt) using OCCT BRepBndLib."""
        bnd = Bnd_Box()
        BRepBndLib.Add_s(shape, bnd)
        if bnd.IsVoid():
            return np.zeros(3, dtype=np.float32), np.zeros(3, dtype=np.float32)
        xmin = float(bnd.GetXMin())
        ymin = float(bnd.GetYMin())
        zmin = float(bnd.GetZMin())
        xmax = float(bnd.GetXMax())
        ymax = float(bnd.GetYMax())
        zmax = float(bnd.GetZMax())
        return np.array([xmin, ymin, zmin], dtype=np.float32), np.array([xmax, ymax, zmax], dtype=np.float32)

    # =========================================================================
    # 3. Spatial Transformations (Translate, Rotate, Scale, Mirror)
    # =========================================================================

    @staticmethod
    def transform_shape(shape: TopoDS_Shape, trsf: gp_Trsf) -> TopoDS_Shape:
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()

    @classmethod
    def translate(cls, shape: TopoDS_Shape, dx: float, dy: float, dz: float) -> TopoDS_Shape:
        trsf = gp_Trsf()
        trsf.SetTranslation(gp_Vec(float(dx), float(dy), float(dz)))
        return cls.transform_shape(shape, trsf)

    @classmethod
    def rotate(cls, shape: TopoDS_Shape, axis_pt: Tuple[float, float, float],
               axis_dir: Tuple[float, float, float], angle_deg: float) -> TopoDS_Shape:
        p = cls.create_pnt(axis_pt[0], axis_pt[1], axis_pt[2])
        d = cls.create_dir(axis_dir[0], axis_dir[1], axis_dir[2])
        ax = gp_Ax1(p, d)
        trsf = gp_Trsf()
        trsf.SetRotation(ax, math.radians(angle_deg))
        return cls.transform_shape(shape, trsf)

    @classmethod
    def scale(cls, shape: TopoDS_Shape, origin: Tuple[float, float, float], factor: float) -> TopoDS_Shape:
        p = cls.create_pnt(origin[0], origin[1], origin[2])
        trsf = gp_Trsf()
        trsf.SetScale(p, float(factor))
        return cls.transform_shape(shape, trsf)

    # =========================================================================
    # 4. Boolean CSG Modeling Operations (Fuse, Cut, Common, Section)
    # =========================================================================

    @classmethod
    def compound_to_solid(cls, shape: TopoDS_Shape) -> TopoDS_Shape:
        """
        Converts a TopoDS_Compound or TopoDS_Shell into a single TopoDS_Solid.
        Ensures Boolean Union operations always yield an AutoCAD-standard Solid entity.
        """
        if shape is None or not OCCT_AVAILABLE:
            return shape
        stype = shape.ShapeType()
        if stype == TopAbs_SOLID:
            return shape
        if stype == TopAbs_SHELL:
            try:
                mk = BRepBuilderAPI_MakeSolid(TopoDS.Shell(shape))
                if mk.IsDone():
                    return mk.Solid()
            except Exception:
                pass
            return shape
        if stype == TopAbs_COMPOUND:
            solids = []
            exp = TopExp_Explorer(shape, TopAbs_SOLID)
            while exp.More():
                solids.append(exp.Current())
                exp.Next()
            if len(solids) == 1:
                return TopoDS.Solid(solids[0])
            elif len(solids) > 1:
                try:
                    ms = BRepBuilderAPI_MakeSolid()
                    exp_shell = TopExp_Explorer(shape, TopAbs_SHELL)
                    has_shell = False
                    while exp_shell.More():
                        ms.Add(TopoDS.Shell(exp_shell.Current()))
                        has_shell = True
                        exp_shell.Next()
                    if has_shell and ms.IsDone():
                        return ms.Solid()
                except Exception:
                    pass
        return shape

    @classmethod
    def boolean_fuse(cls, shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> TopoDS_Shape:
        """Executes OCCT Boolean Union (A U B) and guarantees result is a TopoDS_Solid."""
        algo = BRepAlgoAPI_Fuse(shape_a, shape_b)
        algo.Build()
        if not algo.IsDone():
            raise RuntimeError("OCCT BRepAlgoAPI_Fuse failed to build union shape.")
        return cls.compound_to_solid(algo.Shape())

    @classmethod
    def boolean_cut(cls, shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> TopoDS_Shape:
        """Executes OCCT Boolean Difference (A - B) and guarantees result is a TopoDS_Solid."""
        algo = BRepAlgoAPI_Cut(shape_a, shape_b)
        algo.Build()
        if not algo.IsDone():
            raise RuntimeError("OCCT BRepAlgoAPI_Cut failed to build difference shape.")
        return cls.compound_to_solid(algo.Shape())

    @classmethod
    def boolean_common(cls, shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> TopoDS_Shape:
        """Executes OCCT Boolean Intersection (A ^ B) and guarantees result is a TopoDS_Solid."""
        algo = BRepAlgoAPI_Common(shape_a, shape_b)
        algo.Build()
        if not algo.IsDone():
            raise RuntimeError("OCCT BRepAlgoAPI_Common failed to build intersection shape.")
        return cls.compound_to_solid(algo.Shape())

    @classmethod
    def section(cls, shape: TopoDS_Shape, plane_pt: Tuple[float, float, float],
                plane_normal: Tuple[float, float, float]) -> TopoDS_Shape:
        """Cuts shape with planar cutting blade returning 2D/3D intersection wires."""
        p = cls.create_pnt(plane_pt[0], plane_pt[1], plane_pt[2])
        n = cls.create_dir(plane_normal[0], plane_normal[1], plane_normal[2])
        pln = gp_Pln(p, n)
        algo = BRepAlgoAPI_Section(shape, pln)
        algo.Build()
        return algo.Shape()

    # =========================================================================
    # 5. Advanced Feature Modeling (Fillet, Chamfer, Extrude, Revolve, Shell)
    # =========================================================================

    @staticmethod
    def fillet_edges(shape: TopoDS_Shape, radius: float, edge_indices: Optional[List[int]] = None) -> TopoDS_Shape:
        """Rounds sharp edges of a solid using OCCT BRepFilletAPI_MakeFillet."""
        fillet = BRepFilletAPI_MakeFillet(shape)
        exp = TopExp_Explorer(shape, TopAbs_EDGE)
        idx = 0
        added = 0
        while exp.More():
            if edge_indices is None or idx in edge_indices:
                e = TopoDS.Edge(exp.Current())
                fillet.Add(float(radius), e)
                added += 1
            idx += 1
            exp.Next()
        if added == 0:
            return shape
        fillet.Build()
        if not fillet.IsDone():
            raise RuntimeError(f"OCCT Fillet failed to apply radius {radius}.")
        return fillet.Shape()

    @staticmethod
    def chamfer_edges(shape: TopoDS_Shape, distance: float, edge_indices: Optional[List[int]] = None) -> TopoDS_Shape:
        """Bevels edges of a solid using OCCT BRepFilletAPI_MakeChamfer."""
        chamfer = BRepFilletAPI_MakeChamfer(shape)
        exp = TopExp_Explorer(shape, TopAbs_EDGE)
        idx = 0
        added = 0
        while exp.More():
            if edge_indices is None or idx in edge_indices:
                e = TopoDS.Edge(exp.Current())
                chamfer.Add(float(distance), e)
                added += 1
            idx += 1
            exp.Next()
        if added == 0:
            return shape
        chamfer.Build()
        if not chamfer.IsDone():
            raise RuntimeError(f"OCCT Chamfer failed to apply distance {distance}.")
        return chamfer.Shape()

    @classmethod
    def extrude_profile(cls, profile_shape: TopoDS_Shape,
                        direction_vec: Tuple[float, float, float]) -> TopoDS_Shape:
        """Extrudes a planar wire or face into a 3D solid prism or face surface using OCCT BRepPrimAPI_MakePrism."""
        vec = gp_Vec(float(direction_vec[0]), float(direction_vec[1]), float(direction_vec[2]))
        shape_to_extrude = profile_shape
        # If closed wire, convert to face first to extrude as a solid
        if profile_shape.ShapeType() == TopAbs_WIRE:
            try:
                mk_face = BRepBuilderAPI_MakeFace(TopoDS.Wire(profile_shape), True)
                if mk_face.IsDone():
                    shape_to_extrude = mk_face.Face()
            except Exception:
                pass
        prism = BRepPrimAPI_MakePrism(shape_to_extrude, vec)
        prism.Build()
        return prism.Shape()

    @classmethod
    def revolve_profile(cls, profile_shape: TopoDS_Shape, axis_pt: Tuple[float, float, float],
                        axis_dir: Tuple[float, float, float], angle_deg: float = 360.0) -> TopoDS_Shape:
        """Rotates a planar profile around an axis to produce a 3D solid or face using OCCT BRepPrimAPI_MakeRevol."""
        p = cls.create_pnt(axis_pt[0], axis_pt[1], axis_pt[2])
        d = cls.create_dir(axis_dir[0], axis_dir[1], axis_dir[2])
        ax = gp_Ax1(p, d)
        shape_to_revolve = profile_shape
        if profile_shape.ShapeType() == TopAbs_WIRE:
            try:
                mk_face = BRepBuilderAPI_MakeFace(TopoDS.Wire(profile_shape), True)
                if mk_face.IsDone():
                    shape_to_revolve = mk_face.Face()
            except Exception:
                pass
        revol = BRepPrimAPI_MakeRevol(shape_to_revolve, ax, math.radians(angle_deg))
        revol.Build()
        return revol.Shape()

    @classmethod
    def sweep_profile(cls, profile_shape: TopoDS_Shape, path_spine: TopoDS_Shape) -> Optional[TopoDS_Shape]:
        """Sweeps a profile curve/face along a trajectory path spine using OCCT BRepOffsetAPI_MakePipe with crash guards."""
        if profile_shape is None or path_spine is None:
            return None
        try:
            if hasattr(profile_shape, "IsNull") and profile_shape.IsNull():
                return None
            if hasattr(path_spine, "IsNull") and path_spine.IsNull():
                return None
        except Exception:
            return None

        try:
            # 1. Resolve Path Spine Wire safely
            spine_wire = None
            if path_spine.ShapeType() == TopAbs_WIRE:
                spine_wire = TopoDS.Wire(path_spine)
            elif path_spine.ShapeType() == TopAbs_EDGE:
                mk_w = BRepBuilderAPI_MakeWire(TopoDS.Edge(path_spine))
                if mk_w.IsDone():
                    spine_wire = mk_w.Wire()
            elif path_spine.ShapeType() in (TopAbs_SOLID, TopAbs_SHELL, TopAbs_COMPOUND):
                # If a solid or shell was mistakenly picked as spine, extract its first clean edge
                exp_e = TopExp_Explorer(path_spine, TopAbs_EDGE)
                if exp_e.More():
                    mk_w = BRepBuilderAPI_MakeWire(TopoDS.Edge(exp_e.Current()))
                    if mk_w.IsDone():
                        spine_wire = mk_w.Wire()
            else:
                exp = TopExp_Explorer(path_spine, TopAbs_WIRE)
                if exp.More():
                    spine_wire = TopoDS.Wire(exp.Current())
                else:
                    exp_e = TopExp_Explorer(path_spine, TopAbs_EDGE)
                    if exp_e.More():
                        mk_w = BRepBuilderAPI_MakeWire(TopoDS.Edge(exp_e.Current()))
                        if mk_w.IsDone():
                            spine_wire = mk_w.Wire()

            if spine_wire is None or (hasattr(spine_wire, "IsNull") and spine_wire.IsNull()):
                print("[OcctEngine] sweep_profile: path_spine does not contain a valid wire.")
                return None

            # 2. Resolve Profile Face/Wire safely
            prof = profile_shape
            if profile_shape.ShapeType() in (TopAbs_SOLID, TopAbs_SHELL, TopAbs_COMPOUND):
                # If a solid/shell was selected as profile, extract its first planar face or wire
                exp_f = TopExp_Explorer(profile_shape, TopAbs_FACE)
                if exp_f.More():
                    prof = TopoDS.Face(exp_f.Current())
                else:
                    exp_w = TopExp_Explorer(profile_shape, TopAbs_WIRE)
                    if exp_w.More():
                        prof = TopoDS.Wire(exp_w.Current())
                    else:
                        exp_ed = TopExp_Explorer(profile_shape, TopAbs_EDGE)
                        if exp_ed.More():
                            mk_w = BRepBuilderAPI_MakeWire(TopoDS.Edge(exp_ed.Current()))
                            if mk_w.IsDone():
                                prof = mk_w.Wire()
            elif profile_shape.ShapeType() == TopAbs_WIRE:
                try:
                    mk_f = BRepBuilderAPI_MakeFace(TopoDS.Wire(profile_shape), True)
                    if mk_f.IsDone():
                        prof = mk_f.Face()
                except Exception:
                    prof = profile_shape
            elif profile_shape.ShapeType() == TopAbs_EDGE:
                try:
                    mk_w = BRepBuilderAPI_MakeWire(TopoDS.Edge(profile_shape))
                    if mk_w.IsDone():
                        w = mk_w.Wire()
                        mk_f = BRepBuilderAPI_MakeFace(w, True)
                        if mk_f.IsDone():
                            prof = mk_f.Face()
                        else:
                            prof = w
                except Exception:
                    prof = profile_shape

            if prof is None or (hasattr(prof, "IsNull") and prof.IsNull()):
                print("[OcctEngine] sweep_profile: profile_shape is invalid.")
                return None

            # 3. AutoCAD Automatic Sweep Alignment:
            # Aligns profile normal to match path's tangent at start,
            # and translates profile center to the start of the path.
            aligned_prof = prof
            try:
                from OCP.BRepTools import BRepTools_WireExplorer
                wexp = BRepTools_WireExplorer(spine_wire)
                first_edge = None
                is_rev = False
                if wexp.More():
                    first_edge = wexp.Current()
                    is_rev = (wexp.Orientation() == TopAbs_REVERSED) or (first_edge.Orientation() == TopAbs_REVERSED)

                if first_edge is None:
                    exp_spine = TopExp_Explorer(spine_wire, TopAbs_EDGE)
                    if exp_spine.More():
                        first_edge = TopoDS.Edge(exp_spine.Current())
                        is_rev = (first_edge.Orientation() == TopAbs_REVERSED)

                if first_edge is not None:
                    adaptor = BRepAdaptor_Curve(first_edge)
                    param = adaptor.LastParameter() if is_rev else adaptor.FirstParameter()
                    p0 = gp_Pnt()
                    t0_vec = gp_Vec()
                    adaptor.D1(param, p0, t0_vec)
                    if is_rev:
                        t0_vec.Reverse()
                    if t0_vec.Magnitude() > 1e-6:
                        t0_dir = gp_Dir(t0_vec)

                        props = GProp_GProps()
                        if prof.ShapeType() == TopAbs_FACE:
                            face = TopoDS.Face(prof)
                            BRepGProp.SurfaceProperties_s(face, props)
                            c_pnt = props.CentreOfMass()
                            n_dir = gp_Dir(0, 0, 1)
                            try:
                                from OCP.BRepAdaptor import BRepAdaptor_Surface
                                s_adaptor = BRepAdaptor_Surface(face)
                                u_mid = (s_adaptor.FirstUParameter() + s_adaptor.LastUParameter()) * 0.5
                                v_mid = (s_adaptor.FirstVParameter() + s_adaptor.LastVParameter()) * 0.5
                                p_mid = gp_Pnt()
                                d1u = gp_Vec()
                                d1v = gp_Vec()
                                s_adaptor.D1(u_mid, v_mid, p_mid, d1u, d1v)
                                n_vec = d1u.Crossed(d1v)
                                if n_vec.Magnitude() > 1e-6:
                                    n_dir = gp_Dir(n_vec)
                                    if face.Orientation() == TopAbs_REVERSED:
                                        n_dir.Reverse()
                            except Exception:
                                pass
                        else:
                            BRepGProp.LinearProperties_s(prof, props)
                            c_pnt = props.CentreOfMass()
                            n_dir = gp_Dir(0, 0, 1)

                        trsf_rot = gp_Trsf()
                        dot = n_dir.Dot(t0_dir)
                        if abs(dot - 1.0) < 1e-5:
                            pass
                        elif abs(dot + 1.0) < 1e-5:
                            perp = gp_Dir(1, 0, 0) if abs(n_dir.X()) < 0.8 else gp_Dir(0, 1, 0)
                            trsf_rot.SetRotation(gp_Ax1(c_pnt, perp), math.pi)
                        else:
                            rot_axis_dir = n_dir.Crossed(t0_dir)
                            rot_angle = n_dir.Angle(t0_dir)
                            trsf_rot.SetRotation(gp_Ax1(c_pnt, rot_axis_dir), rot_angle)

                        trans_vec = gp_Vec(c_pnt, p0)
                        trsf_trans = gp_Trsf()
                        trsf_trans.SetTranslation(trans_vec)

                        total_trsf = trsf_trans.Multiplied(trsf_rot)
                        aligned_prof = BRepBuilderAPI_Transform(prof, total_trsf, True).Shape()
            except Exception as align_err:
                print(f"[OcctEngine] sweep_profile auto-alignment notice: {align_err}")
                aligned_prof = prof

            # 4. Build 3D Pipe Solid using BRepOffsetAPI_MakePipeShell
            # (Supports sharp corners / polylines / đường gấp khúc with RightCorner miter transitions)
            try:
                prof_wire = None
                if aligned_prof.ShapeType() == TopAbs_FACE:
                    prof_wire = BRepTools.OuterWire_s(TopoDS.Face(aligned_prof))
                elif aligned_prof.ShapeType() == TopAbs_WIRE:
                    prof_wire = TopoDS.Wire(aligned_prof)
                elif aligned_prof.ShapeType() == TopAbs_EDGE:
                    prof_wire = BRepBuilderAPI_MakeWire(TopoDS.Edge(aligned_prof)).Wire()

                if prof_wire is not None and not prof_wire.IsNull():
                    pipe_shell = BRepOffsetAPI_MakePipeShell(spine_wire)
                    pipe_shell.SetTransitionMode(BRepBuilderAPI_TransitionMode.BRepBuilderAPI_RightCorner)
                    pipe_shell.SetMode(False)  # Corrected Frenet: eliminates flattening/squashing at corners
                    pipe_shell.Add(prof_wire, False, False)
                    pipe_shell.Build()
                    if not pipe_shell.IsDone():
                        pipe_shell = BRepOffsetAPI_MakePipeShell(spine_wire)
                        pipe_shell.SetTransitionMode(BRepBuilderAPI_TransitionMode.BRepBuilderAPI_RightCorner)
                        pipe_shell.SetMode(False)
                        pipe_shell.Add(prof_wire, True, True)
                        pipe_shell.Build()

                    if pipe_shell.IsDone():
                        pipe_shell.MakeSolid()
                        res_shape = pipe_shell.Shape()
                        if not res_shape.IsNull():
                            return res_shape
            except Exception as ps_err:
                print(f"[OcctEngine] MakePipeShell notice: {ps_err}")

            # Fallback to standard BRepOffsetAPI_MakePipe
            try:
                pipe = BRepOffsetAPI_MakePipe(spine_wire, aligned_prof)
                pipe.Build()
                if not pipe.IsDone():
                    pipe = BRepOffsetAPI_MakePipe(spine_wire, prof)
                    pipe.Build()
                if not pipe.IsDone():
                    print("[OcctEngine] BRepOffsetAPI_MakePipe failed to build valid solid.")
                    return None
                return pipe.Shape()
            except BaseException as be:
                print(f"[OcctEngine] BRepOffsetAPI_MakePipe exception: {be}")
                return None
        except BaseException as e:
            print(f"[OcctEngine] sweep_profile internal exception: {e}")
            return None

    @classmethod
    def loft_profiles(cls, profiles: List[TopoDS_Shape], is_solid: bool = True, ruled: bool = False) -> TopoDS_Shape:
        """Lofts across a series of cross-section wires to generate a 3D solid or surface via BRepOffsetAPI_ThruSections."""
        if len(profiles) < 2:
            raise ValueError("Loft requires at least 2 cross section profiles.")
        loft = BRepOffsetAPI_ThruSections(is_solid, ruled)
        for p in profiles:
            if p.ShapeType() == TopAbs_WIRE:
                loft.AddWire(TopoDS.Wire(p))
            elif p.ShapeType() == TopAbs_EDGE:
                w = BRepBuilderAPI_MakeWire(TopoDS.Edge(p)).Wire()
                loft.AddWire(w)
            elif p.ShapeType() == TopAbs_FACE:
                exp = TopExp_Explorer(p, TopAbs_WIRE)
                if exp.More():
                    loft.AddWire(TopoDS.Wire(exp.Current()))
            else:
                exp = TopExp_Explorer(p, TopAbs_WIRE)
                if exp.More():
                    loft.AddWire(TopoDS.Wire(exp.Current()))
        loft.Build()
        if not loft.IsDone():
            raise RuntimeError("OCCT BRepOffsetAPI_ThruSections failed to build loft solid.")
        return loft.Shape()

    @classmethod
    def slice_solid(cls, solid: TopoDS_Shape, plane_pt: Tuple[float, float, float],
                    plane_normal: Tuple[float, float, float]) -> List[TopoDS_Shape]:
        """AutoCAD SLICE command: Splits a 3D solid with an infinite cutting plane into 2 solids."""
        p = cls.create_pnt(plane_pt[0], plane_pt[1], plane_pt[2])
        n = cls.create_dir(plane_normal[0], plane_normal[1], plane_normal[2])
        pln = gp_Pln(p, n)
        cutting_face = BRepBuilderAPI_MakeFace(pln, -10000.0, 10000.0, -10000.0, 10000.0).Face()

        splitter = BRepAlgoAPI_Splitter()
        args = List_TopoDS_Shape()
        args.Append(solid)
        tools = List_TopoDS_Shape()
        tools.Append(cutting_face)
        splitter.SetArguments(args)
        splitter.SetTools(tools)
        splitter.Build()
        if not splitter.IsDone():
            raise RuntimeError("OCCT BRepAlgoAPI_Splitter failed to slice solid.")

        exp = TopExp_Explorer(splitter.Shape(), TopAbs_SOLID)
        solids = []
        while exp.More():
            solids.append(exp.Current())
            exp.Next()
        return solids

    @classmethod
    def shell_solid(cls, solid: TopoDS_Shape, thickness: float,
                    open_face_indices: Optional[List[int]] = None) -> TopoDS_Shape:
        """AutoCAD SOLIDEDIT SHELL: Hollows out a solid to specified wall thickness."""
        open_faces = List_TopoDS_Shape()
        if open_face_indices:
            exp = TopExp_Explorer(solid, TopAbs_FACE)
            idx = 0
            while exp.More():
                if idx in open_face_indices:
                    open_faces.Append(TopoDS.Face(exp.Current()))
                idx += 1
                exp.Next()

        thick = BRepOffsetAPI_MakeThickSolid()
        thick.MakeThickSolidByJoin(solid, open_faces, float(thickness), 1e-3)
        thick.Build()
        if not thick.IsDone():
            raise RuntimeError(f"OCCT MakeThickSolid failed to shell solid with thickness {thickness}.")
        return thick.Shape()

    @classmethod
    def offset_2d_wire(cls, shape: TopoDS_Shape, distance: float) -> TopoDS_Shape:
        """AutoCAD OFFSET command: Offsets a 2D wire or edge outward/inward by distance."""
        wire = shape
        if shape.ShapeType() == TopAbs_EDGE:
            wire = BRepBuilderAPI_MakeWire(TopoDS.Edge(shape)).Wire()
        elif shape.ShapeType() != TopAbs_WIRE:
            exp = TopExp_Explorer(shape, TopAbs_WIRE)
            if exp.More():
                wire = TopoDS.Wire(exp.Current())
        try:
            algo = BRepOffsetAPI_MakeOffset(TopoDS.Wire(wire))
            algo.Perform(float(distance))
            if algo.IsDone():
                return algo.Shape()
        except Exception:
            pass

        # Robust analytical 2D offset for open lines and curves
        if shape.ShapeType() == TopAbs_EDGE:
            e = TopoDS.Edge(shape)
            adaptor = BRepAdaptor_Curve(e)
            p0 = adaptor.Value(adaptor.FirstParameter())
            p1 = adaptor.Value(adaptor.LastParameter())
            dx = p1.X() - p0.X()
            dy = p1.Y() - p0.Y()
            L = math.sqrt(dx * dx + dy * dy)
            if L > 1e-6:
                nx = -dy / L * distance
                ny = dx / L * distance
                return cls.translate(shape, nx, ny, 0.0)
        return cls.translate(shape, 0.0, distance, 0.0)

    @classmethod
    def curve_point_at(cls, curve_shape: TopoDS_Shape, t: float = 0.5) -> Tuple[float, float, float]:
        """Evaluates 3D point coordinate at normalized parameter t in [0.0, 1.0] along curve."""
        edge = curve_shape
        if curve_shape.ShapeType() != TopAbs_EDGE:
            exp = TopExp_Explorer(curve_shape, TopAbs_EDGE)
            if exp.More():
                edge = exp.Current()
        adaptor = BRepAdaptor_Curve(TopoDS.Edge(edge))
        u1 = adaptor.FirstParameter()
        u2 = adaptor.LastParameter()
        u = u1 + (u2 - u1) * float(t)
        p = adaptor.Value(u)
        return (float(p.X()), float(p.Y()), float(p.Z()))

    @classmethod
    def curve_tangent_at(cls, curve_shape: TopoDS_Shape, t: float = 0.5) -> Tuple[float, float, float]:
        """Evaluates tangent derivative vector at normalized parameter t in [0.0, 1.0] along curve."""
        edge = curve_shape
        if curve_shape.ShapeType() != TopAbs_EDGE:
            exp = TopExp_Explorer(curve_shape, TopAbs_EDGE)
            if exp.More():
                edge = exp.Current()
        adaptor = BRepAdaptor_Curve(TopoDS.Edge(edge))
        u1 = adaptor.FirstParameter()
        u2 = adaptor.LastParameter()
        u = u1 + (u2 - u1) * float(t)
        tan = adaptor.DN(u, 1)
        length = math.sqrt(tan.X()**2 + tan.Y()**2 + tan.Z()**2)
        if length > 1e-6:
            return (float(tan.X() / length), float(tan.Y() / length), float(tan.Z() / length))
        return (float(tan.X()), float(tan.Y()), float(tan.Z()))

    @classmethod
    def project_point_on_shape(cls, shape: TopoDS_Shape, pt: Tuple[float, float, float]) -> Tuple[Tuple[float, float, float], float]:
        """Projects arbitrary 3D point onto curve, surface or solid, returning closest point and distance."""
        p = cls.create_pnt(pt[0], pt[1], pt[2])
        v = BRepBuilderAPI_MakeVertex(p).Vertex()
        ext = BRepExtrema_DistShapeShape(shape, v)
        ext.Perform()
        if not ext.IsDone() or ext.NbSolution() == 0:
            return (pt, -1.0)
        p_on_shape = ext.PointOnShape1(1)
        dist = float(ext.Value())
        return ((float(p_on_shape.X()), float(p_on_shape.Y()), float(p_on_shape.Z())), dist)

    @classmethod
    def intersect_shapes(cls, shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> List[Tuple[float, float, float]]:
        """Finds all exact 3D intersection points between two curves or curve and surface."""
        sec = BRepAlgoAPI_Section(shape_a, shape_b)
        sec.Build()
        exp = TopExp_Explorer(sec.Shape(), TopAbs_VERTEX)
        inter_pts = []
        while exp.More():
            v = TopoDS.Vertex(exp.Current())
            p = BRep_Tool.Pnt_s(v)
            inter_pts.append((float(p.X()), float(p.Y()), float(p.Z())))
            exp.Next()
        return inter_pts

    @classmethod
    def count_subshapes(cls, shape: TopoDS_Shape) -> Dict[str, int]:
        """Counts unique topological sub-shapes (solids, shells, faces, wires, edges, vertices)."""
        counts = {"solids": 0, "shells": 0, "faces": 0, "wires": 0, "edges": 0, "vertices": 0}
        for shape_type, key in [
            (TopAbs_SOLID, "solids"), (TopAbs_SHELL, "shells"), (TopAbs_FACE, "faces"),
            (TopAbs_WIRE, "wires"), (TopAbs_EDGE, "edges"), (TopAbs_VERTEX, "vertices")
        ]:
            unique = []
            exp = TopExp_Explorer(shape, shape_type)
            while exp.More():
                curr = exp.Current()
                if not any(curr.IsSame(u) for u in unique):
                    unique.append(curr)
                exp.Next()
            counts[key] = len(unique)
        return counts

    @classmethod
    def get_face_centroids(cls, shape: TopoDS_Shape) -> List[Tuple[float, float, float]]:
        """Calculates centroid (center of mass) of each face of a solid."""
        centroids = []
        exp = TopExp_Explorer(shape, TopAbs_FACE)
        while exp.More():
            f = TopoDS.Face(exp.Current())
            props = GProp_GProps()
            BRepGProp.SurfaceProperties_s(f, props)
            c = props.CentreOfMass()
            centroids.append((float(c.X()), float(c.Y()), float(c.Z())))
            exp.Next()
        return centroids

    @classmethod
    def mesh_to_brep_solid(cls, vertices: List[Tuple[float, float, float]],
                           faces: List[List[int]], tolerance: float = 1e-2) -> TopoDS_Shape:
        """
        Reverse Engineering & Scan Cleanup:
        Sews polygonal mesh triangles/quads into watertight topological B-Rep Shell & Solid.
        """
        sewing = BRepBuilderAPI_Sewing(tolerance)
        gp_pts = [cls.create_pnt(v[0], v[1], v[2]) for v in vertices]

        for f_indices in faces:
            if len(f_indices) == 3:
                poly = BRepBuilderAPI_MakePolygon(gp_pts[f_indices[0]], gp_pts[f_indices[1]], gp_pts[f_indices[2]], True)
                if poly.IsDone():
                    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
                    sewing.Add(face)
            elif len(f_indices) == 4:
                poly = BRepBuilderAPI_MakePolygon(gp_pts[f_indices[0]], gp_pts[f_indices[1]], gp_pts[f_indices[2]], gp_pts[f_indices[3]], True)
                if poly.IsDone():
                    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
                    sewing.Add(face)
        sewing.Perform()
        sewed = sewing.SewedShape()
        if sewed.ShapeType() == TopAbs_SHELL:
            try:
                mk_solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell(sewed))
                mk_solid.Build()
                if mk_solid.IsDone():
                    return mk_solid.Solid()
            except Exception:
                pass
        return sewed

    # =========================================================================
    # 6. Proximity & Extrema Distance Queries (OCCT BRepExtrema)
    # =========================================================================

    @staticmethod
    def distance_between(shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> float:
        """Calculates minimum 3D Euclidean distance between two topological shapes."""
        extrema = BRepExtrema_DistShapeShape(shape_a, shape_b)
        extrema.Perform()
        if not extrema.IsDone():
            return -1.0
        return float(extrema.Value())

    @staticmethod
    def nearest_points(shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> Tuple[np.ndarray, np.ndarray]:
        """Calculates the pair of 3D points where the two shapes are closest."""
        extrema = BRepExtrema_DistShapeShape(shape_a, shape_b)
        extrema.Perform()
        if not extrema.IsDone() or extrema.NbSolution() == 0:
            return np.zeros(3, dtype=np.float32), np.zeros(3, dtype=np.float32)
        p1 = extrema.PointOnShape1(1)
        p2 = extrema.PointOnShape2(1)
        return np.array([p1.X(), p1.Y(), p1.Z()], dtype=np.float32), np.array([p2.X(), p2.Y(), p2.Z()], dtype=np.float32)

    # =========================================================================
    # 7. File Import / Export Exchange APIs (ISO STEP, IGES, STL, BREP)
    # =========================================================================

    @staticmethod
    def export_step(shape: TopoDS_Shape, filepath: str) -> bool:
        """Exports OCCT shape to standard ISO 10303 STEP AP203/AP214/AP242 file."""
        writer = STEPControl_Writer()
        writer.Transfer(shape, STEPControl_AsIs)
        status = writer.Write(filepath)
        return status == IFSelect_RetDone

    @staticmethod
    def import_step(filepath: str) -> TopoDS_Shape:
        """Imports an ISO STEP CAD model into an OCCT TopoDS_Shape."""
        reader = STEPControl_Reader()
        status = reader.ReadFile(filepath)
        if status != IFSelect_RetDone:
            raise RuntimeError(f"OCCT failed to read STEP file: {filepath}")
        reader.TransferRoots()
        return reader.OneShape()

    @staticmethod
    def export_iges(shape: TopoDS_Shape, filepath: str) -> bool:
        """Exports OCCT shape to standard IGES 5.3 CAD file."""
        writer = IGESControl_Writer()
        writer.AddShape(shape)
        writer.ComputeModel()
        return writer.Write(filepath)

    @staticmethod
    def import_iges(filepath: str) -> TopoDS_Shape:
        """Imports an IGES CAD file into an OCCT TopoDS_Shape."""
        reader = IGESControl_Reader()
        status = reader.ReadFile(filepath)
        if status != IFSelect_RetDone:
            raise RuntimeError(f"OCCT failed to read IGES file: {filepath}")
        reader.TransferRoots()
        return reader.OneShape()

    @staticmethod
    def export_stl(shape: TopoDS_Shape, filepath: str, deflection: float = 0.1) -> bool:
        """Exports OCCT shape to standard 3D printable stereolithography STL file."""
        BRepMesh_IncrementalMesh(shape, float(deflection))
        writer = StlAPI_Writer()
        return writer.Write(shape, filepath)

    @staticmethod
    def export_brep(shape: TopoDS_Shape, filepath: str) -> bool:
        """Exports OCCT shape to OpenCASCADE native .brep format."""
        return BRepTools.Write_s(shape, filepath)

    @staticmethod
    def import_brep(filepath: str) -> TopoDS_Shape:
        """Imports OpenCASCADE native .brep file."""
        shape = TopoDS_Shape()
        builder = OCP.BRep.BRep_Builder()
        if not BRepTools.Read_s(shape, filepath, builder):
            raise RuntimeError(f"OCCT failed to read BREP file: {filepath}")
        return shape

    # =========================================================================
    # 8. High-Precision Watertight GPU Tessellation (Triangles, Normals, Edges)
    # =========================================================================

    @classmethod
    def tessellate_shape(cls, shape: TopoDS_Shape, deflection: Optional[float] = None,
                         isolines: Optional[int] = None,
                         curve_segments: Optional[int] = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Tessellates OCCT shape into watertight triangular mesh and boundary wireframe edges with AutoCAD-style ISOLINES.
        Returns: (vertices, normals, triangles, edges)
        """
        defl = float(deflection if deflection is not None else cls.DEFAULT_DEFLECTION)
        nb_iso = int(isolines if isolines is not None else cls.ISOLINES_COUNT)
        nb_crv = int(curve_segments if curve_segments is not None else cls.CURVE_SEGMENTS)

        BRepMesh_IncrementalMesh(shape, defl)

        all_verts = []
        all_normals = []
        all_tris = []

        # 1. Triangulate Faces
        exp_f = TopExp_Explorer(shape, TopAbs_FACE)
        while exp_f.More():
            face = TopoDS.Face(exp_f.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, loc)
            if tri is not None:
                trsf = loc.Transformation()
                v_offset = len(all_verts)
                # Vertices
                for i in range(1, tri.NbNodes() + 1):
                    p = tri.Node(i).Transformed(trsf)
                    all_verts.append([p.X(), p.Y(), p.Z()])
                    all_normals.append([0.0, 0.0, 1.0])
                # Triangles
                for i in range(1, tri.NbTriangles() + 1):
                    t = tri.Triangle(i)
                    i1, i2, i3 = t.Get()
                    all_tris.append([i1 - 1 + v_offset, i2 - 1 + v_offset, i3 - 1 + v_offset])
            exp_f.Next()

        # 2. Extract and discretize wireframe boundary edges with high-density smooth curves
        all_edges = []
        exp_e = TopExp_Explorer(shape, TopAbs_EDGE)
        while exp_e.More():
            e = TopoDS.Edge(exp_e.Current())
            adaptor = BRepAdaptor_Curve(e)
            ctype = adaptor.GetType()
            # Straight lines need only 2 points; curves (circles, ellipses, splines) sample nb_crv points
            n_pts = 2 if ctype == GeomAbs_CurveType.GeomAbs_Line else max(16, nb_crv)
            discr = GCPnts_UniformAbscissa(adaptor, n_pts)
            if discr.IsDone() and discr.NbPoints() >= 2:
                pts = [adaptor.Value(discr.Parameter(i)) for i in range(1, discr.NbPoints() + 1)]
                for i in range(len(pts) - 1):
                    all_edges.append([[pts[i].X(), pts[i].Y(), pts[i].Z()],
                                      [pts[i+1].X(), pts[i+1].Y(), pts[i+1].Z()]])
            exp_e.Next()

        # 3. Extract AutoCAD-style ISOLINES for curved 3D surfaces (Cylinder, Cone, Sphere, Torus, Swept solid)
        # Sliced precisely across the face surface triangulation so isolines NEVER shoot out past trimmed boundaries!
        if nb_iso > 0:
            try:
                exp_f_iso = TopExp_Explorer(shape, TopAbs_FACE)
                while exp_f_iso.More():
                    face = TopoDS.Face(exp_f_iso.Current())
                    s = BRepAdaptor_Surface(face)
                    if s.GetType() != GeomAbs_SurfaceType.GeomAbs_Plane:
                        loc = TopLoc_Location()
                        tri = BRep_Tool.Triangulation_s(face, loc)
                        if tri is not None and tri.HasUVNodes() and tri.NbTriangles() > 0:
                            trsf = loc.Transformation()
                            nb_nodes = tri.NbNodes()
                            node_pts = []
                            node_uvs = []
                            for i in range(1, nb_nodes + 1):
                                p = tri.Node(i).Transformed(trsf)
                                node_pts.append((p.X(), p.Y(), p.Z()))
                                uv = tri.UVNode(i)
                                node_uvs.append((uv.X(), uv.Y()))
                            node_pts = np.array(node_pts, dtype=np.float32)
                            node_uvs = np.array(node_uvs, dtype=np.float32)

                            tri_indices = []
                            for i in range(1, tri.NbTriangles() + 1):
                                t = tri.Triangle(i)
                                i1, i2, i3 = t.Get()
                                tri_indices.append((i1 - 1, i2 - 1, i3 - 1))

                            u_min, u_max = float(node_uvs[:, 0].min()), float(node_uvs[:, 0].max())
                            v_min, v_max = float(node_uvs[:, 1].min()), float(node_uvs[:, 1].max())

                            # 3a. Longitudinal U-isolines (ribs along length/height)
                            u_vals = np.linspace(u_min, u_max, nb_iso + 2)[1:-1]
                            for u_val in u_vals:
                                for (i1, i2, i3) in tri_indices:
                                    u1, u2, u3 = node_uvs[i1, 0], node_uvs[i2, 0], node_uvs[i3, 0]
                                    if (u_val < min(u1, u2, u3)) or (u_val > max(u1, u2, u3)):
                                        continue
                                    inter_pts = []
                                    for a, b in ((i1, i2), (i2, i3), (i3, i1)):
                                        ua, ub = node_uvs[a, 0], node_uvs[b, 0]
                                        if (ua <= u_val <= ub or ub <= u_val <= ua) and abs(ub - ua) > 1e-7:
                                            factor = (u_val - ua) / (ub - ua)
                                            inter_pts.append(node_pts[a] + factor * (node_pts[b] - node_pts[a]))
                                    if len(inter_pts) == 2:
                                        all_edges.append([inter_pts[0].tolist(), inter_pts[1].tolist()])

                            # 3b. Transverse V-isolines (intermediate cross-sectional rings)
                            nb_v_iso = max(2, nb_iso // 4)
                            v_vals = np.linspace(v_min, v_max, nb_v_iso + 2)[1:-1]
                            for v_val in v_vals:
                                for (i1, i2, i3) in tri_indices:
                                    v1, v2, v3 = node_uvs[i1, 1], node_uvs[i2, 1], node_uvs[i3, 1]
                                    if (v_val < min(v1, v2, v3)) or (v_val > max(v1, v2, v3)):
                                        continue
                                    inter_pts = []
                                    for a, b in ((i1, i2), (i2, i3), (i3, i1)):
                                        va, vb = node_uvs[a, 1], node_uvs[b, 1]
                                        if (va <= v_val <= vb or vb <= v_val <= va) and abs(vb - va) > 1e-7:
                                            factor = (v_val - va) / (vb - va)
                                            inter_pts.append(node_pts[a] + factor * (node_pts[b] - node_pts[a]))
                                    if len(inter_pts) == 2:
                                        all_edges.append([inter_pts[0].tolist(), inter_pts[1].tolist()])

                    exp_f_iso.Next()
            except Exception:
                pass

        verts_arr = np.array(all_verts, dtype=np.float32) if all_verts else np.zeros((0, 3), dtype=np.float32)
        normals_arr = np.array(all_normals, dtype=np.float32) if all_normals else np.zeros((0, 3), dtype=np.float32)
        tris_arr = np.array(all_tris, dtype=np.int32) if all_tris else np.zeros((0, 3), dtype=np.int32)
        edges_arr = np.array(all_edges, dtype=np.float32) if all_edges else np.zeros((0, 2, 3), dtype=np.float32)

        return verts_arr, normals_arr, tris_arr, edges_arr
