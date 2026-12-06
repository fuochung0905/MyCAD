import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
MyCAD Smoke Test Script
Validates ViewCube, Interactive Jigs (BoxJig, CylinderJig, MoveJig), and APPLOAD Plugin loading.
"""

import os
import sys
import numpy as np

CURRENT_DIR = _root
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from PySide6 import QtCore, QtWidgets
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

from core.document import CADDocument
from commands.command_manager import CommandManager
from commands.primitive_commands import CreateBoxCommand
from core.jig import BoxJig, CylinderJig, MoveJig
from core.plugin_manager import PluginManager
from ui.main_window import MainWindow
from ui.viewcube import ViewCube


def test_viewcube():
    print("1. Testing ViewCube...")
    vc = ViewCube(size=120, margin=15)
    rect = vc.get_rect(800, 600)
    assert rect.x() > 600  # Anchored in top-right
    assert rect.y() >= 0
    assert vc.contains_point(QtCore.QPoint(rect.x() + 30, rect.y() + 30), 800, 600)

    # Hover test near center of cube
    cx, cy = vc.get_center(800, 600)
    hovered = vc.update_hover(QtCore.QPoint(cx, cy), 800, 600, 45.0, 30.0)
    print(f"   ViewCube hovered item: {vc.hovered_item}")
    print("   ViewCube passed!")


def test_jigs():
    print("2. Testing Interactive Jigs (AutoCAD EntityJig architecture)...")
    doc = CADDocument()
    cmd_mgr = CommandManager()

    # BoxJig
    jig = BoxJig(doc, cmd_mgr)
    assert jig.stage == 0
    jig.on_mouse_move(np.array([0.0, 0.0, 0.0], dtype=np.float32))
    jig.on_mouse_click(np.array([0.0, 0.0, 0.0], dtype=np.float32))
    assert jig.stage == 1

    # Mouse drag
    jig.on_mouse_move(np.array([20.0, 0.0, 30.0], dtype=np.float32))
    preview = jig.get_preview_mesh()
    assert preview is not None
    mesh, pos, color = preview
    assert len(mesh.vertices) > 0
    assert color[3] < 1.0  # Translucent ghost

    # Click second corner
    jig.on_mouse_click(np.array([20.0, 0.0, 30.0], dtype=np.float32))
    assert jig.stage == 2

    # Click height to finish
    done = jig.on_mouse_click(np.array([20.0, 15.0, 30.0], dtype=np.float32))
    assert done
    assert len(doc.get_all_objects()) == 1
    print("   BoxJig passed!")

    # CylinderJig
    cyl_jig = CylinderJig(doc, cmd_mgr)
    cyl_jig.on_mouse_click(np.array([0.0, 0.0, 0.0], dtype=np.float32))
    cyl_jig.on_mouse_move(np.array([10.0, 0.0, 0.0], dtype=np.float32))
    cyl_jig.on_mouse_click(np.array([10.0, 0.0, 0.0], dtype=np.float32))
    done = cyl_jig.on_mouse_click(np.array([10.0, 20.0, 0.0], dtype=np.float32))
    assert done
    assert len(doc.get_all_objects()) == 2
    print("   CylinderJig passed!")

    # MoveJig
    obj_id = doc.get_all_objects()[0].obj_id
    move_jig = MoveJig(doc, cmd_mgr, obj_id)
    move_jig.on_mouse_click(np.array([0.0, 0.0, 0.0], dtype=np.float32))
    move_jig.on_mouse_move(np.array([5.0, 0.0, 0.0], dtype=np.float32))
    done = move_jig.on_mouse_click(np.array([5.0, 0.0, 0.0], dtype=np.float32))
    assert done
    print("   MoveJig passed!")


def test_appload_plugin():
    print("3. Testing APPLOAD / NETLOAD Plugin System...")
    win = MainWindow()
    plugin_path = os.path.join(CURRENT_DIR, "plugins", "bracket_plugin.py")
    assert os.path.exists(plugin_path)

    ok, msg = win.plugin_mgr.load_plugin(plugin_path)
    assert ok, f"Failed to load plugin: {msg}"
    assert "bracket" in win.console.custom_commands

    # Execute custom command from plugin
    prev_count = len(win.doc.get_all_objects())
    win.console.custom_commands["bracket"]("35", "35", "5", "20")
    new_count = len(win.doc.get_all_objects())
    assert new_count == prev_count + 2  # Added 2 flanges for the bracket
    print(f"   Plugin loaded and custom 'bracket' command executed successfully! ({new_count} objects in scene)")
    print("   APPLOAD / NETLOAD test passed!")


def test_3d_viewport_controls():
    print("4. Testing 3D CAD Viewport Controls & UCS Triad...")
    win = MainWindow()
    vp = win.viewport

    # Check initial default 3D camera
    assert vp.azimuth == 45.0
    assert vp.elevation == 30.0
    assert vp.incanvas_menu.btn_view.text() == "[ SE Isometric ]"
    assert vp.incanvas_menu.btn_style.text() == "[ Shaded with Edges ]"

    # Test named view changes and in-canvas sync
    vp.set_named_view("top")
    assert abs(vp.elevation - 89.9) < 0.1
    assert vp.incanvas_menu.btn_view.text() == "[ Top ]"

    vp.set_named_view("front")
    assert vp.elevation == 0.0 and vp.azimuth == 0.0
    assert vp.incanvas_menu.btn_view.text() == "[ Front ]"

    vp.set_named_view("right")
    assert vp.elevation == 0.0 and vp.azimuth == 90.0
    assert vp.incanvas_menu.btn_view.text() == "[ Right ]"

    vp.set_named_view("isometric")
    assert vp.azimuth == 45.0 and vp.elevation == 30.0
    assert vp.incanvas_menu.btn_view.text() == "[ SE Isometric ]"

    # Test visual styles
    vp.incanvas_menu._set_style("wireframe", "[ 3D Wireframe ]")
    assert vp.visual_style == "wireframe"
    assert vp.incanvas_menu.btn_style.text() == "[ 3D Wireframe ]"

    vp.incanvas_menu._set_style("xray", "[ X-Ray ]")
    assert vp.visual_style == "xray"

    vp.incanvas_menu._set_style("shaded_edges", "[ Shaded with Edges ]")
    assert vp.visual_style == "shaded_edges"

    # Test UCS Icon widget
    assert vp.ucs_icon is not None
    assert vp.ucs_icon.testAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    print("   3D Viewport Controls & UCS Triad passed!")


def test_gpu_mesh_and_frustum_culling():
    print("5. Testing Hardware GPU VAO/VBO/EBO & Frustum Culling...")
    from core.geometry import create_box_mesh
    from core.gpu_mesh import GPUMesh
    from core.frustum import Frustum

    # Create window and activate OpenGL context
    win = MainWindow()
    win.show()
    app.processEvents()
    win.viewport.makeCurrent()

    # 1. Test GPUMesh VAO + VBO + Triangle EBO + Edge EBO
    box = create_box_mesh(10.0, 10.0, 10.0)
    gpu_mesh = GPUMesh(box)
    assert gpu_mesh.vao_faces > 0, "VAO for solid faces must be valid"
    assert gpu_mesh.vao_edges > 0, "VAO for CAD edges must be valid"
    assert gpu_mesh.vbo_vertices > 0, "VBO vertices must be allocated"
    assert gpu_mesh.ebo_triangles > 0, "EBO triangles must be allocated"
    assert gpu_mesh.ebo_edges > 0, "Edge Index Buffer (EBO) must be allocated"
    assert gpu_mesh.num_tri_indices == 36
    assert gpu_mesh.num_edge_indices > 0
    print("   GPU VAO/VBO and Edge EBO passed!")

    # 2. Test Frustum Culling visibility test
    # Create simple frustum planes: X in [-100, 100], Y in [-100, 100], Z in [1, 500]
    planes = np.array([
        [1.0, 0.0, 0.0, 100.0],   # Left: x >= -100
        [-1.0, 0.0, 0.0, 100.0],  # Right: x <= 100
        [0.0, 1.0, 0.0, 100.0],   # Bottom: y >= -100
        [0.0, -1.0, 0.0, 100.0],  # Top: y <= 100
        [0.0, 0.0, 1.0, -1.0],    # Near: z >= 1
        [0.0, 0.0, -1.0, 500.0],  # Far: z <= 500
    ], dtype=np.float32)
    frustum = Frustum(planes)

    # Object inside frustum
    assert frustum.is_sphere_visible(np.array([0.0, 0.0, 50.0], dtype=np.float32), 10.0) == True
    # Object completely to the right of frustum (x = 200, r = 10)
    assert frustum.is_sphere_visible(np.array([200.0, 0.0, 50.0], dtype=np.float32), 10.0) == False
    # Object behind near plane (z = -50, r = 10)
    assert frustum.is_sphere_visible(np.array([0.0, 0.0, -50.0], dtype=np.float32), 10.0) == False
    print("   Camera Frustum Culling calculation passed!")

    # 3. Test Full Viewport rendering with Frustum Culling
    # Add an object far away to the side (off-screen)
    win.cmd_mgr.execute(CreateBoxCommand(win.doc, 10.0, 10.0, 10.0, (5000.0, 0.0, 0.0), name="Offscreen_Box"))
    win.viewport.paintGL()
    assert win.viewport.culled_objects_count >= 1, "Offscreen object must be culled by Frustum Culling"
    assert win.viewport.rendered_objects_count >= 1, "Visible objects must be rendered on GPU"
    print(f"   Viewport Frustum Culling active: {win.viewport.rendered_objects_count} rendered, {win.viewport.culled_objects_count} culled!")
    print("   GPU VAO/VBO/EBO & Frustum Culling test passed!")


if __name__ == "__main__":
    test_viewcube()
    test_jigs()
    test_appload_plugin()
    test_3d_viewport_controls()
    test_gpu_mesh_and_frustum_culling()
    print("\n--- ALL ADVANCED AUTOCAD-STYLE FEATURES PASSED CLEANLY! ---")
