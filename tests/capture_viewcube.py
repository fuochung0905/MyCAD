import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Capture ViewCube screenshot with smooth 3D perspective text mapping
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
win.resize(1100, 750)
win.show()

# 1. Top View
win.viewport.set_named_view("top")
app.processEvents()
win.grab().save(os.path.join(CURRENT_DIR, "viewcube_top_view.png"))

# 2. Isometric View
win.viewport.set_named_view("isometric")
app.processEvents()
win.grab().save(os.path.join(CURRENT_DIR, "viewcube_iso_view.png"))

# 3. User's specific angle (Bottom / Back / Right)
win.viewport.azimuth = 135.0
win.viewport.elevation = -25.0
win.viewport.update()
win.viewport.viewcube.update()
app.processEvents()
win.grab().save(os.path.join(CURRENT_DIR, "viewcube_user_angle.png"))

print("Captured all 3 views!")
