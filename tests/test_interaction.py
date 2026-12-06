import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
import sys
import os
from PySide6 import QtWidgets, QtCore, QtGui

sys.path.insert(0, os.path.dirname(__file__))
from ui.main_window import MainWindow

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
win = MainWindow()
win.resize(1280, 800)
win.show()
app.processEvents()

vc = win.viewport.viewcube
pos_in_vc = QtCore.QPoint(vc.width() // 2, vc.height() // 2)
global_pos = vc.mapToGlobal(pos_in_vc)
widget_at = QtWidgets.QApplication.widgetAt(global_pos)
print("Widget at ViewCube center:", type(widget_at).__name__)

# Also check center of viewport
vp = win.viewport
vp_center = QtCore.QPoint(vp.width() // 2, vp.height() // 2)
global_vp = vp.mapToGlobal(vp_center)
widget_at_vp = QtWidgets.QApplication.widgetAt(global_vp)
print("Widget at Viewport center:", type(widget_at_vp).__name__)
