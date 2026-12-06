import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
import sys
import os
from PySide6 import QtWidgets, QtCore

sys.path.insert(0, os.path.dirname(__file__))
from ui.main_window import MainWindow

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
win = MainWindow()
win.resize(1280, 800)
win.show()

# 1. Shaded with edges
for _ in range(3):
    app.processEvents()
    QtCore.QThread.msleep(30)
win.grab().save(r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\viewport_3d_shaded.png")

# 2. X-Ray
win.viewport.incanvas_menu._set_style("xray", "[ X-Ray ]")
for _ in range(3):
    app.processEvents()
    QtCore.QThread.msleep(30)
win.grab().save(r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\viewport_3d_xray.png")

# 3. Conceptual
win.viewport.incanvas_menu._set_style("conceptual", "[ Conceptual ]")
for _ in range(3):
    app.processEvents()
    QtCore.QThread.msleep(30)
win.grab().save(r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\viewport_3d_conceptual.png")

# 4. Wireframe
win.viewport.incanvas_menu._set_style("wireframe", "[ 3D Wireframe ]")
for _ in range(3):
    app.processEvents()
    QtCore.QThread.msleep(30)
win.grab().save(r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\viewport_3d_wireframe.png")

print("All styles captured successfully!")
