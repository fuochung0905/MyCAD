import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification Test for AutoCAD Drawing File Loading, Display Pipeline,
Layer Management, and AcGsView Framing in MyCAD.
"""

import os
import sys
import numpy as np
import ezdxf
from PySide6 import QtWidgets, QtCore, QtGui

from core.document import CADDocument, CADObject, CADLayer
from core.autocad_loader import AutoCADLoader, AutoCADLoadResult
from ui.viewport import CADViewport
from ui.main_window import MainWindow

def create_sample_autocad_drawing(filepath: str):
    """Generates an authentic AutoCAD drawing with 2D floorplan, 3D structure, and blocks."""
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()

    # Setup AutoCAD Layers with ACI colors
    doc.layers.add("A-WALL", color=1)       # Red
    doc.layers.add("A-DOOR", color=2)       # Yellow
    doc.layers.add("A-FURN", color=3)       # Green
    doc.layers.add("S-3D-FRAME", color=4)   # Cyan
    doc.layers.add("S-SLAB", color=5)       # Blue
    doc.layers.add("E-ANNO", color=7)       # White

    # 1. 2D Architectural Walls (Polylines and Lines)
    msp.add_lwpolyline(
        [(0, 0), (200, 0), (200, 150), (0, 150)],
        close=True, dxfattribs={"layer": "A-WALL"}
    )
    msp.add_line((100, 0, 0), (100, 80, 0), dxfattribs={"layer": "A-WALL"})
    msp.add_line((100, 100, 0), (100, 150, 0), dxfattribs={"layer": "A-WALL"})

    # 2. Door Arc (90 degree swing)
    msp.add_arc((100, 80, 0), radius=20, start_angle=0, end_angle=90, dxfattribs={"layer": "A-DOOR"})
    msp.add_line((100, 80, 0), (120, 80, 0), dxfattribs={"layer": "A-DOOR"})

    # 3. 3D Structural Roof & Slabs (3DFACEs)
    # Slanted roof face 1
    msp.add_3dface(
        [(0, 0, 40), (100, 0, 70), (100, 150, 70), (0, 150, 40)],
        dxfattribs={"layer": "S-3D-FRAME"}
    )
    # Slanted roof face 2
    msp.add_3dface(
        [(100, 0, 70), (200, 0, 40), (200, 150, 40), (100, 150, 70)],
        dxfattribs={"layer": "S-3D-FRAME"}
    )
    # Floor slab
    msp.add_3dface(
        [(-10, -10, -5), (210, -10, -5), (210, 160, -5), (-10, 160, -5)],
        dxfattribs={"layer": "S-SLAB"}
    )

    # 4. Block Definition & Insertion (Table & Chairs block)
    block = doc.blocks.new(name="MEETING_TABLE")
    # Table ellipse/circle
    block.add_circle((0, 0, 0), radius=15, dxfattribs={"layer": "A-FURN"})
    # 4 surrounding chairs
    block.add_circle((0, 22, 0), radius=4, dxfattribs={"layer": "A-FURN"})
    block.add_circle((0, -22, 0), radius=4, dxfattribs={"layer": "A-FURN"})
    block.add_circle((22, 0, 0), radius=4, dxfattribs={"layer": "A-FURN"})
    block.add_circle((-22, 0, 0), radius=4, dxfattribs={"layer": "A-FURN"})

    # Insert table in Room 1 and Room 2 with scaling and rotation
    msp.add_blockref("MEETING_TABLE", (50, 75, 0), dxfattribs={"xscale": 1.0, "yscale": 1.0, "rotation": 0})
    msp.add_blockref("MEETING_TABLE", (150, 75, 0), dxfattribs={"xscale": 1.2, "yscale": 1.2, "rotation": 45})

    # 5. Text Annotations
    msp.add_text("ROOM 101 - CONFERENCE", dxfattribs={"insert": (25, 20, 0), "height": 5, "layer": "E-ANNO"})
    msp.add_text("ROOM 102 - EXECUTIVE", dxfattribs={"insert": (125, 20, 0), "height": 5, "layer": "E-ANNO"})

    doc.saveas(filepath)
    print(f"Sample AutoCAD drawing saved to '{filepath}'")


def run_tests():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

    test_dxf_path = os.path.abspath("test_autocad_sample_project.dxf")
    create_sample_autocad_drawing(test_dxf_path)

    print("\n=== 1. Testing AutoCAD Version Detection ===")
    detected_ver = AutoCADLoader.detect_acad_version(test_dxf_path)
    print(f"   Detected Version: {detected_ver}")
    assert "AC1032" in detected_ver or "AutoCAD" in detected_ver
    print("   Version detection verified [OK]")

    print("\n=== 2. Testing File Loading Pipeline & Layer Table ===")
    doc = CADDocument()
    res = AutoCADLoader.load_file(test_dxf_path, doc)
    assert res.success, f"Load failed: {res.error_message}"
    assert res.object_count > 0, "No objects loaded"
    assert res.layer_count >= 6, f"Expected at least 6 layers, got {res.layer_count}"
    print(f"   Successfully loaded {res.object_count} entities across {res.layer_count} layers in {res.duration_sec*1000:.2f} ms [OK]")
    print(f"   Drawing Extents: Min={res.extents_min}, Max={res.extents_max}")
    assert res.extents_min[0] <= -10.0 and res.extents_max[0] >= 200.0, "Extents X bounds incorrect"
    assert res.extents_max[2] >= 70.0, "Extents Z 3D height incorrect"

    print("\n=== 3. Testing Visibility Management (V = E and L and S and F) ===")
    # Turn OFF 'A-WALL' layer
    doc.set_layer_visibility("A-WALL", False)
    wall_objs = [o for o in doc.get_all_objects() if o.layer == "A-WALL"]
    assert all(not o.visible for o in wall_objs), "All wall objects must be hidden when layer is OFF"
    print("   Layer OFF successfully hid all 3 A-WALL objects [OK]")

    # Turn ON 'A-WALL' layer
    doc.set_layer_visibility("A-WALL", True)
    assert all(o.visible for o in wall_objs), "All wall objects must be visible when layer is ON"
    print("   Layer ON successfully restored all A-WALL objects [OK]")

    # Freeze 'S-3D-FRAME' layer
    doc.set_layer_frozen("S-3D-FRAME", True)
    roof_objs = [o for o in doc.get_all_objects() if o.layer == "S-3D-FRAME"]
    assert all(not o.visible for o in roof_objs), "All 3D roof objects must be hidden when layer is FROZEN"
    print("   Layer FREEZE successfully hid 3D frame objects [OK]")
    doc.set_layer_frozen("S-3D-FRAME", False)

    print("\n=== 4. Testing AcGsView Zoom Extents Automatic Framing ===")
    vp = CADViewport(doc)
    vp.resize(1024, 768)
    vp.show()
    app.processEvents()

    # Execute zoom_extents
    vp.zoom_extents(animate=False)
    app.processEvents()

    target = vp.target
    dist = vp.distance
    print(f"   Camera target framed at center: [{target[0]:.1f}, {target[1]:.1f}, {target[2]:.1f}], distance: {dist:.1f}")
    assert 70.0 <= target[0] <= 130.0, f"Target X ({target[0]}) should be near drawing center ~100"
    assert dist > 100.0, f"Camera distance ({dist}) should comfortably frame 220-unit wide drawing"
    print("   AcGsView Zoom Extents automatically framed loaded AutoCAD drawing! [OK]")

    print("\n=== 5. Testing MainWindow Integration & CLI Commands ===")
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()

    # Test CLI 'open' command
    console = win.console
    console.execute_command(f'open "{test_dxf_path}"')
    app.processEvents()
    assert win.doc.current_drawing_path == test_dxf_path
    print("   CLI 'open <filepath>' loaded drawing into MainWindow! [OK]")

    # Test CLI 'layer' command
    console.execute_command("layer")
    app.processEvents()
    console.execute_command("layer off A-DOOR")
    app.processEvents()
    assert not win.doc.layers["A-DOOR"].is_on
    print("   CLI 'layer off A-DOOR' toggled layer state! [OK]")

    console.execute_command("layer on A-DOOR")
    app.processEvents()
    assert win.doc.layers["A-DOOR"].is_on
    print("   CLI 'layer on A-DOOR' restored layer state! [OK]")

    print("\n=== 6. Testing AutoCAD DXF Export & Roundtrip ===")
    export_path = os.path.abspath("test_roundtrip_export.dxf")
    ok = AutoCADLoader.export_dxf(win.doc, export_path)
    assert ok, "Export DXF failed"
    assert os.path.exists(export_path)

    # Re-import exported file
    doc_reimport = CADDocument()
    res_re = AutoCADLoader.load_file(export_path, doc_reimport)
    assert res_re.success
    assert res_re.object_count > 0
    print(f"   Export and Re-import Roundtrip PASSED ({res_re.object_count} entities) [OK]")

    # Save screenshot of loaded AutoCAD drawing in viewport
    capture_path = os.path.abspath("C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_autocad_file_loaded_display.png")
    pix = win.viewport.grab()
    pix.save(capture_path)
    print(f"   Saved loaded AutoCAD drawing UI capture to: {capture_path} [OK]")

    print("\n==========================================================================")
    print("--- ALL AUTOCAD FILE LOADING & DISPLAY PIPELINE TESTS PASSED 100%! ---")
    print("==========================================================================")

if __name__ == "__main__":
    run_tests()
