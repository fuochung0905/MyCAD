# -*- coding: utf-8 -*-
"""
Test Suite: OpenCASCADE Technology (OCCT) Entity APIs
Verifies that all CAD entities have rich, native OCCT APIs for:
- B-Rep Shape Conversion (TopoDS_Shape)
- High-precision evaluations (length, area, volume, centroid, AABB)
- Boolean CSG Operations (Union, Difference, Intersection)
- Feature Operations (Fillet, Chamfer, Extrude, Revolve, Section)
- Proximity & Distance Queries (Extrema)
- ISO STEP, IGES, STL, BREP Export & Import
- Watertight BRepMesh Tessellation for OpenGL Viewport
"""

import sys
import os
import math
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.entities import (
    AcDbLine, AcDbCircle, AcDbArc, AcDbPolyline, AcDb3dSolid, EntityFactory
)
from core.occt_api import is_occt_available, OcctEngine
from core.document import CADDocument


def test_occt_availability():
    """Verify OpenCASCADE Technology (OCCT) is loaded and functional."""
    assert is_occt_available(), "OCCT must be available!"


def test_line_occt_apis():
    """Verify OCCT APIs on AcDbLine."""
    line = AcDbLine((0, 0, 0), (30, 40, 0))

    # 1. to_occt_shape
    shape = line.to_occt_shape()
    assert shape is not None

    # 2. occt_length
    l = line.occt_length()
    assert abs(l - 50.0) < 1e-4

    # 3. occt_extrude -> Creates 3D face
    extruded_face = line.occt_extrude((0, 0, 20))
    assert isinstance(extruded_face, AcDb3dSolid)
    assert abs(extruded_face.occt_area() - 1000.0) < 1e-3  # 50 * 20 = 1000


def test_circle_occt_apis():
    """Verify OCCT APIs on AcDbCircle."""
    circ = AcDbCircle((0, 0, 0), radius=15.0)

    # 1. occt_length (circumference)
    circ_len = circ.occt_length()
    assert abs(circ_len - 2.0 * math.pi * 15.0) < 1e-3

    # 2. occt_extrude -> Creates 3D solid Cylinder
    cyl_solid = circ.occt_extrude((0, 0, 50.0))
    assert isinstance(cyl_solid, AcDb3dSolid)
    expected_vol = math.pi * 15.0 * 15.0 * 50.0
    assert abs(cyl_solid.occt_volume() - expected_vol) < 1e-1

    # 3. occt_bounding_box
    bb_min, bb_max = circ.occt_bounding_box()
    assert abs(bb_min[0] - (-15.0)) < 1e-2
    assert abs(bb_max[0] - 15.0) < 1e-2


def test_3d_solid_occt_evaluations():
    """Verify exact volume, centroid, and bounding box on AcDb3dSolid."""
    box = AcDb3dSolid(solid_type="Box", dx=10.0, dy=20.0, dz=30.0)

    # Volume
    vol = box.occt_volume()
    assert abs(vol - 6000.0) < 1e-4

    # Center of mass (centroid)
    cx, cy, cz = box.occt_center_of_mass()
    assert abs(cx - 5.0) < 1e-3
    assert abs(cy - 10.0) < 1e-3
    assert abs(cz - 15.0) < 1e-3

    # Bounding Box
    bb_min, bb_max = box.occt_bounding_box()
    assert abs(bb_min[0]) < 1e-3 and abs(bb_min[1]) < 1e-3 and abs(bb_min[2]) < 1e-3
    assert abs(bb_max[0] - 10.0) < 1e-3 and abs(bb_max[1] - 20.0) < 1e-3 and abs(bb_max[2] - 30.0) < 1e-3


def test_boolean_operations():
    """Verify OCCT Boolean Union (Fuse), Difference (Cut), and Intersection (Common)."""
    box = AcDb3dSolid(solid_type="Box", dx=20.0, dy=20.0, dz=20.0)
    cyl = AcDb3dSolid(solid_type="Cylinder", radius=5.0, height=30.0, position=(10.0, 10.0, -5.0))

    # 1. Union (Fuse)
    fused = box.occt_fuse(cyl)
    assert isinstance(fused, AcDb3dSolid)
    assert fused.occt_volume() > box.occt_volume()

    # 2. Difference (Cut)
    cut = box.occt_cut(cyl)
    assert isinstance(cut, AcDb3dSolid)
    assert cut.occt_volume() < box.occt_volume()

    # 3. Intersection (Common)
    common = box.occt_common(cyl)
    assert isinstance(common, AcDb3dSolid)
    assert 0 < common.occt_volume() < box.occt_volume()


