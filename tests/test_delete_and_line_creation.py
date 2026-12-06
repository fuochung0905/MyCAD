# -*- coding: utf-8 -*-
"""
Test Suite: Object Deletion and Subsequent Line Creation & Jig Workflows
Tests deleting entities, selection integrity, spatial indexing, and LineJig operations.
"""

import sys
import os
import unittest
import numpy as np

# Ensure root dir is in sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from PySide6 import QtCore, QtGui, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

from ui.main_window import MainWindow
from commands.primitive_commands import DeleteObjectCommand, CreateLineCommand
from core.jig import LineJig


class TestDeleteAndLineCreation(unittest.TestCase):
    def setUp(self):
        self.win = MainWindow()
        self.win.show()
        app.processEvents()
        self.doc = self.win.doc
        self.cmd_mgr = self.win.cmd_mgr
        self.vp = self.win.viewport

    def tearDown(self):
        self.win.close()
        app.processEvents()

    def test_delete_box_and_draw_line(self):
        """Test deleting Base_Box then interactively drawing a Line via LineJig."""
        # 1. Initial state
        initial_names = [o.name for o in self.doc.get_all_objects()]
        self.assertIn("Base_Box", initial_names)
        self.assertIn("Top_Cylinder", initial_names)

        # 2. Select Base_Box (id 1)
        self.doc.select_object(1)
        self.assertIn(1, self.doc.get_selected_ids())

        # 3. Delete selected box via MainWindow command
        self.win._cmd_delete()
        app.processEvents()

        # Check document state after delete
        remaining_names = [o.name for o in self.doc.get_all_objects()]
        self.assertNotIn("Base_Box", remaining_names)
        self.assertIn("Top_Cylinder", remaining_names)

        # Selection MUST be empty (no dangling ID 1)
        self.assertEqual(len(self.doc.get_selected_ids()), 0)
        self.assertIsNone(self.doc.get_selection_extents())

        # 4. Trigger Line Jig
        self.win.act_new_line.trigger()
        app.processEvents()
        self.assertIsNotNone(self.vp.active_jig)
        self.assertIsInstance(self.vp.active_jig, LineJig)
        self.assertEqual(self.vp.active_jig.stage, 0)

        # 5. Click 1 at (200, 200)
        p1 = QtCore.QPoint(200, 200)
        ev1 = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(p1),
            QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mousePressEvent(ev1)
        self.assertEqual(self.vp.active_jig.stage, 1)

        # 6. Move mouse to (300, 300)
        p2 = QtCore.QPoint(300, 300)
        ev_move = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseMove, QtCore.QPointF(p2),
            QtCore.Qt.MouseButton.NoButton, QtCore.Qt.MouseButton.NoButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mouseMoveEvent(ev_move)
        self.assertIsNotNone(self.vp.active_jig.preview_mesh)

        # 7. Click 2 at (300, 300) to place line segment
        ev2 = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(p2),
            QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mousePressEvent(ev2)
        app.processEvents()

        # 8. Verify Line was added to document
        all_objs = self.doc.get_all_objects()
        line_objs = [o for o in all_objs if o.kind.lower() == "line"]
        self.assertEqual(len(line_objs), 1)
        line = line_objs[0]
        self.assertTrue(line.name.startswith("Line_"))
        self.assertGreater(line.parameters["length"], 0.0)

        # 9. Verify Double-click finishes the Line Jig
        ev_dbl = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseButtonDblClick, QtCore.QPointF(p2),
            QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mouseDoubleClickEvent(ev_dbl)
        self.assertIsNone(self.vp.active_jig)

    def test_erase_all_and_draw_line(self):
        """Test deleting all objects (empty scene) and drawing a line."""
        self.doc.select_all()
        self.win._cmd_delete()
        self.assertEqual(len(self.doc.get_all_objects()), 0)
        self.assertEqual(len(self.doc.get_selected_ids()), 0)

        # Start line jig in empty scene
        self.win._cmd_start_line_jig()
        self.assertIsNotNone(self.vp.active_jig)

        # First click
        ev1 = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(250, 250),
            QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mousePressEvent(ev1)
        self.assertEqual(self.vp.active_jig.stage, 1)

        # Second click
        ev2 = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseButtonPress, QtCore.QPointF(350, 350),
            QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.LeftButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        self.vp.mousePressEvent(ev2)

        # Line created in empty scene
        lines = [o for o in self.doc.get_all_objects() if o.kind.lower() == "line"]
        self.assertEqual(len(lines), 1)

    def test_console_erase_command(self):
        """Test typing ERASE and E in the console."""
        self.doc.select_object(1)
        self.win.console.execute_command("erase")
        app.processEvents()

        remaining_ids = [o.obj_id for o in self.doc.get_all_objects()]
        self.assertNotIn(1, remaining_ids)
        self.assertEqual(len(self.doc.get_selected_ids()), 0)


if __name__ == "__main__":
    unittest.main()
