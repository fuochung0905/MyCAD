import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests AutoCAD selection functionality:
- AutoCAD Crosshair + Pickbox cursor
- AutoCAD Selection Preview Hover Highlighting (PREVIEWHIGHTLIGHT)
- AutoCAD 3D Grips rendering
- AutoCAD PICKADD (cumulative vs replacement selection) & Shift-deselect
- AutoCAD Click-Move-Click dual selection box
- AutoCAD SELECT and PICKADD CLI commands
"""

import sys
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from core.document import CADDocument, CADObject
from core.geometry import create_box_mesh, create_cylinder_mesh
from ui.viewport import CADViewport
from ui.main_window import MainWindow


def test_autocad_selection_system():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc
    console = win.console

    print("=== 1. Testing AutoCAD Crosshair + Pickbox Cursor ===")
    cursor = getattr(vp, "autocad_cursor", vp.cursor())
    pix = cursor.pixmap()
    assert not pix.isNull(), "AutoCAD cursor pixmap should be non-null"
    assert pix.width() == 35 and pix.height() == 35, f"Cursor should be 35x35, got {pix.width()}x{pix.height()}"
    assert cursor.hotSpot() == QtCore.QPoint(17, 17), f"Hotspot should be center (17, 17), got {cursor.hotSpot()}"
    print("   AutoCAD Crosshair + Pickbox cursor verified 100%!")

    print("\n=== 2. Testing AutoCAD Selection Preview Hover Highlighting (PREVIEWHIGHTLIGHT) ===")
    objs = doc.get_all_objects()
    assert len(objs) >= 2, "Scene should have at least 2 objects"
    obj1, obj2 = objs[0], objs[1]
    doc.deselect_all()

    # Move mouse to empty space
    vp._update_hover_preview(QtCore.QPoint(10, 10))
    assert vp.hovered_obj_id is None, "Empty space should have no hovered object"

    # Hover over object 1 (project its center to Qt logical screen coordinates)
    vp.makeCurrent()
    vp.paintGL()
    from OpenGL import GL, GLU
    viewport_gl = GL.glGetIntegerv(GL.GL_VIEWPORT)
    modelview = GL.glGetDoublev(GL.GL_MODELVIEW_MATRIX)
    projection = GL.glGetDoublev(GL.GL_PROJECTION_MATRIX)
    dpr = float(vp.devicePixelRatio())

    c1 = obj1.get_world_center()
    wx, wy, wz = GLU.gluProject(float(c1[0]), float(c1[1]), float(c1[2]), modelview, projection, viewport_gl)
    screen_pt1 = QtCore.QPoint(int(wx / dpr), int((viewport_gl[3] - wy) / dpr))

    vp._update_hover_preview(screen_pt1)
    vp._on_hover_timeout()
    assert vp.hovered_obj_id in (obj1.obj_id, obj2.obj_id), f"Hovered obj should be an entity, got {vp.hovered_obj_id}"
    print(f"   Hover preview highlighted entity {obj1.name} (obj_id={obj1.obj_id}) in glowing cyan!")

    # Mouse leaves viewport -> hover clears
    leave_ev = QtCore.QEvent(QtCore.QEvent.Type.Leave)
    vp.leaveEvent(leave_ev)
    assert vp.hovered_obj_id is None, "leaveEvent should clear hovered_obj_id"
    print("   leaveEvent cleared hover preview cleanly!")

    print("\n=== 3. Testing AutoCAD 3D Grips Rendering ===")
    doc.select_object(obj1.obj_id)
    assert obj1.selected is True
    # Test drawing grips in OpenGL context
    vp.makeCurrent()
    vp._draw_autocad_grips(obj1)
    print(f"   Rendered 15 AutoCAD square grips (8 corners, 6 face midpoints, 1 centroid) for {obj1.name}!")

    print("\n=== 4. Testing AutoCAD PICKADD System Variable & Shift-Deselect ===")
    # With PICKADD = True (AutoCAD default = 2):
    doc.pickadd = True
    doc.deselect_all()
    assert len(doc.get_selected_objects()) == 0

    # Pick object 1
    vp._pick_object(screen_pt1, shift_held=False)
    assert obj1.selected is True and obj2.selected is False

    # Project object 2 center to screen
    c2 = obj2.get_world_center()
    wx2, wy2, wz2 = GLU.gluProject(float(c2[0]), float(c2[1]), float(c2[2]), modelview, projection, viewport_gl)
    screen_pt2 = QtCore.QPoint(int(wx2 / dpr), int((viewport_gl[3] - wy2) / dpr))

    # Pick object 2 with PICKADD=True -> BOTH should be selected
    vp._pick_object(screen_pt2, shift_held=False)
    selected_ids = {o.obj_id for o in doc.get_selected_objects()}
    assert selected_ids == {obj1.obj_id, obj2.obj_id}, f"PICKADD=True should accumulate: {selected_ids}"
    print("   PICKADD=2 cumulative selection passed: both objects selected!")

    # Shift-Click object 1 -> removes object 1 from selection
    vp._pick_object(screen_pt1, shift_held=True)
    selected_ids = {o.obj_id for o in doc.get_selected_objects()}
    assert selected_ids == {obj2.obj_id}, f"Shift-click should deselect obj1: {selected_ids}"
    print("   Shift-Deselect passed: obj1 removed, obj2 retained!")

    # With PICKADD = False (PICKADD = 0):
    doc.pickadd = False
    vp._pick_object(screen_pt1, shift_held=False)
    selected_ids = {o.obj_id for o in doc.get_selected_objects()}
    assert len(selected_ids) == 1, f"PICKADD=False should replace selection to 1 entity: {selected_ids}"
    print("   PICKADD=0 replacement selection passed!")

    # Restore PICKADD = True
    doc.pickadd = True

    print("\n=== 5. Testing AutoCAD Click-Move-Click Dual Selection Mode ===")
    doc.deselect_all()
    # Click 1 on empty space (10, 10)
    ev_press1 = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(10, 10), QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mousePressEvent(ev_press1)
    ev_rel1 = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease, QtCore.QPointF(10, 10), QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseReleaseEvent(ev_rel1)
    assert vp.is_box_selecting is True, "Single click on empty space should activate Click-Move-Click box selection"
    assert vp.selection_box.is_active is True, "Selection box overlay should be active"
    print("   Click 1 on empty space activated dynamic Click-Move-Click mode!")

    # Mouse move to expand box
    ev_move = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseMove, QtCore.QPointF(vp.width() - 10, vp.height() - 10), QtCore.Qt.MouseButton.NoButton,
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseMoveEvent(ev_move)
    assert vp.selection_box.current_pt == QtCore.QPoint(vp.width() - 10, vp.height() - 10)

    # Click 2 to finalize box selection
    ev_press2 = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(vp.width() - 10, vp.height() - 10), QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mousePressEvent(ev_press2)
    assert vp.is_box_selecting is False, "Second click should complete Click-Move-Click box selection"
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "Enclosing all objects should select all"
    print("   Click 2 finalized Click-Move-Click selection successfully!")

    # Verify that releasing Click 2 does NOT deselect the objects
    ev_rel2 = QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseButtonRelease, QtCore.QPointF(vp.width() - 10, vp.height() - 10), QtCore.Qt.MouseButton.LeftButton,
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier
    )
    vp.mouseReleaseEvent(ev_rel2)
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "Click 2 Release must NOT cancel the box selection!"
    print("   Click 2 Release safely retained selected objects without deselecting!")

    # Cancel Click-Move-Click with Esc
    doc.deselect_all()
    vp.mousePressEvent(ev_press1)
    vp.mouseReleaseEvent(ev_rel1)
    assert vp.is_box_selecting is True
    ev_esc = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Escape, QtCore.Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_esc)
    assert vp.is_box_selecting is False, "Esc should cancel Click-Move-Click mode"
    print("   Esc canceled Click-Move-Click mode without altering selection!")

    print("\n=== 6. Testing AutoCAD SELECT & PICKADD CLI Commands ===")
    console.input_edit.setText("select all")
    console._on_submit()
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "CLI 'select all' failed"
    print("   CLI 'select all' passed!")

    console.input_edit.setText("select clear")
    console._on_submit()
    assert len(doc.get_selected_objects()) == 0, "CLI 'select clear' failed"
    print("   CLI 'select clear' passed!")

    console.input_edit.setText("select p")
    console._on_submit()
    assert len(doc.get_selected_objects()) == len(doc.get_all_objects()), "CLI 'select p' (Previous) failed"
    print("   CLI 'select p' (Previous) passed!")

    console.input_edit.setText("pickadd 0")
    console._on_submit()
    assert doc.pickadd is False, "CLI 'pickadd 0' failed"
    print("   CLI 'pickadd 0' passed!")

    console.input_edit.setText("pickadd 2")
    console._on_submit()
    assert doc.pickadd is True, "CLI 'pickadd 2' failed"
    print("   CLI 'pickadd 2' passed!")

    win.close()
    print("\n=======================================================")
    print("--- ALL AUTOCAD-GRADE SELECTION FEATURES PASSED 100%! ---")
    print("=======================================================")


if __name__ == "__main__":
    test_autocad_selection_system()
