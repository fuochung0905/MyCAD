# -*- coding: utf-8 -*-
"""
Tests for Native C++ Entity API methods and OCCT Geometry Integration in cad_entities_cpp.
Verifies that all API methods belong natively to C++ classes and can be called directly.
"""

import os
import sys
import math
import numpy as np

# Ensure MyCAD is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
mycad_dir = os.path.abspath(os.path.join(current_dir, ".."))
if mycad_dir not in sys.path:
    sys.path.insert(0, mycad_dir)

import cad_entities_cpp as ce
from core.occt_api import is_occt_available


def test_cpp_line_native_methods():
    print("Running test_cpp_line_native_methods...")
    line = ce.AcDbLine(ce.Vec3(0, 0, 0), ce.Vec3(100, 0, 0))
    
    # 1. Native length
    assert abs(line.length() - 100.0) < 1e-4, f"Expected length 100.0, got {line.length()}"
    
    # 2. Native pointAt
    p_mid = line.pointAt(0.5)
    assert abs(p_mid.x - 50.0) < 1e-4 and abs(p_mid.y) < 1e-4 and abs(p_mid.z) < 1e-4
    
    # 3. Native tangentAt
    tgt = line.tangentAt(0.5)
    assert abs(tgt.x - 1.0) < 1e-4 and abs(tgt.y) < 1e-4 and abs(tgt.z) < 1e-4
    
    # 4. Native projectPoint
    proj, dist = line.projectPoint(ce.Vec3(60, 25, 0))
    assert abs(proj.x - 60.0) < 1e-4 and abs(proj.y) < 1e-4
    assert abs(dist - 25.0) < 1e-4
    
    # 5. Native offset2d
    off = line.offset2d(10.0)
    assert isinstance(off, ce.AcDbLine)
    assert abs(off.length() - 100.0) < 1e-4
    assert abs(off.start.y - 10.0) < 1e-4 or abs(off.start.y + 10.0) < 1e-4
    
    # 6. Native intersect
    line2 = ce.AcDbLine(ce.Vec3(50, -50, 0), ce.Vec3(50, 50, 0))
    intersections = line.intersect(line2)
    assert len(intersections) == 1
    assert abs(intersections[0].x - 50.0) < 1e-4 and abs(intersections[0].y) < 1e-4
    
    # 7. Subshapes
    subs = line.subshapes()
    assert subs["edges"] == 1 and subs["vertices"] == 2
    
    print("  test_cpp_line_native_methods PASSED")


def test_cpp_circle_native_methods():
    print("Running test_cpp_circle_native_methods...")
    circle = ce.AcDbCircle(ce.Vec3(0, 0, 0), 10.0, ce.Vec3(0, 0, 1))
    
    # 1. Native area & circumference
    assert abs(circle.area() - (math.pi * 100.0)) < 1e-2
    assert abs(circle.circumference() - (2.0 * math.pi * 10.0)) < 1e-2
    
    # 2. Native pointAt
    p0 = circle.pointAt(0.0)
    assert abs(p0.x - 10.0) < 1e-4 and abs(p0.y) < 1e-4
    p_half = circle.pointAt(0.5)
    assert abs(p_half.x - (-10.0)) < 1e-4
    
    # 3. Native tangentAt
    tgt0 = circle.tangentAt(0.0)
    assert abs(tgt0.x) < 1e-4 and abs(tgt0.y - 1.0) < 1e-4
    
    # 4. Native projectPoint
    proj, dist = circle.projectPoint(ce.Vec3(25, 0, 0))
    assert abs(proj.x - 10.0) < 1e-4 and abs(proj.y) < 1e-4
    assert abs(dist - 15.0) < 1e-4
    
    # 5. Native offset2d
    off = circle.offset2d(5.0)
    assert isinstance(off, ce.AcDbCircle)
    assert abs(off.radius - 15.0) < 1e-4
    
    print("  test_cpp_circle_native_methods PASSED")


def test_cpp_3dsolid_native_evaluations():
    print("Running test_cpp_3dsolid_native_evaluations...")
    box = ce.AcDb3dSolid("Box", 20.0, 30.0, 40.0)
    
    # 1. Native volume & area & COM
    assert abs(box.volume() - 24000.0) < 1e-2
    # Area = 2*(20*30 + 20*40 + 30*40) = 2*(600 + 800 + 1200) = 5200
    assert abs(box.area() - 5200.0) < 1e-2
    com = box.centerOfMass()
    assert abs(com.x - 10.0) < 1e-4 and abs(com.y - 15.0) < 1e-4 and abs(com.z - 20.0) < 1e-4
    
    # 2. Native subshapes
    subs = box.subshapes()
    assert subs["solids"] == 1
    assert subs["shells"] == 1
    assert subs["faces"] == 6
    assert subs["edges"] == 12
    assert subs["vertices"] == 8
    
    # 3. Native face centroids
    centroids = box.faceCentroids()
    assert len(centroids) == 6
    z_faces = [c.z for c in centroids if abs(c.z - 0.0) < 1e-4 or abs(c.z - 40.0) < 1e-4]
    assert len(z_faces) == 2
    
    print("  test_cpp_3dsolid_native_evaluations PASSED")


