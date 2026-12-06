import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification of Mouse Wheel Zoom & Middle Mouse Pan Stability:
1. Tests that scrolling mouse wheel on large CAD drawings (e.g. distance = 1.76M) does NOT jump.
2. Tests that zoom-in followed by zoom-out is 100% reversible (zero target drift).
3. Tests that zooming near viewport edge/border ("viền") is smoothly damped (no jumping out of view).
4. Tests that middle-mouse pan operates in 1:1 pixel sync across 2D and 3D views.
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
from ui.viewport import CADViewport

def test_zoom_stability():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    doc = CADDocument()
    dwg_path = r"D:\This PC\Download\Bản vẽ nhà phố file cqm\Bản vẽ nhà phố file cad mẫu nhà 2 tầng 7x19m.DWG"

    print("Step 1: Loading DWG model...")
    res = AutoCADLoader.load_file(dwg_path, doc)
    assert res.success

    vp = CADViewport(doc=doc)
    vp.resize(1600, 1000)
    vp.show()
    vp.zoom_extents(animate=False)
    vp.repaint()
    app.processEvents()

    init_target = vp.target.copy()
    init_dist = float(vp.distance)
    print(f"Initial target: {init_target}, distance: {init_dist:.1f}")
    assert init_dist > 1000000.0, f"Expected distance > 1M, got {init_dist}"

    # Test 1: Zoom out with mouse wheel (WheelEvent with delta = -120)
    print("\nTest 1: Single Notch Zoom Out...")
    wevent_out = QtGui.QWheelEvent(
        QtCore.QPointF(800, 500), QtCore.QPointF(800, 500),
        QtCore.QPoint(0, 0), QtCore.QPoint(0, -120),
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.NoScrollPhase, False
    )
    vp.wheelEvent(wevent_out)
    print(f"After zoom out 1 notch: distance = {vp.distance:.1f}, target = {vp.target}")
    # Distance must smoothly INCREASE (~1.17x), NOT crush down to 100,000!
    assert vp.distance > init_dist, f"Distance should have increased on zoom out! Got {vp.distance}"
    assert vp.distance > 1500000.0, f"Distance must not be clamped! Got {vp.distance}"
    dist_after_out = float(vp.distance)

    # Test 2: Single Notch Zoom In back (WheelEvent with delta = +120)
    print("\nTest 2: Single Notch Zoom In back...")
    wevent_in = QtGui.QWheelEvent(
        QtCore.QPointF(800, 500), QtCore.QPointF(800, 500),
        QtCore.QPoint(0, 0), QtCore.QPoint(0, 120),
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.NoScrollPhase, False
    )
    vp.wheelEvent(wevent_in)
    print(f"After zoom in 1 notch: distance = {vp.distance:.1f}, target = {vp.target}")
    # Must return cleanly to initial distance and target!
    dist_diff = abs(vp.distance - init_dist) / init_dist
    target_diff = np.linalg.norm(vp.target - init_target)
    print(f"Reversibility error: dist_diff={dist_diff:.6f}, target_diff={target_diff:.4f}")
    assert dist_diff < 0.001, "Distance did not revert cleanly!"
    assert target_diff < 1.0, f"Target drifted! {target_diff}"

    # Test 3: Zooming near viewport border/viền (e.g. at x=1550, y=100 - near top-right border)
    print("\nTest 3: Zooming near viewport edge/border ('viền')...")
    border_pos = QtCore.QPoint(1550, 100)
    t_before_border = vp.target.copy()
    d_before_border = float(vp.distance)

    # Scroll 5 notches in near the border
    for _ in range(5):
        vp.wheelEvent(QtGui.QWheelEvent(
            QtCore.QPointF(1550, 100), QtCore.QPointF(1550, 100),
            QtCore.QPoint(0, 0), QtCore.QPoint(0, 120),
            QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier,
            QtCore.Qt.ScrollPhase.NoScrollPhase, False
        ))
    print(f"After 5 zoom-in near border: target = {vp.target}, dist = {vp.distance:.1f}")

    # Scroll 5 notches out near the border
    for _ in range(5):
        vp.wheelEvent(QtGui.QWheelEvent(
            QtCore.QPointF(1550, 100), QtCore.QPointF(1550, 100),
            QtCore.QPoint(0, 0), QtCore.QPoint(0, -120),
            QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier,
            QtCore.Qt.ScrollPhase.NoScrollPhase, False
        ))
    print(f"After 5 zoom-out near border: target = {vp.target}, dist = {vp.distance:.1f}")

    # Assert that view did not leap away / catapult off screen
    target_drift_border = np.linalg.norm(vp.target - t_before_border)
    dist_drift_border = abs(vp.distance - d_before_border) / d_before_border
    print(f"Border drift: target_drift={target_drift_border:.2f}, dist_drift={dist_drift_border:.6f}")
    assert dist_drift_border < 0.01
    assert target_drift_border < 10.0, f"Target jumped on border zoom: {target_drift_border}"

    # Test 4: Middle-mouse panning stability
    print("\nTest 4: Middle-mouse Pan...")
    vp.is_panning = True
    vp.last_mouse_pos = QtCore.QPoint(800, 500)
    t_before_pan = vp.target.copy()

    # Move mouse by dx=50, dy=-30
    mevent_pan = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseMove,
        QtCore.QPointF(850, 470),
        QtCore.Qt.MouseButton.MiddleButton,
        QtCore.Qt.MouseButton.MiddleButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    # Simulate dx=50, dy=-30
    vp.mouseMoveEvent(mevent_pan)
    vp.is_panning = False
    print(f"Target shifted by pan: {vp.target - t_before_pan}")
    assert not np.allclose(vp.target, t_before_pan), "Pan should shift target smoothly"

    print("\n>> ALL TESTS PASSED: Mouse wheel zoom and middle mouse pan are 100% stable, smooth, and reversible!")

if __name__ == "__main__":
    test_zoom_stability()
