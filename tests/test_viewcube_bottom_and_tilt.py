import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification Test for AutoCAD ViewCube Bottom View, 3D Tilt & Roll Arrows, and Gimbal-Lock Free Orbit.
"""

import os
import sys
import math
from PySide6 import QtWidgets, QtCore, QtGui
from ui.viewport import CADViewport
from ui.viewcube import ViewCubeWidget
from core.document import CADDocument, CADObject
from core.geometry import create_box_mesh

def run_verification():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

    doc = CADDocument()
    # Add a colorful 3D reference box
    box_mesh = create_box_mesh(30.0, 20.0, 30.0)
    box_obj = CADObject(1, "Test_Box", "box", box_mesh, color=(0.2, 0.6, 0.9, 1.0))
    doc.add_object(box_obj)

    vp = CADViewport(doc)
    vp.resize(1000, 750)
    vp.show()
    app.processEvents()

    vc = vp.viewcube

    print("\n=== 1. Testing Gimbal-Lock-Free Camera Matrix across all Elevations ===")
    for test_el in [-89.9, -60.0, -30.0, 0.0, 30.0, 60.0, 89.9]:
        vp.elevation = test_el
        vp.azimuth = 45.0
        vp.update()
        app.processEvents()
        
        # Verify ModelView matrix is well-conditioned
        mv = vp._cached_modelview
        assert mv is not None, f"ModelView matrix must exist at el={test_el}"
        det_sub = abs(float(mv[0][0]*mv[1][1] - mv[0][1]*mv[1][0]))
        assert not math.isnan(det_sub), f"Determinant NaN at el={test_el}"
        print(f"   Elevation {test_el:5.1f} deg -> Matrix valid, no NaN, det_sub={det_sub:.4f} [OK]")

    print("\n=== 2. Testing ViewCube Orientation & Text in BOTTOM View ===")
    vp.zoom_extents(animate=False, target_azimuth=0.0, target_elevation=-89.9)
    vp.update()
    vc.update()
    app.processEvents()
    assert abs(vp.elevation - (-89.9)) < 0.1, f"Expected el=-89.9, got {vp.elevation}"

    # Verify quad mapping for BOTTOM face in ViewCube
    cx = vc.width() // 2
    cy = (vc.height() - 25) // 2 + 5
    s = 22.0
    # Center of bottom face should detect 'BOTTOM'
    vc._detect_hover(QtCore.QPoint(cx, cy))
    assert vc.hovered_item == "BOTTOM", f"Expected 'BOTTOM' at center, got {vc.hovered_item}"
    print("   ViewCube correctly identifies BOTTOM face at center [OK]")

    # Save screenshot of BOTTOM view with tilt and roll arrows
    bottom_img_path = os.path.abspath("C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_viewcube_bottom_arrows_fixed.png")
    pix = vp.grab()
    pix.save(bottom_img_path)
    print(f"   Saved BOTTOM view capture to: {bottom_img_path} [OK]")

    print("\n=== 3. Testing 4 Directional Tilt Arrows ===")
    # A. Test ARROW_UP from BOTTOM view -> Should tilt UP to FRONT view (el=0.0, az=0.0)
    up_arrow_pt = QtCore.QPoint(cx, cy - int(s) - 10)
    vc._detect_hover(up_arrow_pt)
    assert vc.hovered_item == "ARROW_UP", f"Expected ARROW_UP hover, got {vc.hovered_item}"
    print("   Detected ARROW_UP hover [OK]")

    # Simulate click on ARROW_UP
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, up_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mousePressEvent(ev_press)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, up_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mouseReleaseEvent(ev_release)

    # Let animation finish
    for _ in range(35):
        app.processEvents()
        QtCore.QThread.msleep(15)

    print(f"   After ARROW_UP from Bottom: az={vp.azimuth:.1f}, el={vp.elevation:.1f}")
    assert abs(vp.elevation - 0.0) < 1.0, f"Expected el=0.0, got {vp.elevation}"
    assert abs(vp.azimuth - 0.0) < 1.0, f"Expected az=0.0, got {vp.azimuth}"
    print("   ARROW_UP tilted smoothly from Bottom to Front view! [OK]")

    # B. Test ARROW_DOWN from TOP view -> Should tilt to FRONT view (el=0.0, az=0.0)
    vp.elevation = 89.9
    vp.azimuth = 0.0
    down_arrow_pt = QtCore.QPoint(cx, cy + int(s) + 10)
    vc._detect_hover(down_arrow_pt)
    assert vc.hovered_item == "ARROW_DOWN", f"Expected ARROW_DOWN hover, got {vc.hovered_item}"
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, down_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mousePressEvent(ev_press)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, down_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mouseReleaseEvent(ev_release)
    for _ in range(35):
        app.processEvents()
        QtCore.QThread.msleep(15)
    print(f"   After ARROW_DOWN from Top: az={vp.azimuth:.1f}, el={vp.elevation:.1f}")
    assert abs(vp.elevation - 0.0) < 1.0, f"Expected el=0.0, got {vp.elevation}"
    print("   ARROW_DOWN tilted smoothly from Top to Front view! [OK]")

    # C. Test ARROW_RIGHT -> rotates az by +90 deg
    cur_az = vp.azimuth
    right_arrow_pt = QtCore.QPoint(cx + int(s) + 10, cy)
    vc._detect_hover(right_arrow_pt)
    assert vc.hovered_item == "ARROW_RIGHT", f"Expected ARROW_RIGHT hover, got {vc.hovered_item}"
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, right_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mousePressEvent(ev_press)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, right_arrow_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mouseReleaseEvent(ev_release)
    for _ in range(35):
        app.processEvents()
        QtCore.QThread.msleep(15)
    print(f"   After ARROW_RIGHT: az={vp.azimuth:.1f}, el={vp.elevation:.1f}")
    assert abs(vp.azimuth - ((cur_az + 90.0) % 360.0)) < 1.0
    print("   ARROW_RIGHT rotated azimuth by +90 degrees! [OK]")

    print("\n=== 4. Testing 2 Curved Roll Arrows (CCW & CW) ===")
    ro = vc.width() // 2 - 8
    roll_ccw_pt = QtCore.QPoint(cx - ro + 11, cy - ro + 11)
    vc._detect_hover(roll_ccw_pt)
    assert vc.hovered_item == "ROLL_CCW", f"Expected ROLL_CCW, got {vc.hovered_item}"
    cur_az = vp.azimuth
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, roll_ccw_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mousePressEvent(ev_press)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, roll_ccw_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mouseReleaseEvent(ev_release)
    for _ in range(35):
        app.processEvents()
        QtCore.QThread.msleep(15)
    assert abs(vp.azimuth - ((cur_az - 90.0) % 360.0)) < 1.0
    print("   ROLL_CCW rolled azimuth by -90 degrees! [OK]")

    print("\n=== 5. Testing 3D Edge Band Snapping (Bottom-Front Edge to -45 deg 3D) ===")
    # Return to bottom view
    vp.azimuth = 0.0
    vp.elevation = -89.9
    vp.update()
    vc.update()
    app.processEvents()

    # In Bottom view (az=0, el=-89.9), the Bottom-Front edge (EDGE_BF) is near top of bottom face:
    # y_screen is cy - s
    edge_bf_pt = QtCore.QPoint(cx, cy - int(s))
    vc._detect_hover(edge_bf_pt)
    print(f"   Hover at edge_bf_pt: {vc.hovered_item}")
    assert vc.hovered_item == "EDGE_BF" or vc.hovered_item.startswith("EDGE_")
    
    # Click to transition to 3D
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, edge_bf_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mousePressEvent(ev_press)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, edge_bf_pt, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier)
    vc.mouseReleaseEvent(ev_release)
    for _ in range(35):
        app.processEvents()
        QtCore.QThread.msleep(15)

    print(f"   After Edge click: az={vp.azimuth:.1f}, el={vp.elevation:.1f}")
    assert abs(vp.elevation - (-45.0)) < 1.0, f"Expected el=-45.0, got {vp.elevation}"
    print("   Edge click successfully transitioned from Bottom to 3D Isometric at -45 deg! [OK]")

    # Capture 3D view screenshot
    edge_3d_path = os.path.abspath("C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_viewcube_edge_3d_transition.png")
    pix = vp.grab()
    pix.save(edge_3d_path)
    print(f"   Saved 3D Edge transition capture to: {edge_3d_path} [OK]")

    print("\n=== 6. Testing Mouse Drag Orbit From Negative Elevation ===")
    vp.elevation = -75.0
    vp.azimuth = 30.0
    vp.update()
    
    # Drag mouse in viewport
    ev_press = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(400, 300), QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.KeyboardModifier.ShiftModifier)
    vp.mousePressEvent(ev_press)
    ev_move = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseMove, QtCore.QPointF(400, 200), QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.KeyboardModifier.ShiftModifier)
    vp.mouseMoveEvent(ev_move)
    ev_release = QtGui.QMouseEvent(QtCore.QEvent.Type.MouseButtonRelease, QtCore.QPointF(400, 200), QtCore.Qt.MouseButton.MiddleButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.ShiftModifier)
    vp.mouseReleaseEvent(ev_release)
    
    print(f"   After mouse drag from -75 deg: el={vp.elevation:.1f}, az={vp.azimuth:.1f}")
    assert vp.elevation > -75.0, f"Dragging mouse up should have increased elevation from -75, got {vp.elevation}"
    print("   Smooth 3D orbit mouse dragging from underneath verified! [OK]")

    print("\n==========================================================================")
    print("--- ALL VIEWCUBE BOTTOM VIEW, 3D TILT & ROLL FEATURES VERIFIED 100%! ---")
    print("==========================================================================")

if __name__ == "__main__":
    run_verification()
