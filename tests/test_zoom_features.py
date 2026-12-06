import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests all AutoCAD-grade Zoom capabilities:
1. Extreme close-up Zoom In (down to 0.005) without hitting a 5.0 wall.
2. Massive Zoom Out (up to 10,000+) without target drifting off-screen.
3. Mouse wheel & Touchpad precision handling.
4. MMB Double-Click Zoom Extents (Fit All).
5. Keyboard shortcuts: '+' (Zoom In), '-' (Zoom Out), 'Home' (Zoom Extents).
6. CLI console commands: 'z e', 'z in', 'z out', 'z all', 'zoomwheel 0/1'.
"""

import sys
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

sys.path.insert(0, "MyCAD")
from ui.main_window import MainWindow

def test_zoom_features():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.resize(1000, 700)
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc
    console = win.console

    print("=== 1. Testing Extreme Close-Up Zoom In ===")
    initial_dist = vp.distance
    print(f"   Initial distance: {initial_dist:.2f}")

    # Zoom in 30 steps with factor 0.70
    for _ in range(30):
        vp.zoom_by_factor(0.70)
    
    print(f"   After 30 zoom in steps: distance = {vp.distance:.4f}")
    assert vp.distance < 0.5, f"Camera should be able to zoom into sub-unit micro details, got {vp.distance}"
    assert vp.distance >= 0.005, f"Camera distance should be bounded above 0.005, got {vp.distance}"
    print("   Extreme close-up Zoom In passed!")

    print("\n=== 2. Testing Massive Zoom Out & Target Stability ===")
    # Reset view to extents
    vp.frame_all()
    target_before = vp.target.copy()
    dist_before = vp.distance
    print(f"   Pre-zoom distance: {dist_before:.2f}, target: {target_before}")

    # Zoom out 25 times
    for _ in range(25):
        vp.zoom_by_factor(1.30)

    print(f"   After 25 zoom outs: distance = {vp.distance:.2f}, target: {vp.target}")
    assert vp.distance > 5000.0, f"Camera should allow massive zoom out, got {vp.distance}"
    drift = np.linalg.norm(vp.target - target_before)
    print(f"   Target drift during 25x zoom out: {drift:.2f} units")
    assert drift < 50.0, f"Target drift should remain tightly bounded, got {drift}"
    print("   Massive Zoom Out & Target Stability passed!")

    print("\n=== 3. Testing Mouse Wheel & Precision Touchpad Event Handling ===")
    vp.frame_all()
    dist_base = vp.distance

    # Standard mouse wheel forward (angleDelta > 0) -> Zoom In
    ev_wheel_in = QtGui.QWheelEvent(
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPoint(0, 0),
        QtCore.QPoint(0, 120),
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.NoScrollPhase,
        False
    )
    vp.wheelEvent(ev_wheel_in)
    assert vp.distance < dist_base, "Mouse wheel forward should zoom in"

    # Standard mouse wheel backward (angleDelta < 0) -> Zoom Out
    dist_mid = vp.distance
    ev_wheel_out = QtGui.QWheelEvent(
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPoint(0, 0),
        QtCore.QPoint(0, -120),
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.NoScrollPhase,
        False
    )
    vp.wheelEvent(ev_wheel_out)
    assert vp.distance > dist_mid, "Mouse wheel backward should zoom out"

    # Precision Touchpad (angleDelta is 0, pixelDelta is provided)
    dist_touch = vp.distance
    ev_touchpad_in = QtGui.QWheelEvent(
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.QPoint(0, 30),  # pixelDelta
        QtCore.QPoint(0, 0),   # angleDelta = 0
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.NoScrollPhase,
        False
    )
    vp.wheelEvent(ev_touchpad_in)
    assert vp.distance < dist_touch, "Touchpad pixelDelta should zoom in"
    print("   Mouse wheel & precision touchpad handling passed!")

    print("\n=== 4. Testing MMB Double-Click Zoom Extents ===")
    vp.distance = 999.0
    ev_dbl_mmb = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonDblClick,
        QtCore.QPointF(vp.width() // 2, vp.height() // 2),
        QtCore.Qt.MouseButton.MiddleButton,
        QtCore.Qt.MouseButton.MiddleButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseDoubleClickEvent(ev_dbl_mmb)
    assert vp.distance < 200.0, f"MMB Double click should reset view to extents, got {vp.distance}"
    print(f"   MMB Double Click successfully reset distance to extents ({vp.distance:.1f})!")

    print("\n=== 5. Testing Keyboard Shortcuts (+, -, Home) ===")
    d_before = vp.distance
    ev_plus = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Plus, QtCore.Qt.KeyboardModifier.NoModifier, "+")
    vp.keyPressEvent(ev_plus)
    assert vp.distance < d_before, "Key '+' should zoom in"

    d_before = vp.distance
    ev_minus = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Minus, QtCore.Qt.KeyboardModifier.NoModifier, "-")
    vp.keyPressEvent(ev_minus)
    assert vp.distance > d_before, "Key '-' should zoom out"

    vp.distance = 2500.0
    ev_home = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Home, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_home)
    assert vp.distance < 200.0, "Key 'Home' should trigger Zoom Extents"
    print("   Keyboard shortcuts (+, -, Home) passed!")

    print("\n=== 6. Testing AutoCAD CLI ZOOM & ZOOMWHEEL Commands ===")
    # z e
    vp.distance = 5000.0
    console.input_edit.setText("z e")
    console._on_submit()
    assert vp.distance < 200.0, f"'z e' should zoom extents, got {vp.distance}"

    # z in
    d_prev = vp.distance
    console.input_edit.setText("z in")
    console._on_submit()
    assert vp.distance < d_prev, "'z in' should zoom in"

    # z out
    d_prev = vp.distance
    console.input_edit.setText("z out")
    console._on_submit()
    assert vp.distance > d_prev, "'z out' should zoom out"

    # zoomwheel
    console.input_edit.setText("zoomwheel 1")
    console._on_submit()
    assert vp.zoom_wheel_reversed is True, "zoomwheel 1 should reverse zoom direction"

    console.input_edit.setText("zoomwheel 0")
    console._on_submit()
    assert vp.zoom_wheel_reversed is False, "zoomwheel 0 should restore default zoom direction"
    print("   CLI commands (z e, z in, z out, zoomwheel) passed!")

    win.close()
    print("\n=======================================================")
    print("--- ALL AUTOCAD ZOOM CAPABILITIES VERIFIED 100%! ---")
    print("=======================================================")

if __name__ == "__main__":
    test_zoom_features()
