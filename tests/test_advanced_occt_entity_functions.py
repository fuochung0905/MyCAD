# -*- coding: utf-8 -*-
"""
Test Suite: Advanced OpenCASCADE Technology (OCCT) Entity Functions
Verifies:
1. Curve evaluation: occt_point_at(t), occt_tangent_at(t)
2. Curve proximity: occt_project_point(pt)
3. 2D/3D Curve & Entity Intersection: occt_intersect(other)
4. 2D Wire / Curve Offset: occt_offset_2d(distance) (AutoCAD OFFSET)
5. Topological sub-shape enumeration: occt_subshapes()
6. 3D Solid Slicing: occt_slice(plane_pt, plane_normal) (AutoCAD SLICE)
7. 3D Solid Shelling / Hollowing: occt_shell(thickness) (AutoCAD SHELL)
8. 3D Solid Sweeping: AcDb3dSolid.occt_sweep(profile, spine) (AutoCAD SWEEP)
9. 3D Solid Lofting: AcDb3dSolid.occt_loft(profiles) (AutoCAD LOFT)
10. Face centroid extraction: occt_face_centers()
11. Scan Mesh Reverse Engineering: AcDbSubDMesh.occt_to_brep_solid() & occt_mesh_to_step()
"""

import sys
import os
import math
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.entities import (
    AcDbLine, AcDbCircle, AcDbArc, AcDbPolyline, AcDb3dSolid, AcDbSubDMesh
)
from core.occt_api import is_occt_available, OcctEngine


def test_curve_point_and_tangent():
    """Verify occt_point_at and occt_tangent_at along curve entities."""
    line = AcDbLine((0, 0, 0), (100, 50, 0))
    mid = line.occt_point_at(0.5)
    assert abs(mid[0] - 50.0) < 1e-3
    assert abs(mid[1] - 25.0) < 1e-3

    tan = line.occt_tangent_at(0.5)
    # Unit tangent vector along (100, 50, 0)
    expected_tan_x = 100.0 / math.sqrt(100**2 + 50**2)
    assert abs(tan[0] - expected_tan_x) < 1e-3


def test_curve_project_point():
    """Verify projecting an arbitrary point onto entity curve."""
    line = AcDbLine((0, 0, 0), (100, 0, 0))
    proj_pt, dist = line.occt_project_point((45.0, 30.0, 0.0))
    assert abs(proj_pt[0] - 45.0) < 1e-3
    assert abs(proj_pt[1] - 0.0) < 1e-3
    assert abs(dist - 30.0) < 1e-3


def test_entity_intersection():
    """Verify 3D intersection between entities."""
    line1 = AcDbLine((0, 20, 0), (100, 20, 0))
    line2 = AcDbLine((40, -50, 0), (40, 50, 0))
    pts = line1.occt_intersect(line2)
    assert len(pts) >= 1
    assert abs(pts[0][0] - 40.0) < 1e-2
    assert abs(pts[0][1] - 20.0) < 1e-2


def test_offset_2d():
    """Verify AutoCAD OFFSET command via occt_offset_2d."""
    line = AcDbLine((0, 0, 0), (50, 0, 0))
    offset_ent = line.occt_offset_2d(5.0)
    assert isinstance(offset_ent, AcDb3dSolid)
    assert offset_ent.to_occt_shape() is not None


def test_topological_subshapes():
    """Verify counting sub-shapes on 3D solid and curves."""
    box = AcDb3dSolid(solid_type="Box", dx=10.0, dy=10.0, dz=10.0)
    counts = box.occt_subshapes()
    assert counts["solids"] >= 1
    assert counts["faces"] == 6
    assert counts["edges"] == 12
    assert counts["vertices"] == 8


