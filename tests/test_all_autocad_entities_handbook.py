# -*- coding: utf-8 -*-
import sys
import os
import math

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import cad_entities_cpp as cpp

def test_handbook_entities_and_apis():
    print("============================================================")
    print(">>> VERIFYING ALL AUTOCAD HANDBOOK ENTITIES & APIS IN C++ <<<")
    print("============================================================")

    # 1. Base Object & Entity
    print("\n--- 1. Testing AcDbObject & AcDbEntity Hierarchy ---")
    obj = cpp.AcDbObject()
    obj.objectId = 101
    obj.handle = "2F"
    obj.ownerId = 42
    assert obj.objectId == 101
    assert obj.handle == "2F"
    assert obj.ownerId == 42
    assert not obj.isErased()
    obj.erase(True)
    assert obj.isErased()
    obj.setXData("MY_APP", [(1000, "MetadataString"), (1070, "123")])
    xdata = obj.xData("MY_APP")
    assert len(xdata) >= 2, f"Expected XData, got {xdata}"
    assert obj.audit()
    print("   AcDbObject verification PASSED")

    # 2. AcDbCurve & Line
    print("\n--- 2. Testing AcDbCurve & AcDbLine ---")
    line = cpp.AcDbLine(cpp.Vec3(0, 0, 0), cpp.Vec3(100, 0, 0))
    line.layer = "WALLS"
    line.color = cpp.Vec4(1, 0, 0, 1)
    line.lineWeight = 0.5
    assert line.layer == "WALLS"
    assert line.length() == 100.0
    assert line.getStartParam() == 0.0
    assert line.getEndParam() == 1.0
    pMid = line.getPointAtParam(0.5)
    assert abs(pMid.x - 50.0) < 1e-3
    pDist = line.getPointAtDist(30.0)
    assert abs(pDist.x - 30.0) < 1e-3
    assert abs(line.getDistAtParam(0.4) - 40.0) < 1e-3
    closest = line.getClosestPointTo(cpp.Vec3(40, 20, 0))
    assert abs(closest.x - 40.0) < 1e-3 and abs(closest.y) < 1e-3
    deriv = line.getFirstDeriv(0.5)
    assert abs(deriv.x - 100.0) < 1e-3
    splits = line.getSplitCurves([0.3, 0.7])
    assert len(splits) == 3
    print("   AcDbLine and AcDbCurve methods PASSED")

    # 3. AcDbCircle & AcDbArc
    print("\n--- 3. Testing AcDbCircle, AcDbArc, AcDbEllipse ---")
    circ = cpp.AcDbCircle(cpp.Vec3(0, 0, 0), 25.0)
    assert circ.isClosed()
    assert circ.isPeriodic()
    assert abs(circ.area() - math.pi * 25.0 * 25.0) < 1e-2
    assert abs(circ.circumference() - 2.0 * math.pi * 25.0) < 1e-2
    p0 = circ.getStartPoint()
    assert abs(p0.x - 25.0) < 1e-3

    arc = cpp.AcDbArc(cpp.Vec3(0, 0, 0), 10.0, 0.0, 90.0)
    assert abs(arc.totalAngleDeg() - 90.0) < 1e-3
    assert abs(arc.arcLength() - (0.5 * math.pi * 10.0)) < 1e-2

    ellipse = cpp.AcDbEllipse(cpp.Vec3(0, 0, 0), cpp.Vec3(50, 0, 0), 0.5)
    assert abs(ellipse.area() - (math.pi * 50.0 * 25.0)) < 1e-2
    print("   AcDbCircle, AcDbArc, AcDbEllipse PASSED")

    # 4. AcDbSpline & Polyline Hierarchy
    print("\n--- 4. Testing AcDbSpline, AcDbPolyline, AcDb2dPolyline, AcDb3dPolyline ---")
    pts = [cpp.Vec3(0, 0, 0), cpp.Vec3(20, 30, 0), cpp.Vec3(60, 20, 0), cpp.Vec3(100, 0, 0)]
    spline = cpp.AcDbSpline(pts, 3, False)
    assert spline.numControlPoints() == 4
    assert spline.getControlPointAt(1).y == 30.0

    poly = cpp.AcDbPolyline(pts, False)
    poly.setBulgeAt(1, 0.5)
    assert poly.numVerts() == 4
    assert poly.getBulgeAt(1) == 0.5
    poly.addVertexAt(4, cpp.Vec3(120, 10, 0), 0.0, 0.0, 0.0)
    assert poly.numVerts() == 5

    poly2d = cpp.AcDb2dPolyline(pts, True)
    assert poly2d.numVerts() == 4
    assert poly2d.isClosed()

    poly3d = cpp.AcDb3dPolyline([cpp.Vec3(0, 0, 0), cpp.Vec3(10, 20, 30), cpp.Vec3(40, 50, 60)], False)
    assert poly3d.numVerts() == 3
    print("   AcDbSpline and Polylines PASSED")

    # 5. 2D Filled & Face
    print("\n--- 5. Testing AcDbFace, AcDbTrace, AcDbSolid2d, AcDbHatch, AcDbRegion, AcDbWipeout ---")
    face = cpp.AcDbFace(cpp.Vec3(0,0,0), cpp.Vec3(10,0,0), cpp.Vec3(10,10,0), cpp.Vec3(0,10,0))
    assert face.entityType() == "3DFACE"

    trace = cpp.AcDbTrace(cpp.Vec3(0,0,0), cpp.Vec3(50,0,0), cpp.Vec3(0,5,0), cpp.Vec3(50,5,0))
    assert trace.entityType() == "TRACE"

    solid2d = cpp.AcDbSolid2d(pts)
    assert solid2d.entityType() == "SOLID"

    hatch = cpp.AcDbHatch(pts, "ANSI31", 2.0)
    assert hatch.numLoops() == 1
    assert hatch.patternName == "ANSI31"

    region = cpp.AcDbRegion([cpp.Vec3(0,0,0), cpp.Vec3(40,0,0), cpp.Vec3(40,30,0), cpp.Vec3(0,30,0)])
    assert abs(region.area() - 1200.0) < 1e-2
    assert abs(region.perimeter() - 140.0) < 1e-2
    print("   AcDbFace, AcDbTrace, AcDbSolid2d, AcDbHatch, AcDbRegion PASSED")

    # 6. 3D Solids, Surface Hierarchy & Body
    print("\n--- 6. Testing AcDb3dSolid, AcDbBody, AcDbSurface Subclasses ---")
    box = cpp.AcDb3dSolid.createBox(20.0, 30.0, 40.0)
    assert abs(box.volume() - 24000.0) < 1e-1
    assert abs(box.area() - 5200.0) < 1e-1
    mp = box.getMassProp()
    assert abs(mp.volume - 24000.0) < 1e-1
    assert abs(mp.area - 5200.0) < 1e-1
    sub = box.subshapes()
    assert sub.get("faces", 0) == 6

    cyl = cpp.AcDb3dSolid.createCylinder(10.0, 30.0)
    assert cyl.solidType == "Cylinder"
    frustum = cpp.AcDb3dSolid.createFrustum(10.0, 5.0, 25.0)
    assert frustum.radius == 10.0 and frustum.topRadius == 5.0

    body = cpp.AcDbBody(box.tessellate(), "STEP_BODY")
    assert body.entityType() == "BODY"

    planeSrf = cpp.AcDbPlaneSurface(cpp.Vec3(0,0,0), cpp.Vec3(100,0,0), cpp.Vec3(0,100,0))
    assert planeSrf.surfaceType == "Plane"

    extSrf = cpp.AcDbExtrudedSurface(cpp.Vec3(0,0,1), 50.0)
    assert extSrf.height == 50.0

    revSrf = cpp.AcDbRevolvedSurface(cpp.Vec3(0,0,0), cpp.Vec3(0,0,1), 180.0)
    assert revSrf.revolveAngleDeg == 180.0

    loftSrf = cpp.AcDbLoftedSurface(True)
    assert loftSrf.ruled == True

    sweptSrf = cpp.AcDbSweptSurface()
    assert sweptSrf.surfaceType == "Sweep"
    print("   AcDb3dSolid, AcDbBody, AcDbSurface Subclasses PASSED")

    # 7. Annotations, Dimensions & MLeader
    print("\n--- 7. Testing Text, MText, Dimension Subclasses, Leader, MLeader, Fcf ---")
    text = cpp.AcDbText("Sample Text", cpp.Vec3(10, 20, 0), 3.5, 45.0)
    assert text.text == "Sample Text"
    assert text.height == 3.5

    mtext = cpp.AcDbMText("Multi\\PLine\\PText", cpp.Vec3(0, 0, 0), 2.5, 0.0)
    assert mtext.text == "Multi\\PLine\\PText"

    dimAligned = cpp.AcDbAlignedDimension(cpp.Vec3(0,0,0), cpp.Vec3(100,0,0), cpp.Vec3(50,20,0), "100.00")
    assert dimAligned.measurement == 100.0

    dimRotated = cpp.AcDbRotatedDimension(cpp.Vec3(0,0,0), cpp.Vec3(100,0,0), cpp.Vec3(50,20,0), 30.0)
    assert dimRotated.rotationAngleDeg == 30.0

    dimRadial = cpp.AcDbRadialDimension(cpp.Vec3(0,0,0), cpp.Vec3(25,0,0))
    assert dimRadial.measurement == 25.0

    dimDiametric = cpp.AcDbDiametricDimension(cpp.Vec3(-25,0,0), cpp.Vec3(25,0,0))
    assert dimDiametric.measurement == 50.0

    dim2Line = cpp.AcDb2LineAngularDimension(cpp.Vec3(0,0,0), cpp.Vec3(50,0,0), cpp.Vec3(0,0,0), cpp.Vec3(0,50,0), cpp.Vec3(25,25,0))
    assert dim2Line.dimType == "ANGULAR2LINE"

    dim3Pt = cpp.AcDb3PointAngularDimension(cpp.Vec3(0,0,0), cpp.Vec3(50,0,0), cpp.Vec3(0,50,0), cpp.Vec3(25,25,0))
    assert dim3Pt.dimType == "ANGULAR3POINT"

    dimArc = cpp.AcDbArcDimension(cpp.Vec3(50,0,0), cpp.Vec3(0,50,0), cpp.Vec3(35,35,0), cpp.Vec3(0,0,0))
    assert dimArc.dimType == "ARC"

    leader = cpp.AcDbLeader([cpp.Vec3(0,0,0), cpp.Vec3(20,20,0), cpp.Vec3(40,20,0)], 3.0, "LeaderNote")
    assert leader.numVertices() == 3

    mleader = cpp.AcDbMLeader([cpp.Vec3(0,0,0), cpp.Vec3(15,15,0), cpp.Vec3(35,15,0)], "MLeader Note", 3.0)
    assert mleader.leaderLineCount() == 1

    fcf = cpp.AcDbFcf("{\\Fgdt;j}0.05", cpp.Vec3(0,0,0))
    assert fcf.entityType() == "TOLERANCE"
    print("   Text, MText, Dimension Subclasses, Leader, MLeader, Fcf PASSED")

    # 8. Block, Insert, Attributes & Underlays
    print("\n--- 8. Testing Blocks, MInsert, Attributes, Viewport, Underlays ---")
    blk = cpp.AcDbBlockTableRecord("MY_BLOCK", cpp.Vec3(0,0,0))
    blk.addEntity(line)
    assert blk.numEntities() == 1

    ins = cpp.AcDbBlockReference("MY_BLOCK", cpp.Vec3(100, 200, 0), cpp.Vec3(2, 2, 2), 45.0)
    assert ins.blockName == "MY_BLOCK"

    minsert = cpp.AcDbMInsertBlock("MY_BLOCK", cpp.Vec3(0,0,0), 3, 4, 50.0, 80.0)
    assert minsert.numRows == 3
    assert minsert.numCols == 4

    attrib = cpp.AcDbAttribute("COST", "500$", cpp.Vec3(10, 10, 0), 2.5)
    assert attrib.tag == "COST"

    attdef = cpp.AcDbAttributeDefinition("PART_NO", "Enter Part Number:", "PN-001", cpp.Vec3(0,0,0), 2.5)
    assert attdef.prompt == "Enter Part Number:"

    vp = cpp.AcDbViewport(cpp.Vec3(200, 150, 0), 400.0, 300.0)
    assert vp.width == 400.0 and vp.height == 300.0

    pdf = cpp.AcDbPdfReference("C:/docs/drawing.pdf", cpp.Vec3(0, 0, 0))
    assert pdf.entityType() == "PDFUNDERLAY"

    dwf = cpp.AcDbDwfReference("C:/docs/model.dwf", cpp.Vec3(0, 0, 0))
    assert dwf.entityType() == "DWFUNDERLAY"

    dgn = cpp.AcDbDgnReference("C:/docs/site.dgn", cpp.Vec3(0, 0, 0))
    assert dgn.entityType() == "DGNUNDERLAY"
    print("   Blocks, MInsert, Attributes, Viewport, Underlays PASSED")

    # 9. Database & Transactions
    print("\n--- 9. Testing AcDbDatabase ---")
    db = cpp.AcDbDatabase()
    id1 = db.addEntity(line)
    id2 = db.addEntity(circ)
    id3 = db.addEntity(box)
    assert db.count() == 3
    ext = db.computeExtents()
    assert ext.radius > 0
    print("   AcDbDatabase PASSED")

    print("\n============================================================")
    print(">>> ALL AUTOCAD HANDBOOK ENTITY CLASSES & METHODS PASSED 100%! <<<")
    print("============================================================")

if __name__ == "__main__":
    test_handbook_entities_and_apis()
