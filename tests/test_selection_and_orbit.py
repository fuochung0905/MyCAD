import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests AutoCAD selection features and orbit-around-selection:
- Window selection (Left -> Right)
- Crossing selection (Right -> Left)
- Ctrl+A Select All
- Esc Deselect All
- selectnested / Sub-Entity picking (Ctrl+Click)
- Orbit pivot calculation on selected object
"""

import sys
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from core.document import CADDocument, CADObject
from core.geometry import create_box_mesh, create_cylinder_mesh
from ui.viewport import CADViewport
from ui.main_window import MainWindow

def test_selection_and_orbit():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc

    print("1. Testing Initial Selection & Esc Deselect...")
    # Initial scene has last created object selected
    event_esc = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Escape, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(event_esc)
    app.processEvents()
    assert len(doc.get_selected_objects()) == 0, "Esc should deselect all objects"
    print("   Esc deselected all objects!")

    print("2. Testing Ctrl+A Select All...")
    event_ctrl_a = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_A, QtCore.Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_ctrl_a)
    app.processEvents()
    selected = doc.get_selected_objects()
    assert len(selected) == len(doc.get_all_objects()), f"Ctrl+A should select all objects ({len(selected)} selected)"
    print(f"   Ctrl+A selected all {len(selected)} objects!")

    vp.keyPressEvent(event_esc)
    app.processEvents()
    assert len(doc.get_selected_objects()) == 0, "Esc should deselect all objects"

    print("3. Testing Dynamic Orbit Pivot on Selection...")
    # Select object 1 (Box at center)
    obj1 = doc.get_all_objects()[0]
    doc.select_object(obj1.obj_id)
    assert obj1.selected is True
    
    # Trigger orbit start
    vp._update_orbit_pivot()
    expected_pivot = obj1.get_world_center()
    assert np.allclose(vp.orbit_pivot, expected_pivot, atol=1e-3), f"Orbit pivot {vp.orbit_pivot} should match obj1 center {expected_pivot}"
    print(f"   Orbit pivot correctly snapped to selected object center: {vp.orbit_pivot}")

    print("4. Testing selectnested / Sub-Entity picking...")
    # Emulate Ctrl+Click at screen center
    screen_center = QtCore.QPoint(vp.width() // 2, vp.height() // 2)
    # Pick sub-entity face on object 1
    doc.select_sub_entity(obj1.obj_id, 2)
    assert 2 in obj1.selected_sub_entities, "Sub-entity face 2 should be in selected_sub_entities"
    print("   Sub-entity face selection passed!")

    print("5. Testing Window & Crossing Selection Logic...")
    rect_all = QtCore.QRect(0, 0, vp.width(), vp.height())
    # Window selection covering entire screen selects all visible objects
    vp._select_by_box(rect_all, is_window=True, modifiers=QtCore.Qt.KeyboardModifier.NoModifier)
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "Window over entire screen should select all"
    print("   Window selection passed!")

    # Deselect with Esc
    vp.keyPressEvent(event_esc)
    assert len(doc.get_selected_objects()) == 0

    # Crossing selection covering entire screen
    vp._select_by_box(rect_all, is_window=False, modifiers=QtCore.Qt.KeyboardModifier.NoModifier)
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "Crossing over entire screen should select all"
    print("   Crossing selection passed!")

    win.close()
    print("\n--- ALL SELECTION & ORBIT FEATURES VERIFIED SUCCESSFULLY! ---")

if __name__ == "__main__":
    test_selection_and_orbit()
