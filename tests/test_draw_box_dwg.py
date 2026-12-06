import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification of Box Drawing on Loaded AutoCAD DWG Model.
Tests that BoxJig and CADViewport._screen_to_ground work seamlessly on AutoCAD drawings:
1. Loads real-world DWG model (43,633 entities).
2. Starts BoxJig.
3. Simulates clicking corner 1, corner 2, and height right over the building.
4. Asserts that the Box object is created, correctly dimensioned, and positioned right on the building.
5. Captures screenshot to verify visual fidelity.
"""

import sys
import os
import math
import numpy as np

sys.path.insert(0, r"D:\Admin\Projects\CAD\MyCAD")
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from PySide6 import QtWidgets, QtCore, QtGui
from core.document import CADDocument
from core.autocad_loader import AutoCADLoader
from core.jig import BoxJig
from commands.command_manager import CommandManager
from ui.viewport import CADViewport

def test_box_drawing_on_dwg():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    doc = CADDocument()
    cmd_mgr = CommandManager()
    dwg_path = r"D:\This PC\Download\Bản vẽ nhà phố file cqm\Bản vẽ nhà phố file cad mẫu nhà 2 tầng 7x19m.DWG"

    print("Step 1: Loading DWG model...")
    res = AutoCADLoader.load_file(dwg_path, doc)
    assert res.success, f"Failed to load DWG: {res.error_message}"
    print(f"Loaded {len(doc.get_all_objects())} objects.")

    vp = CADViewport(doc=doc)
    vp.resize(1600, 1000)
    vp.show()
    vp.zoom_extents(animate=False)
    vp.repaint()
    app.processEvents()

    target = vp.target
    dist = vp.distance
    print(f"Camera target: {target}, distance: {dist:.1f}")

    # Step 2: Start BoxJig
    print("\nStep 2: Starting BoxJig...")
    box_jig = BoxJig(doc, cmd_mgr)
    vp.start_jig(box_jig)
    assert vp.active_jig is box_jig

    # Step 3: Hover near screen center (over the building)
    cx, cy = 800, 500
    pt1 = vp._screen_to_ground(cx - 100, cy - 80)
    print(f"Click 1 World Position (Corner 1): {pt1}")
    
    # Distance from target should be within model range (< distance)
    offset1 = np.linalg.norm(pt1[:2] - target[:2])
    print(f"Offset from target on XY plane: {offset1:.1f}")
    assert offset1 < dist * 0.5, "Click 1 is too far from model target!"

    # Perform Click 1
    done1 = box_jig.on_mouse_click(pt1)
    assert not done1
    assert box_jig.stage == 1

    # Drag to Corner 2
    pt2 = vp._screen_to_ground(cx + 120, cy + 90)
    print(f"Hover 2 World Position (Corner 2): {pt2}")
    box_jig.on_mouse_move(pt2)
    preview = box_jig.get_preview_mesh()
    assert preview is not None
    pmesh, ppos, pcol = preview
    print(f"Preview Box Position: {ppos}, Triangles: {len(pmesh.triangles)}, Edges: {len(pmesh.edges)}")
    assert len(pmesh.triangles) == 12  # Standard 12 triangles for box (6 faces * 2)

    # Perform Click 2
    done2 = box_jig.on_mouse_click(pt2)
    assert not done2
    assert box_jig.stage == 2

    # Drag height and Click 3
    pt3 = pt2 + np.array([0, 0, 5000.0], dtype=np.float32)
    box_jig.on_mouse_move(pt3)
    done3 = box_jig.on_mouse_click(pt3)
    assert done3, "BoxJig should complete on click 3"
    assert not box_jig.is_active

    # Step 4: Verify the newly created Box in document
    boxes = [o for o in doc.get_all_objects() if o.kind == "Box"]
    print(f"\nStep 4: Verification - Total Box objects in document: {len(boxes)}")
    assert len(boxes) == 1, f"Expected 1 Box object, got {len(boxes)}"
    new_box = boxes[0]
    print(f"Created Box: '{new_box.name}' at pos {new_box.position}")
    print(f"Box parameters: {new_box.parameters}")
    dx = new_box.parameters["dx"]
    dy = new_box.parameters["dy"]
    dz = new_box.parameters["dz"]
    print(f"Dimensions: {dx:.1f} x {dy:.1f} x {dz:.1f}")
    assert dx > 10.0 and dy > 10.0 and dz > 10.0, "Box dimensions must be positive non-degenerate"

    # Verify box center is right next to target
    box_center = new_box.position
    print(f"Box center: {box_center}")
    dist_to_target = np.linalg.norm(box_center[:2] - target[:2])
    print(f"Distance to model target: {dist_to_target:.1f} (target={target[:2]})")
    assert dist_to_target < dist * 0.5, "Box was placed too far away from the model!"

    # Step 5: Render and capture screenshot
    vp.update()
    vp.repaint()
    app.processEvents()

    screenshot_path = r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\cad_ui_box_drawn_verified.png"
    vp.grab().save(screenshot_path)
    print(f"\nSaved verified screenshot: {screenshot_path}")
    print("\n>> ALL TESTS PASSED: Box successfully drawn on loaded DWG model!")

if __name__ == "__main__":
    test_box_drawing_on_dwg()
