import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Captures high-resolution visual screenshots of AutoCAD-grade Selection features:
1. AutoCAD Selection with 3D Grips & Hover Preview Glowing Cyan Wireframe
2. AutoCAD Window Selection Box (Blue) & Crossing Selection Box (Green)
"""

import sys
from PySide6 import QtCore, QtGui, QtWidgets
from ui.main_window import MainWindow

def capture_ui():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.resize(1340, 880)
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc

    # Select Base_Box (obj 1) -> shows AutoCAD 3D Grips & Gizmo
    obj1 = doc.get_all_objects()[0]
    doc.select_object(obj1.obj_id)

    # Hover over Top_Cylinder (obj 2) -> shows Glowing Cyan Selection Preview Highlight
    obj2 = doc.get_all_objects()[1]
    vp.hovered_obj_id = obj2.obj_id

    win.status_bar.showMessage(
        f"[Drawing1.dwg] [MODEL] [VPORTS: SINGLE] | Selected: 1 (AutoCAD 3D Grips) | Hover Preview: Top_Cylinder (Cyan Glow) | PICKADD: 2"
    )
    win.console.log("SELECT: Clicked Base_Box (15 AutoCAD Grips rendered). Hovering Top_Cylinder...")
    win.console.log("PICKADD = 2 (Cumulative selection enabled. Hold Shift to deselect).")

    vp.update()
    app.processEvents()

    # Capture 1: Selection with 3D Grips & Hover Preview
    pix1 = win.grab()
    path1 = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_ui_autocad_selection.png"
    pix1.save(path1)
    print(f"Saved: {path1}")

    # Capture 2: Window Selection Box (Blue, Left to Right)
    vp.hovered_obj_id = None
    vp.selection_box.start_selection(QtCore.QPoint(150, 150))
    vp.selection_box.update_selection(QtCore.QPoint(550, 480))
    app.processEvents()
    pix2 = win.grab()
    path2 = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_ui_window_selection_blue.png"
    pix2.save(path2)
    print(f"Saved: {path2}")

    # Capture 3: Crossing Selection Box (Green, Right to Left)
    vp.selection_box.start_selection(QtCore.QPoint(650, 480))
    vp.selection_box.update_selection(QtCore.QPoint(250, 150))
    app.processEvents()
    pix3 = win.grab()
    path3 = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_ui_crossing_selection_green.png"
    pix3.save(path3)
    print(f"Saved: {path3}")

    win.close()
    print("Captures completed successfully!")

if __name__ == "__main__":
    capture_ui()
