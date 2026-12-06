import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test ViewCube Dragging interactions
"""
import os
import sys
from PySide6 import QtCore, QtGui, QtWidgets

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
from ui.main_window import MainWindow

win = MainWindow()
win.resize(1000, 700)
win.show()

vc = win.viewport.viewcube
assert vc is not None

# Initial camera
init_az = win.viewport.azimuth
init_el = win.viewport.elevation

# 1. Simulate Mouse Press on Cube Center
press_evt = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseButtonPress,
    QtCore.QPointF(vc.width() / 2, vc.height() / 2),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.KeyboardModifier.NoModifier
)
vc.mousePressEvent(press_evt)

# 2. Simulate Dragging 30px right and 20px down
move_evt = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseMove,
    QtCore.QPointF(vc.width() / 2 + 30, vc.height() / 2 + 20),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.KeyboardModifier.NoModifier
)
vc.mouseMoveEvent(move_evt)

# Camera should have orbited!
new_az = win.viewport.azimuth
new_el = win.viewport.elevation
print(f"Initial: Az={init_az:.1f}, El={init_el:.1f}")
print(f"After Drag: Az={new_az:.1f}, El={new_el:.1f}")
assert new_az != init_az, "Azimuth did not update on ViewCube drag!"
assert new_el != init_el, "Elevation did not update on ViewCube drag!"
assert vc.is_dragging_orbit is True

# 3. Simulate Release
rel_evt = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseButtonRelease,
    QtCore.QPointF(vc.width() / 2 + 30, vc.height() / 2 + 20),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.NoButton,
    QtCore.Qt.KeyboardModifier.NoModifier
)
vc.mouseReleaseEvent(rel_evt)
assert vc.is_dragging_orbit is False
print("ViewCube 3D Orbit Drag Test passed 100%!")

# 4. Simulate Repositioning the ViewCube widget with Ctrl + Drag
init_pos = vc.pos()
ctrl_press = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseButtonPress,
    QtCore.QPointF(20, 20),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.KeyboardModifier.ControlModifier
)
vc.mousePressEvent(ctrl_press)
assert vc.is_dragging_widget is True

ctrl_move = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseMove,
    QtCore.QPointF(60, 40),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.KeyboardModifier.ControlModifier
)
vc.mouseMoveEvent(ctrl_move)
new_pos = vc.pos()
print(f"Initial Widget Pos: {init_pos}, New Widget Pos: {new_pos}")
assert new_pos != init_pos, "Widget did not move on Ctrl+Drag!"

ctrl_rel = QtGui.QMouseEvent(
    QtCore.QEvent.Type.MouseButtonRelease,
    QtCore.QPointF(60, 40),
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.NoButton,
    QtCore.Qt.KeyboardModifier.NoModifier
)
vc.mouseReleaseEvent(ctrl_rel)
assert vc.is_dragging_widget is False
print("ViewCube Repositioning Drag Test passed 100%!")
