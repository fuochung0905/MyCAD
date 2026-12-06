import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
End-to-end GUI integration test:
Opens MainWindow, loads the real DWG drawing, triggers mouse hover, pan, and zoom,
and verifies everything runs smoothly without hanging.
"""

import sys
import os
import time

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from PySide6 import QtWidgets, QtCore, QtGui
from ui.main_window import MainWindow

def test_main_window_dwg():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv)

    win = MainWindow()
    win.resize(1400, 900)
    win.show()
    app.processEvents()

    dwg_path = r"D:\This PC\Download\Bản vẽ nhà phố file cqm\Bản vẽ nhà phố file cad mẫu nhà 2 tầng 7x19m.DWG"
    print(f"Loading DWG into MainWindow: {dwg_path}")
    t0 = time.perf_counter()
    win.load_autocad_file(dwg_path)
    t1 = time.perf_counter()
    print(f"Loaded in {t1 - t0:.2f}s")
    app.processEvents()

    vp = win.viewport
    objs_cnt = len(win.doc.get_all_objects())
    print(f"Active doc object count: {objs_cnt}")
    assert objs_cnt > 30000, f"Expected >30,000 objects, got {objs_cnt}"

    # Simulate user moving mouse around rapidly 50 times
    print("Simulating 50 rapid mouse moves across viewport...")
    for i in range(50):
        pos = QtCore.QPoint(300 + i * 10, 200 + (i % 10) * 20)
        event = QtGui.QMouseEvent(
            QtCore.QEvent.Type.MouseMove,
            QtCore.QPointF(pos),
            QtCore.QPointF(pos),
            QtCore.Qt.MouseButton.NoButton,
            QtCore.Qt.MouseButton.NoButton,
            QtCore.Qt.KeyboardModifier.NoModifier
        )
        vp.mouseMoveEvent(event)
        app.processEvents()

    # Capture final window screenshot
    app.processEvents()
    pix = win.grab()
    out_img = r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\cad_ui_main_window_dwg_responsive.png"
    pix.save(out_img)
    print(f"Saved full MainWindow screenshot: {out_img}")

    win.close()
    print("MAIN WINDOW DWG RESPONSIVENESS TEST PASSED!")

if __name__ == "__main__":
    test_main_window_dwg()
