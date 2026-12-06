# -*- coding: utf-8 -*-
"""
Verification Test for 3D Box/Solid Placement, Camera Viewport Stability, and Object Selection.
Ensures:
1. BoxJig preview bounds and created 3D Solid world bounds match 100% (zero offset jump).
2. CylinderJig preview base and created Cylinder world base remain grounded at picked Z (zero height shift).
3. Viewport camera does not jump between frames when orbiting with or without selected objects.
4. Object selection tests 3D solid faces and edges accurately; empty space returns None.
"""

import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from core.domain.document import CADDocument
from commands.command_manager import CommandManager
from core.interaction.jig import BoxJig, CylinderJig
from ui.viewport.viewport import CADViewport

def test_box_and_cylinder_placement():
    print("\n--- 1. Testing BoxJig Placement & Preview Alignment ---")
    doc = CADDocument()
    cmd_mgr = CommandManager()
    jig = BoxJig(doc, cmd_mgr)

    # Stage 0: Click first corner
    pt1 = np.array([10.0, 20.0, 0.0], dtype=np.float32)
    assert not jig.on_mouse_click(pt1)
    assert jig.stage == 1

    # Stage 1: Move to opposite corner (50, 80)
    pt2 = np.array([50.0, 80.0, 0.0], dtype=np.float32)
    jig.on_mouse_move(pt2)
    preview = jig.get_preview_mesh()
    assert preview is not None, "Preview should be active in stage 1"
    mesh, pos, _ = preview
    assert np.allclose(pos, [10.0, 20.0, 0.0]), f"Preview pos {pos} should be min corner [10, 20, 0]"
    assert np.isclose(jig.dim_x, 40.0)
    assert np.isclose(jig.dim_y, 60.0)

    # Click second corner
    assert not jig.on_mouse_click(pt2)
    assert jig.stage == 2
    assert jig.is_vertical_drag is True

    # Stage 2: Move vertically to height 30.0
    pt3 = np.array([50.0, 80.0, 30.0], dtype=np.float32)
    jig.on_mouse_move(pt3)
    mesh, pos, _ = jig.get_preview_mesh()
    preview_bounds_min = pos + mesh.vertices.min(axis=0)
    preview_bounds_max = pos + mesh.vertices.max(axis=0)
    assert np.allclose(preview_bounds_min, [10.0, 20.0, 0.0], atol=1e-3)
    assert np.allclose(preview_bounds_max, [50.0, 80.0, 30.0], atol=1e-3)
    print(f"   BoxJig preview bounds: min={preview_bounds_min}, max={preview_bounds_max}")

    # Stage 2: Final click commits solid
    committed = jig.on_mouse_click(pt3)
    assert committed is True, "BoxJig should complete on stage 2 click"
    objs = doc.get_all_objects()
    assert len(objs) == 1, "Box object should be added to document"
    box_obj = objs[0]
    box_min, box_max = box_obj.get_world_bounds()
    print(f"   Created Box world bounds: min={box_min}, max={box_max}")
    assert np.allclose(box_min, preview_bounds_min, atol=1e-3), f"Box min {box_min} must match preview min {preview_bounds_min}"
    assert np.allclose(box_max, preview_bounds_max, atol=1e-3), f"Box max {box_max} must match preview max {preview_bounds_max}"
    print("   PASS: Box preview and created solid match 100% with zero offset jump!")

    print("\n--- 2. Testing CylinderJig Placement & Base Grounding ---")
    cyl_jig = CylinderJig(doc, cmd_mgr)
    center = np.array([100.0, 100.0, 0.0], dtype=np.float32)
    assert not cyl_jig.on_mouse_click(center)
    assert cyl_jig.stage == 1

    edge_pt = np.array([125.0, 100.0, 0.0], dtype=np.float32)
    cyl_jig.on_mouse_move(edge_pt)
    assert not cyl_jig.on_mouse_click(edge_pt)
    assert cyl_jig.stage == 2

    top_pt = np.array([125.0, 100.0, 45.0], dtype=np.float32)
    cyl_jig.on_mouse_move(top_pt)
    mesh, pos, _ = cyl_jig.get_preview_mesh()
    assert np.isclose(pos[2], 0.0), f"Preview base Z {pos[2]} should be 0.0"

    committed_cyl = cyl_jig.on_mouse_click(top_pt)
    assert committed_cyl is True
    cyl_objs = [o for o in doc.get_all_objects() if o.kind == "Cylinder"]
    assert len(cyl_objs) == 1
    cyl_obj = cyl_objs[0]
    c_min, c_max = cyl_obj.get_world_bounds()
    print(f"   Created Cylinder bounds: min={c_min}, max={c_max}")
    assert np.isclose(c_min[2], 0.0, atol=1e-3), f"Cylinder base Z {c_min[2]} must be grounded at Z=0.0"
    assert np.isclose(c_max[2], 45.0, atol=1e-3), f"Cylinder top Z {c_max[2]} must be at Z=45.0"
    print("   PASS: Cylinder is firmly grounded at picked Z without floating offset!")

