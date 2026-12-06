# -*- coding: utf-8 -*-
"""
Test Suite: C++ Native AutoCAD Entity Core
Verifies that all entities are actual compiled C++ classes in cad_entities_cpp,
each entity is its own class inheriting from AcDbEntity, and high-performance
tessellation, bounding boxes, and geometry calculations are performed natively in C++.
"""

import sys
import os
import math
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import cad_entities_cpp as cpp
from core.entities import (
    EntityType, EntityFactory,
    AcDbLine, AcDbRay, AcDbXline, AcDbCircle, AcDbArc, AcDbEllipse,
    AcDbSpline, AcDbHelix, AcDbMline, AcDbPoint,
    AcDbPolyline, AcDb3dPolyline,
    AcDbHatch, AcDb2dSolid, AcDbWipeout,
    AcDb3dSolid, AcDbSubDMesh,
    AcDbText, AcDbMText, AcDbDimension, AcDbLeader,
    AcDbBlockReference, AcDbViewport, AcDbRasterImage
)
from core.document import CADDocument


def test_cpp_module_and_classes():
    """Verify that cad_entities_cpp is a true C++ extension with full class hierarchy."""
    assert hasattr(cpp, "AcDbEntity")
    assert hasattr(cpp, "AcDbLine")
    assert hasattr(cpp, "AcDbCircle")
    assert hasattr(cpp, "AcDb3dSolid")
    assert hasattr(cpp, "AcDbDatabase")

    # Verify type is a C++ PyTypeObject
    assert "cad_entities_cpp" in str(cpp.AcDbLine)
    assert type(cpp.AcDbLine()).__module__ == "cad_entities_cpp"


def test_cpp_basic_geometry_classes():
    """Verify Group 1 C++ entity classes."""
    # Line
    line = cpp.AcDbLine(cpp.Vec3(0, 0, 0), cpp.Vec3(30, 40, 0))
    assert isinstance(line, cpp.AcDbEntity)
    assert abs(line.length() - 50.0) < 1e-4
    m_line = line.tessellate()
    assert m_line.vertices.shape == (2, 3)
    assert m_line.edges.shape == (1, 2, 3)

    # Circle
    circle = cpp.AcDbCircle(cpp.Vec3(0, 0, 0), 10.0)
    assert isinstance(circle, cpp.AcDbEntity)
    assert abs(circle.area() - math.pi * 100.0) < 1e-3
    assert abs(circle.circumference() - 2.0 * math.pi * 10.0) < 1e-3
    m_circ = circle.tessellate()
    assert m_circ.vertices.shape == (64, 3)
    assert m_circ.edges.shape == (64, 2, 3)

    # Arc
    arc = cpp.AcDbArc(cpp.Vec3(0, 0, 0), 10.0, 0.0, 180.0)
    assert isinstance(arc, cpp.AcDbEntity)
    assert abs(arc.totalAngleDeg() - 180.0) < 1e-4
    assert abs(arc.arcLength() - math.pi * 10.0) < 1e-3

    # Ellipse
    ellipse = cpp.AcDbEllipse(cpp.Vec3(0, 0, 0), cpp.Vec3(20, 0, 0), 0.5)
    assert isinstance(ellipse, cpp.AcDbEntity)
    m_e = ellipse.tessellate()
    assert m_e.vertices.shape[0] > 20

    # Ray & Xline
    ray = cpp.AcDbRay(cpp.Vec3(0, 0, 0), cpp.Vec3(1, 0, 0), 5000.0)
    assert isinstance(ray, cpp.AcDbEntity)
    assert ray.length == 5000.0

    xline = cpp.AcDbXline(cpp.Vec3(0, 0, 0), cpp.Vec3(0, 1, 0), 5000.0)
    assert isinstance(xline, cpp.AcDbEntity)

    # Point
    pt = cpp.AcDbPoint(cpp.Vec3(10, 20, 30))
    assert isinstance(pt, cpp.AcDbEntity)
    assert pt.location.x == 10.0


def test_cpp_polyline_classes():
    """Verify Group 2 C++ polyline classes."""
    poly = cpp.AcDbPolyline([cpp.Vec3(0, 0, 0), cpp.Vec3(10, 0, 0), cpp.Vec3(10, 10, 0), cpp.Vec3(0, 10, 0)], True)
    assert isinstance(poly, cpp.AcDbEntity)
    assert poly.numVertices() == 4
    assert poly.closed is True
    assert abs(poly.length() - 40.0) < 1e-4
    m_poly = poly.tessellate()
    assert m_poly.edges.shape == (4, 2, 3)


def test_cpp_3d_solid_classes():
    """Verify Group 4 C++ 3D Solid classes."""
    # Box
    box = cpp.AcDb3dSolid("Box", 10.0, 20.0, 30.0)
    assert isinstance(box, cpp.AcDbEntity)
    assert abs(box.volume() - 6000.0) < 1e-4
    m_box = box.tessellate()
    assert m_box.vertices.shape == (24, 3)
    assert m_box.triangles.shape == (12, 3)

    # Cylinder
    cyl = cpp.AcDb3dSolid("Cylinder", 5.0, 20.0)
    assert isinstance(cyl, cpp.AcDbEntity)
    assert box.volume() > 0
    m_cyl = cyl.tessellate()
    assert m_cyl.vertices.shape[0] > 20

    # Sphere
    sph = cpp.AcDb3dSolid("Sphere", 10.0)
    assert isinstance(sph, cpp.AcDbEntity)
    assert sph.volume() > 0
    m_sph = sph.tessellate()
    assert m_sph.triangles.shape[0] > 50


def test_cpp_database_container():
    """Verify C++ polymorphic AcDbDatabase container and spatial extents."""
    db = cpp.AcDbDatabase()
    l = cpp.AcDbLine(cpp.Vec3(0, 0, 0), cpp.Vec3(100, 0, 0))
    b = cpp.AcDb3dSolid("Box", 50.0, 50.0, 50.0)
    b.position = cpp.Vec3(10, 10, 10)

    id1 = db.addEntity(l)
    id2 = db.addEntity(b)

    assert db.count() == 2
    assert id1 == 1
    assert id2 == 2
    assert l.handle == "1"
    assert b.handle == "2"

    ext = db.computeExtents()
    assert ext.min_pt.x <= 0.0
    assert ext.max_pt.x >= 100.0
    assert ext.max_pt.z >= 50.0


def test_python_wrapper_delegation_to_cpp():
    """Verify that Python entity wrappers seamlessly delegate to C++ native core."""
    line = AcDbLine((0, 0, 0), (100, 0, 0))
    assert line._cpp is not None
    assert isinstance(line._cpp, cpp.AcDbLine)
    assert line.length == 100.0

    cad_obj = line.to_cad_object()
    assert len(cad_obj.mesh.vertices) == 2
    assert len(cad_obj.mesh.edges) == 1

    circle = AcDbCircle((0, 0, 0), 25.0)
    assert circle._cpp is not None
    assert abs(circle.area - math.pi * 625.0) < 1e-2

    solid = AcDb3dSolid(solid_type="Box", dx=20, dy=30, dz=40)
    assert solid._cpp is not None
    cad_solid = solid.to_cad_object()
    assert len(cad_solid.mesh.vertices) == 24
    assert len(cad_solid.mesh.triangles) == 12


if __name__ == "__main__":
    import math
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    for fn in tests:
        print(f"Running {fn.__name__}...")
        fn()
        print(f"  {fn.__name__} PASSED")
    print(f"\nAll {len(tests)} C++ Native Entity tests PASSED successfully!")