def test_cpp_3dsolid_bridge_operations():
    print("Running test_cpp_3dsolid_bridge_operations...")
    if not is_occt_available():
        print("  Skipping OCCT bridge tests (OCCT not available)")
        return
        
    b1 = ce.AcDb3dSolid("Box", 10.0, 10.0, 10.0)
    b2 = ce.AcDb3dSolid("Box", 10.0, 10.0, 10.0)
    b2.position = ce.Vec3(5.0, 0.0, 0.0)
    
    # 1. Boolean operations via C++
    fused = b1.booleanFuse(b2)
    assert fused is not None and isinstance(fused, ce.AcDb3dSolid)
    
    cut = b1.booleanCut(b2)
    assert cut is not None and isinstance(cut, ce.AcDb3dSolid)
    
    common = b1.booleanCommon(b2)
    assert common is not None and isinstance(common, ce.AcDb3dSolid)
    
    # 2. Fillet and Chamfer via C++
    filleted = b1.fillet(1.5)
    assert filleted is not None and isinstance(filleted, ce.AcDb3dSolid)
    
    chamfered = b1.chamfer(1.0)
    assert chamfered is not None and isinstance(chamfered, ce.AcDb3dSolid)
    
    # 3. Slice via C++
    sliced = b1.slice(ce.Vec3(5, 0, 0), ce.Vec3(1, 0, 0))
    assert len(sliced) == 2
    assert all(isinstance(s, ce.AcDb3dSolid) for s in sliced)
    
    # 4. Shell via C++
    shelled = b1.shell(1.0)
    assert shelled is not None and isinstance(shelled, ce.AcDb3dSolid)
    
    print("  test_cpp_3dsolid_bridge_operations PASSED")


def test_cpp_export_and_reverse_engineering():
    print("Running test_cpp_export_and_reverse_engineering...")
    if not is_occt_available():
        print("  Skipping export tests (OCCT not available)")
        return
        
    box = ce.AcDb3dSolid("Box", 10.0, 10.0, 10.0)
    scratch_dir = os.path.join(mycad_dir, "scratch")
    os.makedirs(scratch_dir, exist_ok=True)
    
    step_path = os.path.join(scratch_dir, "native_cpp_box.step")
    iges_path = os.path.join(scratch_dir, "native_cpp_box.iges")
    stl_path = os.path.join(scratch_dir, "native_cpp_box.stl")
    brep_path = os.path.join(scratch_dir, "native_cpp_box.brep")
    
    # 1. Native C++ exportStep
    assert box.exportStep(step_path)
    assert os.path.exists(step_path) and os.path.getsize(step_path) > 0
    
    # 2. Native C++ exportIges
    assert box.exportIges(iges_path)
    assert os.path.exists(iges_path) and os.path.getsize(iges_path) > 0
    
    # 3. Native C++ exportStl
    assert box.exportStl(stl_path)
    assert os.path.exists(stl_path) and os.path.getsize(stl_path) > 0
    
    # 4. Native C++ exportBrep
    assert box.exportBrep(brep_path)
    assert os.path.exists(brep_path) and os.path.getsize(brep_path) > 0
    
    # 5. AcDbSubDMesh: toBrepSolid and meshToStep via C++
    mesh = ce.AcDbSubDMesh()
    mesh.vertices = [ce.Vec3(0,0,0), ce.Vec3(10,0,0), ce.Vec3(10,10,0), ce.Vec3(0,10,0)]
    mesh.faces = [[0, 1, 2], [0, 2, 3]]
    
    brep_sol = mesh.toBrepSolid(1e-3)
    assert isinstance(brep_sol, ce.AcDb3dSolid)
    
    mesh_step_path = os.path.join(scratch_dir, "native_cpp_mesh.step")
    assert mesh.meshToStep(mesh_step_path)
    assert os.path.exists(mesh_step_path) and os.path.getsize(mesh_step_path) > 0
    
    print("  test_cpp_export_and_reverse_engineering PASSED")


def main():
    print("============================================================")
    print(">>> RUNNING NATIVE C++ ENTITY & OCCT API VERIFICATION <<<")
    print("============================================================")
    test_cpp_line_native_methods()
    test_cpp_circle_native_methods()
    test_cpp_3dsolid_native_evaluations()
    test_cpp_3dsolid_bridge_operations()
    test_cpp_export_and_reverse_engineering()
    print("============================================================")
    print(">>> ALL NATIVE C++ ENTITY APIS VERIFIED 100% PASS! <<<")
    print("============================================================")


if __name__ == "__main__":
    main()