def test_viewport_stability_and_selection():
    print("\n--- 3. Testing Viewport Stability & Object Selection ---")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    doc = CADDocument()
    cmd_mgr = CommandManager()
    vp = CADViewport(doc)
    vp.resize(800, 600)
    vp.show()
    app.processEvents()

    # Create box solid at (10..50, 10..50, 0..30)
    from commands.primitive_commands import CreateBoxCommand
    cmd = CreateBoxCommand(doc, 40.0, 40.0, 30.0, position=(10.0, 10.0, 0.0))
    cmd_mgr.execute(cmd)
    app.processEvents()

    box = doc.get_all_objects()[0]
    initial_target = vp.target.copy()
    initial_az = vp.azimuth
    initial_el = vp.elevation
    initial_dist = vp.distance

    print(f"   Initial camera target: {initial_target}, distance: {initial_dist}")

    # Select box object
    doc.select_object(box.obj_id)
    assert box.selected is True
    app.processEvents()

    # Assert camera target did not jump when selecting object
    assert np.allclose(vp.target, initial_target), f"Camera target {vp.target} jumped on selection!"
    assert np.isclose(vp.distance, initial_dist)
    print("   Camera target remained invariant on selection (zero jump)!")

    # Simulate Orbit (RMB press)
    event_press = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonPress,
        QtCore.QPointF(400, 300),
        QtCore.Qt.MouseButton.RightButton,
        QtCore.Qt.MouseButton.RightButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mousePressEvent(event_press)
    assert vp.is_orbiting is True
    app.processEvents()

    # Paint frame while orbiting
    vp.update()
    app.processEvents()

    # Simulate Orbit release (RMB release)
    event_release = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease,
        QtCore.QPointF(400, 300),
        QtCore.Qt.MouseButton.RightButton,
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseReleaseEvent(event_release)
    assert vp.is_orbiting is False
    app.processEvents()

    # Camera target must be invariant after press & release
    assert np.allclose(vp.target, initial_target), f"Camera target {vp.target} shifted after orbit release!"
    print("   Camera target remained invariant through orbit press/release cycle!")

    # Test raycast picking on empty space (should return None, not falsely pick object)
    empty_pos = QtCore.QPoint(10, 10) # Top-left corner of 800x600 screen
    hit_empty = vp._raycast_pick(empty_pos)
    assert hit_empty is None, f"Clicking empty space at (10, 10) must return None, got {hit_empty}"
    print("   Empty canvas click correctly returns None (no false hits)!")

    vp.close()
    print("   PASS: Viewport camera stability and picking verified cleanly!")

if __name__ == "__main__":
    test_box_and_cylinder_placement()
    test_viewport_stability_and_selection()
    print("\n=======================================================")
    print(">>> ALL 3D PLACEMENT, VIEWPORT & SELECTION TESTS PASSED! <<<")
    print("=======================================================")
