import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test Suite: AutoCAD Graphic System (AcGsView) Extents Caching,
AutoCAD Zoom Extents, ViewCube Snap with Auto-Zoom, and Smooth View Transitions (VTOPTIONS).
"""

import sys
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

sys.path.insert(0, "MyCAD")
from ui.main_window import MainWindow
from core.geometry import create_box_mesh, create_cylinder_mesh
from core.document import CADObject

def test_zoom_extents_and_viewcube():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.resize(1000, 700)
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc
    cube = win.viewport.viewcube
    console = win.console

    print("\n=== 1. Testing AcGsView Extents Caching & Invalidation ===")
    extents = vp.get_scene_extents()
    assert extents.is_valid is True, "AcGsView extents should be marked valid after retrieval"
    assert extents.object_count == len(doc.get_all_objects()), "Extents object count should match scene objects"
    print(f"   Initial Extents: min={extents.min_pt}, max={extents.max_pt}, center={extents.center}, radius={extents.radius:.2f}")

    # Add a new object far away: should invalidate cache
    new_mesh = create_box_mesh(10, 10, 10)
    far_obj = CADObject(obj_id=0, name="Far_Box", kind="box", mesh=new_mesh, position=np.array([100.0, 50.0, 100.0], dtype=np.float32))
    doc.add_object(far_obj)
    assert vp._gs_extents.is_valid is False, "Adding an object should invalidate AcGsView extents cache"

    # Re-fetch extents: should re-cache new combined bounds in O(N_objects)
    new_extents = vp.get_scene_extents()
    assert new_extents.is_valid is True, "Extents should be valid after recomputation"
    assert new_extents.max_pt[0] >= 105.0, "New extents max_pt should enclose the new Far_Box"
    print(f"   Updated Extents with Far_Box: max={new_extents.max_pt}, center={new_extents.center}, radius={new_extents.radius:.2f}")

    # Clean up far_obj
    doc.remove_object(far_obj.obj_id)
    assert vp._gs_extents.is_valid is False, "Removing an object should invalidate AcGsView extents cache"
    clean_extents = vp.get_scene_extents()
    assert clean_extents.max_pt[0] < 50.0, "Extents after removal should shrink back"
    print("   AcGsView Extents Caching & Invalidation verified 100%!")

    print("\n=== 2. Testing Pure Zoom Extents (Fit Model with ~15% Margin) ===")
    # Mess up camera position and distance
    vp.target = np.array([500.0, -300.0, 200.0], dtype=np.float32)
    vp.distance = 9999.0

    vp.zoom_extents(animate=False)
    # Check that target is centered on model centroid
    np.testing.assert_allclose(vp.target, clean_extents.center, atol=1e-3,
                               err_msg="zoom_extents should center target exactly at model centroid")
    # Check distance fits within comfortable framing bounds
    assert 20.0 < vp.distance < 120.0, f"zoom_extents should calculate comfortable distance, got {vp.distance}"
    print(f"   zoom_extents framed model: target={vp.target}, distance={vp.distance:.2f}")
    print("   AutoCAD Zoom Extents verified 100%!")

    print("\n=== 3. Testing ViewCube Click Snap & Auto-Zoom Extents ===")
    # A. Click "TOP" face
    cube.press_item = "TOP"
    cube.is_dragging_orbit = False
    cube.is_dragging_widget = False
    ev_rel = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease,
        QtCore.QPointF(50, 50),
        QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    cube.mouseReleaseEvent(ev_rel)
    # Finish any transition immediately to check end state
    vp.finish_camera_transition()

    assert abs(vp.elevation - 89.9) < 0.1, f"ViewCube TOP should set elevation to ~90, got {vp.elevation}"
    np.testing.assert_allclose(vp.target, clean_extents.center, atol=1e-3,
                               err_msg="ViewCube TOP should also auto-zoom to model centroid")
    print(f"   ViewCube TOP Face: az={vp.azimuth:.1f}, el={vp.elevation:.1f}, target={vp.target}, dist={vp.distance:.2f}")

    # B. Click "FRONT" face
    cube.press_item = "FRONT"
    cube.mouseReleaseEvent(ev_rel)
    vp.finish_camera_transition()
    assert abs(vp.azimuth - 0.0) < 0.1 and abs(vp.elevation - 0.0) < 0.1, f"FRONT view expected, got az={vp.azimuth}, el={vp.elevation}"
    np.testing.assert_allclose(vp.target, clean_extents.center, atol=1e-3)
    print(f"   ViewCube FRONT Face: az={vp.azimuth:.1f}, el={vp.elevation:.1f}, target={vp.target}")

    # C. Click "HOME" button
    cube.press_item = "HOME"
    cube.mouseReleaseEvent(ev_rel)
    vp.finish_camera_transition()
    assert abs(vp.azimuth - 45.0) < 0.1 and abs(vp.elevation - 30.0) < 0.1, f"HOME isometric expected, got az={vp.azimuth}, el={vp.elevation}"
    np.testing.assert_allclose(vp.target, clean_extents.center, atol=1e-3)
    print(f"   ViewCube HOME Icon: az={vp.azimuth:.1f}, el={vp.elevation:.1f}, target={vp.target}")

    # D. Click Corner "CORNER_TFR" (Top-Front-Right Isometric)
    cube.press_item = "CORNER_TFR"
    cube.mouseReleaseEvent(ev_rel)
    vp.finish_camera_transition()
    assert abs(vp.azimuth - 45.0) < 0.1 and abs(vp.elevation - 35.264) < 0.2, f"Corner TFR expected, got az={vp.azimuth}, el={vp.elevation}"
    np.testing.assert_allclose(vp.target, clean_extents.center, atol=1e-3)
    print(f"   ViewCube Corner TFR: az={vp.azimuth:.1f}, el={vp.elevation:.1f}, target={vp.target}")

    print("   ViewCube Snap & Auto-Zoom Extents verified 100%!")

    print("\n=== 4. Testing Smooth Camera View Transition (AutoCAD VTOPTIONS) ===")
    vp.azimuth = 0.0
    vp.elevation = 0.0
    vp.distance = 100.0
    vp.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    # Start transition to az=90, el=45, dist=50, target=[10, 20, 30]
    vp.zoom_extents(animate=True, target_azimuth=90.0, target_elevation=45.0)
    assert vp._camera_anim_timer.isActive() is True, "Transition timer should be active during animation"
    
    # Step half-way
    half_frames = vp._anim_total_frames // 2
    for _ in range(half_frames):
        vp._on_camera_anim_step()
    
    assert 0.0 < vp.azimuth < 90.0, f"Azimuth should interpolate halfway, got {vp.azimuth}"
    assert 0.0 < vp.elevation < 45.0, f"Elevation should interpolate halfway, got {vp.elevation}"
    print(f"   Mid-transition state: az={vp.azimuth:.2f}, el={vp.elevation:.2f}, dist={vp.distance:.2f}")

    # Finish transition
    vp.finish_camera_transition()
    assert vp._camera_anim_timer.isActive() is False, "Timer should stop after transition completes"
    assert abs(vp.azimuth - 90.0) < 0.1
    assert abs(vp.elevation - 45.0) < 0.1
    print(f"   Transition finished: az={vp.azimuth:.1f}, el={vp.elevation:.1f}, dist={vp.distance:.2f}")
    print("   AutoCAD VTOPTIONS Camera Transition verified 100%!")

    print("\n=== 5. Testing CLI Commands (ze, zoomextents, zoomextend, z o) ===")
    vp.distance = 5000.0
    console.execute_command("ze")
    assert vp.distance < 150.0, f"'ze' should zoom extents, got {vp.distance}"

    vp.distance = 5000.0
    console.execute_command("zoomextend")
    assert vp.distance < 150.0, f"'zoomextend' should zoom extents, got {vp.distance}"

    vp.distance = 5000.0
    console.execute_command("zoomextents")
    assert vp.distance < 150.0, f"'zoomextents' should zoom extents, got {vp.distance}"

    # Test Zoom Object (z o)
    all_objs = doc.get_all_objects()
    assert len(all_objs) > 0
    doc.select_object(all_objs[0].obj_id)
    vp.distance = 5000.0
    console.execute_command("z o")
    assert vp.distance < 100.0, f"'z o' should zoom to selected object, got {vp.distance}"
    print(f"   Zoom Object (z o) distance: {vp.distance:.2f}")
    print("   CLI Commands verified 100%!")

    # Render visual artifact screenshot
    vp.set_named_view("isometric", zoom_extents=True, animate=False)
    app.processEvents()
    pix = win.grab()
    artifact_path = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_ui_viewcube_zoom_extents.png"
    pix.save(artifact_path)
    print(f"\n   Saved ViewCube Zoom Extents screenshot to: {artifact_path}")

    print("\n==================================================================")
    print("--- ALL ACGSVIEW EXTENTS & VIEWCUBE AUTO-ZOOM FEATURES PASSED! ---")
    print("==================================================================")

if __name__ == "__main__":
    test_zoom_extents_and_viewcube()
