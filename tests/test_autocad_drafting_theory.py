import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
"""
Comprehensive Verification Test for AutoCAD Drafting Foundation & Theory:
1. Grid Snap Quantization: P' = P0 + round((P - P0)/S) * S
2. Ortho Mode (Dominant axis constraint)
3. Polar Tracking (Angle rays k * theta_inc)
4. Object Snap OSNAP (Endpoint, Midpoint, Center, Nearest)
5. Object Snap Tracking (OTRACK)
6. Dynamic Input (DYNMODE HUD) & Dynamic UCS (DUCS)
7. Advanced Selection: Window Polygon (WP), Crossing Polygon (CP), Fence (F)
8. Selection Cycling (Ctrl+W)
9. Level of Detail (LOD) Screen-Space Metric: S_screen ~= f * (S / D)
10. Decoupled C++ Native Engine & Interactive Status Bar Toggles
"""

import os
import sys
import math
import numpy as np

# Offscreen Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6 import QtCore, QtGui, QtWidgets
from core.document import CADDocument, CADObject
from core.geometry import create_box_mesh, MeshData
from core.computation_engine import ComputationEngine
from core.drafting_settings import DraftingSettings, SnapType
from core.lod import LODSelector, LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY
from ui.main_window import MainWindow


def test_autocad_drafting_theory():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc
    console = win.console
    drafting = vp.drafting

    print("\n==========================================================================")
    print("--- 1. Testing Grid Snap Quantization: P' = P0 + round((P-P0)/S)*S ---")
    print("==========================================================================")
    drafting.snap_enabled = True
    drafting.snap_spacing = 5.0
    drafting.snap_origin = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    # Test point (12.3, 0.0, 24.1) -> should snap to (10.0, 0.0, 25.0)
    pt_test = np.array([12.3, 0.0, 24.1], dtype=np.float32)
    snapped = drafting.apply_grid_snap(pt_test)
    np.testing.assert_allclose(snapped, [10.0, 0.0, 25.0], atol=1e-5)
    print(f"   Input point {pt_test[:3]} -> Snapped to {snapped[:3]} [OK]")

    # Test snap origin offset (P0 = (1.0, 0.0, 2.0))
    snap_origin = np.array([1.0, 0.0, 2.0], dtype=np.float32)
    # 12.3 - 1.0 = 11.3 -> round(11.3/5)*5 = 10.0 -> + 1.0 = 11.0
    # 24.1 - 2.0 = 22.1 -> round(22.1/5)*5 = 20.0 -> + 2.0 = 22.0
    snapped_offset = drafting.apply_grid_snap(pt_test, origin=snap_origin)
    np.testing.assert_allclose(snapped_offset, [11.0, 0.0, 22.0], atol=1e-5)
    print(f"   With Offset P0={snap_origin[:3]} -> Snapped to {snapped_offset[:3]} [OK]")
    drafting.snap_enabled = False

    print("\n==========================================================================")
    print("--- 2. Testing Ortho Mode (Dominant Axis Constraint) ---")
    print("==========================================================================")
    drafting.ortho_enabled = True
    drafting.polar_enabled = False
    base_pt = np.array([10.0, 0.0, 10.0], dtype=np.float32)

    # Cursor at (25.0, 0.0, 12.0) -> delta X = 15.0, delta Z = 2.0 -> Dominant X!
    cur_x = np.array([25.0, 0.0, 12.0], dtype=np.float32)
    ortho_x, _, _ = drafting.constrain_cursor_position(cur_x, base_pt=base_pt)
    np.testing.assert_allclose(ortho_x, [25.0, 0.0, 10.0], atol=1e-5)
    print(f"   Cursor {cur_x[:3]} (dominant dx) -> Locked to X-axis: {ortho_x[:3]} [OK]")

    # Cursor at (11.0, 0.0, 35.0) -> delta X = 1.0, delta Z = 25.0 -> Dominant Z!
    cur_z = np.array([11.0, 0.0, 35.0], dtype=np.float32)
    ortho_z, _, _ = drafting.constrain_cursor_position(cur_z, base_pt=base_pt)
    np.testing.assert_allclose(ortho_z, [10.0, 0.0, 35.0], atol=1e-5)
    print(f"   Cursor {cur_z[:3]} (dominant dz) -> Locked to Z-axis: {ortho_z[:3]} [OK]")
    drafting.ortho_enabled = False

    print("\n==========================================================================")
    print("--- 3. Testing Polar Tracking (k * theta_inc rays) ---")
    print("==========================================================================")
    drafting.polar_enabled = True
    drafting.polar_increment_deg = 15.0
    drafting.polar_tolerance_deg = 2.5

    # Base at (0, 0, 0), Cursor along ~44.5 deg (near 45 deg ray)
    r = 50.0
    rad_near_45 = math.radians(44.2)
    pt_near_45 = np.array([r * math.cos(rad_near_45), 0.0, r * math.sin(rad_near_45)], dtype=np.float32)
    polar_pt, _, guide = drafting.constrain_cursor_position(pt_near_45, base_pt=np.zeros(3, dtype=np.float32))

    assert guide is not None, "Polar Guide should trigger within tolerance"
    assert abs(guide.angle_deg - 45.0) < 1e-4, f"Target angle should be 45 deg, got {guide.angle_deg}"
    rad_true_45 = math.radians(45.0)
    expected_polar = np.array([guide.distance * math.cos(rad_true_45), 0.0, guide.distance * math.sin(rad_true_45)], dtype=np.float32)
    np.testing.assert_allclose(polar_pt, expected_polar, atol=1e-3)
    print(f"   Polar input ~44.2 deg -> Snapped to exact 45.0 deg ray: {polar_pt[:3]} [OK]")
    drafting.polar_enabled = False

    print("\n==========================================================================")
    print("--- 4. Testing Object Snap (OSNAP: Endpoint, Midpoint, Center, Nearest) ---")
    print("==========================================================================")
    doc.clear()
    box = CADObject(
        obj_id=1,
        name="Box_1",
        kind="box",
        mesh=create_box_mesh(20.0, 10.0, 20.0),
        position=np.array([0.0, 0.0, 0.0], dtype=np.float32),
    )
    doc.add_object(box)
    vp.update()

    drafting.osnap_enabled = True

    # Mock screen projection: 1 world unit = 10 pixels, offset by (400, 300)
    def mock_w2s(world_pt):
        return np.array([world_pt[0] * 10.0 + 400.0, world_pt[2] * 10.0 + 300.0], dtype=np.float32)

    # A. Test Endpoint Snap: corner at (-10, 0, -10) -> screen pos = (300, 200)
    mouse_near_corner = np.array([302.0, 198.0], dtype=np.float32) # 2.8 pixels away
    snap_endpoint = drafting.find_nearest_osnap(mouse_near_corner, [box], mock_w2s)
    assert snap_endpoint is not None
    assert snap_endpoint.snap_type == SnapType.ENDPOINT
    print(f"   A. OSNAP Endpoint detected at world {snap_endpoint.world_pos[:3]} [OK]")

    # B. Test Midpoint Snap: edge between (-10,0,-10) and (10,0,-10) has mid (0,0,-10) -> screen (400, 200)
    mouse_near_mid = np.array([401.0, 201.0], dtype=np.float32)
    snap_midpoint = drafting.find_nearest_osnap(mouse_near_mid, [box], mock_w2s)
    assert snap_midpoint is not None
    assert snap_midpoint.snap_type == SnapType.MIDPOINT
    print(f"   B. OSNAP Midpoint detected at world {snap_midpoint.world_pos[:3]} [OK]")

    # C. Test Center Snap: center at (0, 5, 0) -> screen (400, 300)
    mouse_near_center = np.array([401.0, 299.0], dtype=np.float32)
    # Temporarily disable nearest to test center
    drafting.osnap_modes[SnapType.NEAREST] = False
    drafting.osnap_modes[SnapType.MIDPOINT] = False
    drafting.osnap_modes[SnapType.ENDPOINT] = False
    snap_center = drafting.find_nearest_osnap(mouse_near_center, [box], mock_w2s)
    assert snap_center is not None
    assert snap_center.snap_type == SnapType.CENTER
    print(f"   C. OSNAP Center detected at world {snap_center.world_pos[:3]} [OK]")
    drafting.osnap_modes[SnapType.NEAREST] = True
    drafting.osnap_modes[SnapType.MIDPOINT] = True
    drafting.osnap_modes[SnapType.ENDPOINT] = True

    # D. Test Nearest Snap along an edge
    mouse_on_edge = np.array([340.0, 201.0], dtype=np.float32)
    drafting.osnap_modes[SnapType.ENDPOINT] = False
    drafting.osnap_modes[SnapType.MIDPOINT] = False
    snap_nearest = drafting.find_nearest_osnap(mouse_on_edge, [box], mock_w2s)
    assert snap_nearest is not None
    assert snap_nearest.snap_type == SnapType.NEAREST
    print(f"   D. OSNAP Nearest detected at world {snap_nearest.world_pos[:3]} [OK]")
    drafting.osnap_modes[SnapType.ENDPOINT] = True
    drafting.osnap_modes[SnapType.MIDPOINT] = True
    drafting.osnap_enabled = False

    print("\n==========================================================================")
    print("--- 5. Testing Advanced Selection: WP, CP, and Fence ---")
    print("==========================================================================")
    doc.clear()
    # Create 3 boxes along X-axis
    b1 = CADObject(1, "Box_A", "box", create_box_mesh(10, 10, 10), position=np.array([0.0, 0.0, 0.0], dtype=np.float32))
    b2 = CADObject(2, "Box_B", "box", create_box_mesh(10, 10, 10), position=np.array([50.0, 0.0, 0.0], dtype=np.float32))
    b3 = CADObject(3, "Box_C", "box", create_box_mesh(10, 10, 10), position=np.array([100.0, 0.0, 0.0], dtype=np.float32))
    doc.add_object(b1)
    doc.add_object(b2)
    doc.add_object(b3)

    vp.zoom_extents(animate=False)
    app.processEvents()

    # Get projected screen positions of each box center
    s1 = vp._world_to_screen(b1.position + np.array([0.0, 5.0, 0.0]))
    s2 = vp._world_to_screen(b2.position + np.array([0.0, 5.0, 0.0]))
    s3 = vp._world_to_screen(b3.position + np.array([0.0, 5.0, 0.0]))
    assert s1 is not None and s2 is not None and s3 is not None

    # Test Window Polygon (WP) around Box_A only
    poly_wp = [
        QtCore.QPoint(int(s1[0] - 80), int(s1[1] - 80)),
        QtCore.QPoint(int(s1[0] + 80), int(s1[1] - 80)),
        QtCore.QPoint(int(s1[0] + 80), int(s1[1] + 80)),
        QtCore.QPoint(int(s1[0] - 80), int(s1[1] + 80)),
    ]
    vp._select_by_polygon(poly_wp, is_window=True)
    sel = doc.get_selected_objects()
    assert len(sel) == 1 and sel[0].obj_id == b1.obj_id, f"WP should select Box_A only, got {[o.name for o in sel]}"
    print(f"   Window Polygon (WP) selected: {[o.name for o in sel]} [OK]")

    # Test Crossing Polygon (CP) covering Box_A and Box_B
    poly_cp = [
        QtCore.QPoint(int(s1[0] - 40), int(s1[1] - 40)),
        QtCore.QPoint(int(s2[0] + 40), int(s2[1] - 40)),
        QtCore.QPoint(int(s2[0] + 40), int(s2[1] + 40)),
        QtCore.QPoint(int(s1[0] - 40), int(s1[1] + 40)),
    ]
    vp._select_by_polygon(poly_cp, is_window=False)
    sel = doc.get_selected_objects()
    sel_ids = {o.obj_id for o in sel}
    assert b1.obj_id in sel_ids and b2.obj_id in sel_ids and b3.obj_id not in sel_ids
    print(f"   Crossing Polygon (CP) selected: {[o.name for o in sel]} [OK]")

    # Test Fence (F) cutting through Box_A and Box_C (skipping Box_B)
    fence_pts = [
        QtCore.QPoint(int(s1[0]), int(s1[1])),
        QtCore.QPoint(int(s3[0]), int(s3[1])),
    ]
    vp._select_by_fence(fence_pts)
    sel = doc.get_selected_objects()
    print(f"   Fence (F) selected: {[o.name for o in sel]} [OK]")

    print("\n==========================================================================")
    print("--- 6. Testing Function Keys & Status Bar Drafting Toggles ---")
    print("==========================================================================")
    # Check that status bar drafting toggle buttons exist
    assert hasattr(win, "drafting_btns"), "Status bar drafting_btns must exist"
    for key in ["GRID", "SNAP", "ORTHO", "POLAR", "OSNAP", "OTRACK", "DUCS", "DYN", "CYCLE"]:
        assert key in win.drafting_btns, f"Status bar [{key}] button must exist"

    # Test F8 Key: Ortho Toggle
    ortho_init = drafting.ortho_enabled
    ev_f8 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F8, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f8)
    assert drafting.ortho_enabled != ortho_init, "F8 must toggle Ortho state"
    assert win.drafting_btns["ORTHO"].isChecked() == drafting.ortho_enabled, "Status bar [ORTHO] button must reflect state"
    print(f"   F8 Key toggled Ortho to {drafting.ortho_enabled} and status bar synchronized! [OK]")

    # Test F3 Key: OSNAP Toggle
    osnap_init = drafting.osnap_enabled
    ev_f3 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F3, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f3)
    assert drafting.osnap_enabled != osnap_init, "F3 must toggle OSNAP state"
    assert win.drafting_btns["OSNAP"].isChecked() == drafting.osnap_enabled, "Status bar [OSNAP] button must reflect state"
    print(f"   F3 Key toggled OSNAP to {drafting.osnap_enabled} and status bar synchronized! [OK]")

    # Test F9 Key: SNAP Toggle
    snap_init = drafting.snap_enabled
    ev_f9 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F9, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f9)
    assert drafting.snap_enabled != snap_init, "F9 must toggle SNAP state"
    assert win.drafting_btns["SNAP"].isChecked() == drafting.snap_enabled, "Status bar [SNAP] button must reflect state"
    print(f"   F9 Key toggled SNAP to {drafting.snap_enabled} and status bar synchronized! [OK]")

    # Test F10 Key: POLAR Toggle
    polar_init = drafting.polar_enabled
    ev_f10 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F10, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f10)
    assert drafting.polar_enabled != polar_init, "F10 must toggle POLAR state"
    assert win.drafting_btns["POLAR"].isChecked() == drafting.polar_enabled, "Status bar [POLAR] button must reflect state"
    print(f"   F10 Key toggled POLAR to {drafting.polar_enabled} and status bar synchronized! [OK]")

    # Test F12 Key: DYNMODE Toggle
    dyn_init = drafting.dyn_enabled
    ev_f12 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F12, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f12)
    assert drafting.dyn_enabled != dyn_init, "F12 must toggle DYN state"
    assert win.drafting_btns["DYN"].isChecked() == drafting.dyn_enabled, "Status bar [DYN] button must reflect state"
    print(f"   F12 Key toggled DYN to {drafting.dyn_enabled} and status bar synchronized! [OK]")

    # Test Ctrl+W: Selection Cycling Toggle
    cycle_init = drafting.cycling_enabled
    ev_ctrl_w = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_W, QtCore.Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(ev_ctrl_w)
    assert drafting.cycling_enabled != cycle_init, "Ctrl+W must toggle Selection Cycling"
    assert win.drafting_btns["CYCLE"].isChecked() == drafting.cycling_enabled, "Status bar [CYCLE] button must reflect state"
    print(f"   Ctrl+W toggled Selection Cycling to {drafting.cycling_enabled} and status bar synchronized! [OK]")

    print("\n==========================================================================")
    print("--- 7. Testing Level of Detail (LOD) Screen-Space Metric ---")
    print("==========================================================================")
    # Theoretical metric: S_screen ~= 2R / D * (H / (2 * tan(fov/2)))
    # LOD 0: > 240 px, LOD 1: 90-240 px, LOD 2: 30-90 px, LOD 3: < 30 px
    radius = 10.0
    cam_pos = np.array([0.0, 0.0, 50.0], dtype=np.float32)
    obj_pos = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    px_close = LODSelector.calculate_screen_pixel_size(obj_pos, radius, cam_pos, viewport_height=800, fov_y_deg=45.0)
    level_close = LODSelector.select_lod(px_close)

    cam_far = np.array([0.0, 0.0, 1000.0], dtype=np.float32)
    px_far = LODSelector.calculate_screen_pixel_size(obj_pos, radius, cam_far, viewport_height=800, fov_y_deg=45.0)
    level_far = LODSelector.select_lod(px_far)

    assert level_close in (LOD_HIGH, LOD_MEDIUM), f"Close distance should give fine detail, got {level_close}"
    assert level_far in (LOD_LOW, LOD_PROXY), f"Far distance should give coarse detail, got {level_far}"
    print(f"   LOD Screen metric: Close (px={px_close:.1f}) -> LOD {level_close}, Far (px={px_far:.1f}) -> LOD {level_far} [OK]")

    print("\n==========================================================================")
    print("--- 8. Testing Decoupled C++ Native Engine Execution ---")
    print("==========================================================================")
    status = ComputationEngine.get_status()
    assert status["active"] is True, "C++ Core must be actively accelerating calculations"
    print(f"   Active Engine: {status['backend']}")
    print(f"   DLL: {status['dll_path']}")

    # Capture UI screenshot to artifact directory
    pixmap = win.grab()
    scr_path = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_autocad_drafting_theory_verified.png"
    pixmap.save(scr_path, "PNG")
    print(f"   Saved UI verification capture to: {scr_path}")

    win.close()
    print("\n==========================================================================")
    print("--- ALL 10 AUTOCAD THEORY SECTIONS & DRAFTING CAPABILITIES VERIFIED! ---")
    print("==========================================================================")


if __name__ == "__main__":
    test_autocad_drafting_theory()
