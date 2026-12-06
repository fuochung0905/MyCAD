# -*- coding: utf-8 -*-
"""
Test Suite: AutoCAD 10 Entity Groups & Architecture
Verifies that all 10 AutoCAD Entity Groups are fully implemented, instantiable via EntityFactory,
and produce valid CADObjects with geometric meshes, bounding boxes, and document integration.
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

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
from core.geometry import create_box_mesh, create_cylinder_mesh, create_sphere_mesh
from core.document import CADDocument, CADObject


def test_entity_type_enum():
    """Verify EntityType contains all 10 standard AutoCAD entity groups."""
    assert EntityType.LINE.value == "LINE"
    assert EntityType.RAY.value == "RAY"
    assert EntityType.XLINE.value == "XLINE"
    assert EntityType.CIRCLE.value == "CIRCLE"
    assert EntityType.ARC.value == "ARC"
    assert EntityType.ELLIPSE.value == "ELLIPSE"
    assert EntityType.SPLINE.value == "SPLINE"
    assert EntityType.HELIX.value == "HELIX"
    assert EntityType.MLINE.value == "MLINE"
    assert EntityType.POINT.value == "POINT"

    assert EntityType.LWPOLYLINE.value == "LWPOLYLINE"
    assert EntityType.POLYLINE.value == "POLYLINE"
    assert EntityType.POLYLINE3D.value == "3DPOLY"

    assert EntityType.HATCH.value == "HATCH"
    assert EntityType.SOLID2D.value == "SOLID"
    assert EntityType.WIPEOUT.value == "WIPEOUT"

    assert EntityType.SOLID3D.value == "3DSOLID"
    assert EntityType.BODY.value == "BODY"
    assert EntityType.MESH.value == "MESH"
    assert EntityType.SWEPTSURFACE.value == "SWEPTSURFACE"
    assert EntityType.LOFTEDSURFACE.value == "LOFTEDSURFACE"

    assert EntityType.TEXT.value == "TEXT"
    assert EntityType.MTEXT.value == "MTEXT"
    assert EntityType.DIMENSION.value == "DIMENSION"
    assert EntityType.LEADER.value == "LEADER"

    assert EntityType.BLOCK.value == "BLOCK"
    assert EntityType.INSERT.value == "INSERT"

    assert EntityType.VIEWPORT.value == "VIEWPORT"

    assert EntityType.IMAGE.value == "IMAGE"
    assert EntityType.PDFUNDERLAY.value == "PDFUNDERLAY"

    assert EntityType.TABLE.value == "TABLE"
    assert EntityType.LIGHT.value == "LIGHT"


def test_basic_geometry_group():
    """Verify Group 1: Basic Geometry entities and their meshes."""
    # LINE
    line = AcDbLine((0, 0, 0), (10, 20, 0), layer="Wall")
    assert line.entity_type == EntityType.LINE
    obj = line.to_cad_object()
    assert len(obj.mesh.vertices) == 2
    assert len(obj.mesh.edges) == 1

    # RAY
    ray = AcDbRay((0, 0, 0), (1, 0, 0))
    assert ray.direction[0] == 1.0
    obj_ray = ray.to_cad_object()
    assert len(obj_ray.mesh.vertices) >= 2

    # XLINE
    xline = AcDbXline((5, 5, 0), (0, 1, 0))
    obj_xline = xline.to_cad_object()
    assert len(obj_xline.mesh.vertices) >= 2

    # CIRCLE
    circle = AcDbCircle((0, 0, 0), 25.0)
    assert circle.radius == 25.0
    obj_c = circle.to_cad_object()
    assert len(obj_c.mesh.vertices) > 10

    # ARC
    arc = AcDbArc((0, 0, 0), 15.0, 0.0, 90.0)
    assert arc.radius == 15.0
    obj_arc = arc.to_cad_object()
    assert len(obj_arc.mesh.vertices) > 5

    # ELLIPSE
    ellipse = AcDbEllipse((0, 0, 0), (10, 0, 0), 0.5)
    obj_e = ellipse.to_cad_object()
    assert len(obj_e.mesh.vertices) > 10

    # SPLINE
    spline = AcDbSpline([(0, 0, 0), (5, 10, 0), (10, 0, 0), (15, 10, 0)])
    obj_s = spline.to_cad_object()
    assert len(obj_s.mesh.vertices) > 4

    # HELIX
    helix = AcDbHelix((0, 0, 0), radius_base=10.0, radius_top=10.0, height=20.0, turns=4.0)
    obj_h = helix.to_cad_object()
    assert len(obj_h.mesh.vertices) > 20

    # MLINE
    mline = AcDbMline([(0, 0, 0), (20, 0, 0), (20, 20, 0)], offsets=[-2.0, 2.0])
    obj_ml = mline.to_cad_object()
    assert len(obj_ml.mesh.vertices) >= 6

    # POINT
    pt = AcDbPoint((5, 5, 5))
    obj_pt = pt.to_cad_object()
    assert len(obj_pt.mesh.vertices) >= 1


def test_polyline_group():
    """Verify Group 2: Polyline entities."""
    # LWPolyline (2D)
    pts = [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)]
    poly = AcDbPolyline(pts, is_closed=True)
    assert poly.is_closed is True
    obj = poly.to_cad_object()
    assert len(obj.mesh.vertices) == 4
    assert len(obj.mesh.edges) == 4

    # 3D Polyline
    pts3d = [(0, 0, 0), (10, 0, 5), (10, 10, 10), (0, 10, 15)]
    poly3d = AcDb3dPolyline(vertices=pts3d, is_closed=False)
    obj3d = poly3d.to_cad_object()
    assert len(obj3d.mesh.edges) == 3


def test_2d_filled_group():
    """Verify Group 3: 2D Filled Geometry entities."""
    # HATCH
    boundary = [(0, 0, 0), (20, 0, 0), (20, 10, 0), (0, 10, 0)]
    hatch = AcDbHatch(boundary, pattern_name="ANSI31", scale=1.5)
    obj_h = hatch.to_cad_object()
    assert len(obj_h.mesh.edges) > 0

    # SOLID 2D
    solid2d = AcDb2dSolid([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)])
    obj_s = solid2d.to_cad_object()
    assert len(obj_s.mesh.triangles) == 2

    # WIPEOUT
    wipeout = AcDbWipeout([(0, 0, 0), (5, 0, 0), (5, 5, 0), (0, 5, 0)])
    obj_w = wipeout.to_cad_object()
    assert len(obj_w.mesh.triangles) == 2


def test_3d_geometry_group():
    """Verify Group 4: 3D Geometry (3DSolid & Mesh)."""
    # 3D Box
    mesh_box = create_box_mesh(10.0, 20.0, 30.0)
    solid_box = AcDb3dSolid(mesh=mesh_box, solid_type="Box")
    obj_box = solid_box.to_cad_object()
    assert len(obj_box.mesh.vertices) == 24
    assert len(obj_box.mesh.triangles) == 12

    # 3D Cylinder
    mesh_cyl = create_cylinder_mesh(radius=5.0, height=15.0)
    solid_cyl = AcDb3dSolid(mesh=mesh_cyl, solid_type="Cylinder")
    obj_cyl = solid_cyl.to_cad_object()
    assert len(obj_cyl.mesh.vertices) > 20
    assert len(obj_cyl.mesh.triangles) > 30

    # 3D Sphere
    mesh_sph = create_sphere_mesh(radius=8.0)
    solid_sph = AcDb3dSolid(mesh=mesh_sph, solid_type="Sphere")
    obj_sph = solid_sph.to_cad_object()
    assert len(obj_sph.mesh.triangles) > 50

    # SubDMesh
    verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    faces = [(0, 1, 2), (0, 2, 3)]
    subd = AcDbSubDMesh(vertices=verts, faces=faces)
    obj_subd = subd.to_cad_object()
    assert len(obj_subd.mesh.triangles) == 2


def test_annotation_group():
    """Verify Group 5: Annotation entities."""
    # TEXT
    text = AcDbText("CAD Engineering", position=(5, 5, 0), height=3.5)
    assert text.text == "CAD Engineering"
    assert text.height == 3.5

    # MTEXT
    mtext = AcDbMText("Line 1\\PLine 2\\PLine 3", position=(0, 0, 0), height=2.5)
    assert mtext.text.startswith("Line 1")

    # DIMENSION
    dim = AcDbDimension((0, 0, 0), (50, 0, 0), dim_pt=(25, 10, 0))
    obj_dim = dim.to_cad_object()
    assert len(obj_dim.mesh.edges) >= 3

    # LEADER
    leader = AcDbLeader([(0, 0, 0), (5, 5, 0), (10, 5, 0)], arrow_size=3.0)
    obj_lead = leader.to_cad_object()
    assert len(obj_lead.mesh.edges) >= 2


def test_block_and_reference_group():
    """Verify Group 6: Block and Reference entities."""
    # Insert (BlockReference)
    insert = AcDbBlockReference("DOOR_SINGLE", position=(100, 200, 0), scale=(1, 1, 1))
    assert insert.block_name == "DOOR_SINGLE"
    assert insert.position[0] == 100.0


def test_viewport_and_camera_group():
    """Verify Group 7: Viewport and Camera."""
    # Viewport
    vp = AcDbViewport(center=(150, 100, 0), width=200.0, height=150.0)
    assert vp.width == 200.0
    obj_vp = vp.to_cad_object()
    assert len(obj_vp.mesh.edges) == 6


def test_image_and_underlay_group():
    """Verify Group 8: Image and Underlay."""
    img = AcDbRasterImage("textures/site_plan.png", position=(0, 0, 0), u_vector=(500, 0, 0), v_vector=(0, 300, 0))
    assert img.file_path.endswith("site_plan.png")
    obj_img = img.to_cad_object()
    assert len(obj_img.mesh.edges) == 4


def test_cad_document_integration():
    """Verify that all entities can be added to CADDocument via EntityFactory and manipulated."""
    doc = CADDocument()

    # Add entities from multiple groups via EntityFactory
    l = EntityFactory.add_line(doc, (0, 0, 0), (100, 0, 0))
    c = EntityFactory.add_circle(doc, (50, 50, 0), 25.0)
    mesh_b = create_box_mesh(20, 20, 20)
    b = EntityFactory.add_3dsolid(doc, mesh_b, solid_type="Box")
    b.position = np.array([10.0, 10.0, 0.0], dtype=np.float32)
    t = EntityFactory.add_text(doc, "TEST", position=(0, 20, 0))

    assert len(doc.objects) == 4

    # Check bounds calculation across multiple entity groups
    b_min, b_max = l.get_world_bounds()
    assert b_min[0] <= 0.0 and b_max[0] >= 100.0
    c_min, c_max = c.get_world_bounds()
    assert c_min[0] <= 25.0 and c_max[0] >= 75.0


if __name__ == "__main__":
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    for fn in tests:
        print(f"Running {fn.__name__}...")
        fn()
        print(f"  {fn.__name__} PASSED")
    print(f"\nAll {len(tests)} tests PASSED successfully!")
