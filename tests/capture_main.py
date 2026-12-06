import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
import sys
import os
from PySide6 import QtWidgets, QtCore, QtGui

# Set current dir
sys.path.insert(0, os.path.dirname(__file__))

from ui.main_window import MainWindow

app = QtWidgets.QApplication.instance()
if not app:
    app = QtWidgets.QApplication(sys.argv)

win = MainWindow()
win.resize(1280, 800)
win.show()
app.processEvents()

# Render frames to let OpenGL initialize
for _ in range(5):
    app.processEvents()
    QtCore.QThread.msleep(50)

pix = win.grab()
save_path = r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\main_window_capture.png"
pix.save(save_path)
print("Saved to", save_path)
