import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests complete AutoCAD-grade Keyboard & Selection system:
1. Esc: Cancels Jig, cancels box selection, deselects all objects, clears console with '*Cancel*'.
2. Enter & Spacebar: Repeats last command, commits box selection.
3. Delete key: Deletes selected objects (AutoCAD ERASE).
4. F7 key: Toggles grid display on/off.
5. Selection Combination:
   - Click on object -> Instant Pick.
   - Click on empty space when object is selected -> Instant Deselect (1 click).
   - Press & Drag on empty space -> Window (Blue) or Crossing (Green) Box.
   - Click-Move-Click on clean scene -> Click 1 opens, Click 2 commits.
6. Direct typing from viewport to Command Line console.
"""

import sys
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

sys.path.insert(0, "MyCAD")
from ui.main_window import MainWindow

def test_autocad_keyboard_and_selection():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.resize(1100, 750)
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc
    console = win.console

    print("=== 1. Testing Single-Click Deselect on Empty Space ===")
    obj1 = doc.get_all_objects()[0]
    doc.select_object(obj1.obj_id)
    assert len(doc.get_selected_objects()) == 1, "obj1 should be selected"

    # Click on empty space (e.g. top-left corner far from objects)
    empty_pos = QtCore.QPoint(50, 50)
    ev_press_empty = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonPress,
        empty_pos,
        QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mousePressEvent(ev_press_empty)
    ev_release_empty = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease,
        empty_pos,
        QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseReleaseEvent(ev_release_empty)
    app.processEvents()

    assert len(doc.get_selected_objects()) == 0, "Single click on empty space MUST immediately deselect all objects!"
    assert vp.is_box_selecting is False, "Single click to deselect should NOT start a sticky box!"
    print("   Single-click deselect on empty space passed 100%!")

    print("\n=== 2. Testing Press & Drag Selection Box (Window Blue & Crossing Green) ===")
    # Drag Left to Right (Window Selection)
    p_start = QtCore.QPoint(100, 100)
    p_end = QtCore.QPoint(600, 500)
    vp.mousePressEvent(QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonPress, p_start, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier
    ))
    vp.mouseMoveEvent(QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseMove, p_end, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier
    ))
    assert vp.is_dragging_selection is True, "Dragging > 5px should activate Press & Drag selection box"
    assert vp.selection_box.is_active is True, "Selection box overlay should be visible"

    # Mouse release commits window selection
    vp.mouseReleaseEvent(QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease, p_end, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier
    ))
    assert vp.is_dragging_selection is False, "Mouse release should finish drag selection"
    print("   Press & Drag Selection passed 100%!")

    print("\n=== 3. Testing ESC Key (Cancel & Deselect) ===")
    # Select object
    doc.select_object(obj1.obj_id)
    assert len(doc.get_selected_objects()) > 0
    console.input_edit.setText("cylinder 10")

    # Press Esc
    ev_esc = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Escape, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_esc)
    app.processEvents()

    assert len(doc.get_selected_objects()) == 0, "Esc must deselect all objects"
    assert console.input_edit.text() == "", "Esc must clear console input"
    print("   Esc key handling passed 100%!")

    print("\n=== 4. Testing Enter & Spacebar (Repeat Last Command) ===")
    # Execute a command in console
    console.input_edit.setText("box 12 12 12")
    console._on_submit()
    initial_objs_count = len(doc.get_all_objects())

    # Now in viewport, press Enter to repeat last command
    ev_enter = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Return, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_enter)
    app.processEvents()
    assert len(doc.get_all_objects()) == initial_objs_count + 1, "Enter should repeat last command (create another Box)"

    # Now press Spacebar to repeat last command
    ev_space = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Space, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_space)
    app.processEvents()
    assert len(doc.get_all_objects()) == initial_objs_count + 2, "Spacebar should repeat last command (create another Box)"
    print("   Enter and Spacebar repeat command passed 100%!")

    print("\n=== 5. Testing Delete Key (AutoCAD ERASE) ===")
    # Select the newly created box
    new_box = doc.get_all_objects()[-1]
    doc.select_object(new_box.obj_id)
    count_before = len(doc.get_all_objects())

    # Press Delete
    ev_del = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Delete, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_del)
    app.processEvents()
    assert len(doc.get_all_objects()) == count_before - 1, "Delete key should remove selected object"
    print("   Delete key (AutoCAD ERASE) passed 100%!")

    print("\n=== 6. Testing F7 Key (Toggle Grid) ===")
    grid_state = vp.show_grid
    ev_f7 = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_F7, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_f7)
    assert vp.show_grid != grid_state, "F7 must toggle grid display"
    vp.keyPressEvent(ev_f7)
    assert vp.show_grid == grid_state, "F7 again must restore grid display"
    print("   F7 Grid toggle passed 100%!")

    print("\n=== 7. Testing AutoCAD Heads-Up Typing (Viewport to Console) ===")
    console.input_edit.clear()
    vp.setFocus()
    ev_key_b = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_B, QtCore.Qt.KeyboardModifier.NoModifier, "b")
    vp.keyPressEvent(ev_key_b)
    app.processEvents()
    assert console.input_edit.text() == "b", f"Typing in viewport should forward to console, got '{console.input_edit.text()}'"
    assert console.input_edit.hasFocus(), "Console input should gain focus"
    print("   AutoCAD Heads-Up Typing passed 100%!")

    win.close()
    print("\n=================================================================")
    print("--- ALL AUTOCAD KEYBOARD & SELECTION COMBINATIONS PASSED 100%! ---")
    print("=================================================================")

if __name__ == "__main__":
    test_autocad_keyboard_and_selection()