def test_fillet_and_chamfer():
    """Verify OCCT edge rounding (Fillet) and beveling (Chamfer)."""
    box = AcDb3dSolid(solid_type="Box", dx=30.0, dy=30.0, dz=30.0)

    # 1. Fillet
    filleted = box.occt_fillet(radius=2.0)
    assert isinstance(filleted, AcDb3dSolid)
    assert filleted.occt_volume() < box.occt_volume()  # Material removed at corners

    # 2. Chamfer
    chamfered = box.occt_chamfer(distance=1.5)
    assert isinstance(chamfered, AcDb3dSolid)
    assert chamfered.occt_volume() < box.occt_volume()


def test_section_cutting():
    """Verify OCCT planar section cutting."""
    box = AcDb3dSolid(solid_type="Box", dx=40.0, dy=40.0, dz=40.0)
    sec_shape = box.occt_section(plane_pt=(0, 0, 20), plane_normal=(0, 0, 1))
    sec_len = OcctEngine.get_length(sec_shape)
    assert abs(sec_len - 160.0) < 1e-2  # 4 * 40 = 160.0 perimeter


def test_distance_and_proximity():
    """Verify OCCT 3D Euclidean distance queries between entities."""
    box1 = AcDb3dSolid(solid_type="Box", dx=10.0, dy=10.0, dz=10.0, position=(0.0, 0.0, 0.0))
    box2 = AcDb3dSolid(solid_type="Box", dx=10.0, dy=10.0, dz=10.0, position=(100.0, 0.0, 0.0))

    dist = box1.occt_distance_to(box2)
    assert abs(dist - 90.0) < 1e-3  # 100 - 10 = 90.0

    p1, p2 = box1.occt_nearest_points(box2)
    assert abs(p1[0] - 10.0) < 1e-2
    assert abs(p2[0] - 100.0) < 1e-2


def test_step_iges_stl_exchange():
    """Verify exporting and importing ISO STEP, IGES, STL, and BREP files via OCCT."""
    box = AcDb3dSolid(solid_type="Box", dx=25.0, dy=35.0, dz=45.0)
    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "scratch")
    os.makedirs(tmp_dir, exist_ok=True)

    # 1. STEP Export & Import
    step_file = os.path.join(tmp_dir, "occt_test_model.step")
    ok_step = box.export_step(step_file)
    assert ok_step is True and os.path.exists(step_file)

    doc = CADDocument()
    imported_obj = EntityFactory.load_step_to_entity(doc, step_file)
    assert imported_obj is not None
    assert len(doc.objects) == 1

    # 2. IGES Export
    iges_file = os.path.join(tmp_dir, "occt_test_model.iges")
    ok_iges = box.export_iges(iges_file)
    assert ok_iges is True and os.path.exists(iges_file)

    # 3. STL Export
    stl_file = os.path.join(tmp_dir, "occt_test_model.stl")
    ok_stl = box.export_stl(stl_file, deflection=0.1)
    assert ok_stl is True and os.path.exists(stl_file)

    # 4. BREP Export & Import
    brep_file = os.path.join(tmp_dir, "occt_test_model.brep")
    ok_brep = box.export_brep(brep_file)
    assert ok_brep is True and os.path.exists(brep_file)

    imported_brep = EntityFactory.load_brep_to_entity(doc, brep_file)
    assert imported_brep is not None
    assert len(doc.objects) == 2


def test_occt_watertight_tessellation():
    """Verify OCCT BRepMesh generates watertight triangles and edges for GPU."""
    box = AcDb3dSolid(solid_type="Box", dx=10.0, dy=20.0, dz=30.0)
    mesh = box.occt_tessellate(deflection=0.1)

    assert len(mesh.vertices) > 0
    assert len(mesh.triangles) == 12  # Box has exactly 12 triangles
    assert len(mesh.edges) > 0        # Feature wireframe edges


if __name__ == "__main__":
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    for fn in tests:
        print(f"Running {fn.__name__}...")
        fn()
        print(f"  {fn.__name__} PASSED")
    print(f"\nAll {len(tests)} OpenCASCADE (OCCT) Entity API tests PASSED successfully!")
