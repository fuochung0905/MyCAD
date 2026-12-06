import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests all new AutoCAD-grade UI Viewport features:
1. Chia Viewport (AutoCAD VPORTS: 2V, 2H, 4 Equal, Single)
2. AutoCAD Properties PaletteSet (Ctrl+1, Collapsible rollout sections, live sync)
3. Multi-Document Drawing Tabs ([Drawing1.dwg] [Drawing2.dwg] [+])
4. Model and Paper Space Layout Tabs ([Model] [Layout1] [Layout2] [+])
"""

import sys
from PySide6 import QtCore, QtGui, QtWidgets
from ui.main_window import MainWindow

def test_all_features():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    print("=== 1. Testing AutoCAD VPORTS (Chia Viewport) ===")
    container = win.viewport_container
    assert container.current_layout == "single"
    assert len(container.viewports) == 4

    # Two: Vertical
    container.set_layout("two_vertical")
    app.processEvents()
    assert container.current_layout == "two_vertical"
    print("   VPORTS Two: Vertical passed!")

    # Two: Horizontal
    container.set_layout("two_horizontal")
    app.processEvents()
    assert container.current_layout == "two_horizontal"
    print("   VPORTS Two: Horizontal passed!")

    # Four: Equal (2x2 grid)
    container.set_layout("four_equal")
    app.processEvents()
    assert container.current_layout == "four_equal"
    assert container.frames[0].isVisible()
    assert container.frames[1].isVisible()
    assert container.frames[2].isVisible()
    assert container.frames[3].isVisible()
    print("   VPORTS Four: Equal passed!")

    # Reset to Single Viewport
    container.set_layout("single")
    app.processEvents()
    assert container.current_layout == "single"
    print("   VPORTS Single passed!")

    print("\n=== 2. Testing AutoCAD Properties PaletteSet ===")
    palette = win.prop_panel
    # Test Auto-Hide Pin toggle
    palette._toggle_auto_hide()
    assert palette.auto_hide is True
    palette._toggle_auto_hide()
    assert palette.auto_hide is False
    print("   Auto-Hide Pin toggle passed!")

    # Test Collapsible Sections
    assert palette.sec_general.is_expanded is True
    palette.sec_general.toggle()
    assert palette.sec_general.is_expanded is False
    palette.sec_general.toggle()
    assert palette.sec_general.is_expanded is True
    print("   Collapsible sections passed!")

    # Test Selection Sync
    obj1 = win.doc.get_all_objects()[0]
    win.doc.select_object(obj1.obj_id)
    app.processEvents()
    assert palette.lbl_name.text() == obj1.name
    print(f"   Selection synchronized to palette: {obj1.name}")

    # Test mutating position from palette
    palette.spin_x.setValue(12.5)
    app.processEvents()
    assert abs(obj1.position[0] - 12.5) < 1e-3
    print("   Live 3D geometry modification from Properties Palette passed!")

    print("\n=== 3. Testing Multi-Document Drawing Tabs ===")
    assert len(win.drawing_sessions) == 1
    assert win.drawing_tabs.count() == 1

    # Create new drawing (AutoCAD QNEW / Ctrl+N)
    win._cmd_new_drawing()
    app.processEvents()
    assert len(win.drawing_sessions) == 2
    assert win.drawing_tabs.count() == 2
    assert win.current_session.name == "Drawing2.dwg"
    print("   New drawing 'Drawing2.dwg' created successfully!")

    # Verify Drawing2 has an empty isolated document
    assert len(win.doc.get_all_objects()) == 0
    print("   Drawing2 document isolation verified (0 objects)!")

    # Switch back to Drawing1
    win._switch_drawing(0)
    win.drawing_tabs.set_current_index(0)
    app.processEvents()
    assert win.current_session.name == "Drawing1.dwg"
    assert len(win.doc.get_all_objects()) == 2
    print("   Switched back to Drawing1 (2 objects restored)!")

    # Close Drawing2
    win._on_close_drawing(1)
    app.processEvents()
    assert len(win.drawing_sessions) == 1
    assert win.drawing_tabs.count() == 1
    print("   Drawing2 closed cleanly!")

    print("\n=== 4. Testing Model and Layout (Paper Space) Tabs ===")
    session = win.current_session
    space_tabs = session.space_tabs

    # Initial space is Model
    assert space_tabs.current_space == "Model"
    assert session.space_stack.currentIndex() == 0

    # Switch to Layout1 (Paper Space)
    space_tabs._select_space("Layout1", True)
    app.processEvents()
    assert session.space_stack.currentIndex() == 1
    assert session.paper_space.layout_name == "Layout1"
    print("   Switched to Paper Space (Layout1) passed!")

    # Switch to Layout2
    space_tabs._select_space("Layout2", True)
    app.processEvents()
    assert session.space_stack.currentIndex() == 1
    assert session.paper_space.layout_name == "Layout2"
    print("   Switched to Paper Space (Layout2) passed!")

    # Add new layout tab (Layout3)
    space_tabs._on_add_layout()
    app.processEvents()
    assert len(space_tabs.layout_buttons) == 3
    assert space_tabs.current_space == "Layout3"
    print("   Created new Layout3 tab successfully!")

    # Switch back to 3D Model Space
    space_tabs._select_space("Model", False)
    app.processEvents()
    assert session.space_stack.currentIndex() == 0
    print("   Switched back to 3D Model Space passed!")

    win.close()
    print("\n========================================================")
    print("--- ALL REQUESTED AUTOCAD ADVANCED FEATURES PASSED! ---")
    print("========================================================")

if __name__ == "__main__":
    test_all_features()