def test_autocad_slice():
    """Verify AutoCAD SLICE command (cutting 3D solid with plane into 2 solids)."""
    box = AcDb3dSolid(solid_type="Box", dx=20.0, dy=20.0, dz=20.0)
    # Cut box through center x=10 with normal (1, 0, 0)
    split_solids = box.occt_slice(plane_pt=(10.0, 0.0, 0.0), plane_normal=(1.0, 0.0, 0.0))
    assert len(split_solids) == 2
    vol1 = split_solids[0].occt_volume()
    vol2 = split_solids[1].occt_volume()
    assert abs(vol1 + vol2 - 8000.0) < 1e-1
    assert abs(vol1 - 4000.0) < 1e-1


def test_autocad_shell():
    """Verify AutoCAD SOLIDEDIT SHELL (hollowing out a solid)."""
    box = AcDb3dSolid(solid_type="Box", dx=30.0, dy=30.0, dz=30.0)
    shelled = box.occt_shell(thickness=-2.0, open_face_indices=[0])
    assert isinstance(shelled, AcDb3dSolid)
    assert shelled.occt_volume() < box.occt_volume()


def test_autocad_sweep():
    """Verify AutoCAD SWEEP command (sweeping profile along path spine)."""
    spine = AcDbLine((0, 0, 0), (0, 0, 60.0))
    circ = AcDbCircle(center=(0, 0, 0), radius=5.0)
    swept = AcDb3dSolid.occt_sweep(circ, spine)
    assert isinstance(swept, AcDb3dSolid)
    expected_vol = math.pi * (5.0**2) * 60.0
    assert abs(swept.occt_volume() - expected_vol) < 1e-1


def test_autocad_loft():
    """Verify AutoCAD LOFT command across cross sections."""
    circ1 = AcDbCircle(center=(0, 0, 0), radius=10.0)
    circ2 = AcDbCircle(center=(0, 0, 30.0), radius=5.0)
    lofted = AcDb3dSolid.occt_loft([circ1, circ2], is_solid=True)
    assert isinstance(lofted, AcDb3dSolid)
    assert lofted.occt_volume() > 0.0


def test_face_centers():
    """Verify extraction of face centroids on 3D solid."""
    box = AcDb3dSolid(solid_type="Box", dx=20.0, dy=20.0, dz=20.0)
    centers = box.occt_face_centers()
    assert len(centers) == 6


def test_mesh_to_step_reverse_engineering():
    """Verify Reverse Engineering: polygonal scan mesh -> B-Rep solid -> STEP export."""
    # 8 vertices of a 10x10x10 cube
    verts = [
        (0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0),
        (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)
    ]
    # 6 quad faces
    faces = [
        [0, 1, 2, 3],
        [4, 7, 6, 5],
        [0, 4, 5, 1],
        [2, 6, 7, 3],
        [0, 3, 7, 4],
        [1, 5, 6, 2]
    ]
    mesh_ent = AcDbSubDMesh(vertices=verts, faces=faces)
    solid = mesh_ent.occt_to_brep_solid()
    assert isinstance(solid, AcDb3dSolid)
    assert abs(abs(solid.occt_volume()) - 1000.0) < 1e-2

    step_path = os.path.join(os.path.dirname(__file__), "..", "scratch", "reconstructed_mesh.step")
    ok = mesh_ent.occt_mesh_to_step(step_path)
    assert ok is True
    assert os.path.exists(step_path)
    assert os.path.getsize(step_path) > 100


if __name__ == "__main__":
    tests = [
        test_curve_point_and_tangent,
        test_curve_project_point,
        test_entity_intersection,
        test_offset_2d,
        test_topological_subshapes,
        test_autocad_slice,
        test_autocad_shell,
        test_autocad_sweep,
        test_autocad_loft,
        test_face_centers,
        test_mesh_to_step_reverse_engineering,
    ]
    for t in tests:
        print(f"Running {t.__name__}...")
        t()
        print(f"  {t.__name__} PASSED")
    print("\nAll 11 Advanced OCCT Entity Function tests PASSED successfully!")
