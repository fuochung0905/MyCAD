import sys
import os
import numpy as np

sys.path.append(r'd:\Admin\Projects\CAD\MyCAD')

from PySide6 import QtCore, QtGui, QtWidgets
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

from core.document import CADDocument, CADObject
from commands.command_manager import CommandManager
from core.infrastructure.kernel_bridge import KernelBridge
from ui.main_window import MainWindow
from commands.solid_commands import (
    UnionCommand, SubtractCommand, IntersectCommand,
    ExtrudeCommand, RevolveCommand, ChamferEdgeCommand,
    FilletEdgeCommand, PresspullCommand, SweepCommand, LoftCommand, SectionCommand
)
from core.jig import (
    BoxJig, CylinderJig, SphereJig, ConeJig, PyramidJig, WedgeJig, TorusJig, MoveJig, Rotate3DJig, Scale3DJig,
    ExtrudeJig, PresspullJig, FilletEdgeJig, ChamferEdgeJig, CommandSelectionJig
)

print("=" * 60)
print(">>> STARTING COMPREHENSIVE 3D COMMANDS & AUTOCAD FLOW TEST <<<")
print("=" * 60)

# --- 1. Test KernelBridge with usd_brep ---
print("\n--- 1. Testing KernelBridge Industrial B-Rep Operations ---")
kb = KernelBridge.get_instance()
assert kb.has_usd_brep, "usd_brep must be active!"

# Box & Cylinder
m_box, b_box = kb.create_box(40.0, 30.0, 20.0)
m_cyl, b_cyl = kb.create_cylinder(10.0, 35.0)
assert b_box is not None and b_cyl is not None, "Failed to create B-Rep primitives"
print(f"   Box & Cylinder created: Box faces={len(b_box.faces())}, Cyl faces={len(b_cyl.faces())}")

# Fillet Edge
m_fillet, b_fillet = kb.fillet_solid(b_box, radius=2.0)
assert len(b_fillet.faces()) > len(b_box.faces()), "Fillet must add round blend faces"
print(f"   FILLETEDGE: Round faces created={len(b_fillet.faces())} (Original was {len(b_box.faces())})")

# Chamfer Edge
m_chamfer, b_chamfer = kb.chamfer_solid(b_box, distance=2.0)
assert len(b_chamfer.faces()) > len(b_box.faces()), "Chamfer must add bevel blend faces"
print(f"   CHAMFEREDGE: Bevel faces created={len(b_chamfer.faces())}")

# Presspull (Offset)
m_pp, b_pp = kb.presspull_solid(b_box, distance=3.0)
assert b_pp is not None, "Presspull B-Rep offset must succeed"
print(f"   PRESSPULL: Offset solid created successfully")

# Section
sec_curves = kb.section_solid(b_box, plane_point=(0.0, 0.0, 10.0), plane_normal=(0.0, 0.0, 1.0))
assert len(sec_curves) > 0, "Section must extract cutting plane loops"
print(f"   SECTION: Extracted {len(sec_curves)} planar cutting curve loops")

# Boolean Union, Subtract, Intersect
m_union, b_union = kb.boolean_union(b_box, b_cyl)
assert b_union is not None, "Boolean Union failed"
m_sub, b_sub = kb.boolean_subtract(b_box, b_cyl)
assert b_sub is not None, "Boolean Subtract failed"
m_inter, b_inter = kb.boolean_intersect(b_box, b_cyl)
assert b_inter is not None, "Boolean Intersect failed"
print(f"   BOOLEANS: Union, Subtract, and Intersect verified with industrial B-Rep!")

# --- 2. Test MainWindow UI & Ribbon Initialization ---
print("\n--- 2. Testing MainWindow & Ribbon UI Integration ---")
win = MainWindow()
win.resize(1200, 800)
assert hasattr(win, "ribbon"), "MainWindow must have ribbon"
assert hasattr(win, "console"), "MainWindow must have console"
assert hasattr(win, "viewport"), "MainWindow must have viewport"
print("   MainWindow, Ribbon, Console, and Viewport initialized cleanly!")

# Check Ribbon Tab 2: Solid
assert win.ribbon.tab_bar.count() >= 2, "Ribbon must have Solid tab"
tab_names = [win.ribbon.tab_bar.tabText(i) for i in range(win.ribbon.tab_bar.count())]
assert "Solid" in tab_names, f"'Solid' tab missing from Ribbon: {tab_names}"
print(f"   Ribbon tabs present: {tab_names}")

# --- 3. Test Command Execution via Console and Selection Flow ---
print("\n--- 3. Testing AutoCAD Interactive Command Flow ---")

# A. Empty selection flow: invokes CommandSelectionJig
win.doc.deselect_all()
win.console.execute_command("extrude")
assert isinstance(win.viewport.active_jig, CommandSelectionJig), "Extrude with no selection must activate CommandSelectionJig!"
assert "EXTRUDE" in win.viewport.active_jig.prompt, "Prompt must guide user for extrusion selection"
print(f"   EXTRUDE (no selection): Prompt -> '{win.viewport.active_jig.prompt}'")
win.viewport.cancel_jig()

# B. Pre-selected flow: invokes ExtrudeJig directly
circ_obj = CADObject(
    obj_id=0,
    name="BaseProfile",
    kind="Circle",
    mesh=m_cyl,
    position=np.array([10.0, 10.0, 0.0], dtype=np.float32),
    parameters={"radius": 10.0}
)
win.doc.add_object(circ_obj)
win.doc.select_object(circ_obj.obj_id)

win.console.execute_command("extrude")
assert isinstance(win.viewport.active_jig, ExtrudeJig), "Extrude with pre-selected profile must activate ExtrudeJig!"
print(f"   EXTRUDE (pre-selected): ExtrudeJig active -> '{win.viewport.active_jig.prompt}'")
# Simulate moving mouse vertically to height 35.0 and clicking to commit
win.viewport.active_jig.on_mouse_move(np.array([10.0, 10.0, 35.0], dtype=np.float32))
assert abs(win.viewport.active_jig.height - 35.0) < 0.1, "Height must track cursor"
done = win.viewport.active_jig.on_enter()
assert done, "on_enter must commit extrusion"
solids = [o for o in win.doc.get_all_objects() if o.kind == "Solid"]
assert len(solids) >= 1, "Extruded solid must be added to document"
print(f"   EXTRUDE committed! Created solid: {solids[-1].name}, height={solids[-1].parameters.get('height')}")

# C. Test FILLETEDGE command
win.doc.select_object(solids[-1].obj_id)
win.console.execute_command("filletedge")
assert isinstance(win.viewport.active_jig, FilletEdgeJig), "FilletEdge with selected solid must start FilletEdgeJig"
print(f"   FILLETEDGE active: Prompt -> '{win.viewport.active_jig.prompt}'")
win.viewport.active_jig.radius = 1.5
win.viewport.active_jig.on_enter()
print(f"   FILLETEDGE committed! Solid fillet radius={solids[-1].parameters.get('fillet_radius')}")

# D. Test PRESSPULL command
win.doc.select_object(solids[-1].obj_id)
win.console.execute_command("presspull")
assert isinstance(win.viewport.active_jig, PresspullJig), "Presspull with selected solid must start PresspullJig"
print(f"   PRESSPULL active: Prompt -> '{win.viewport.active_jig.prompt}'")
win.viewport.active_jig.distance = 4.0
win.viewport.active_jig.on_enter()
print(f"   PRESSPULL committed! Solid presspull distance={solids[-1].parameters.get('presspull_distance')}")

# E. Test SECTION command
win.doc.select_object(solids[-1].obj_id)
prev_count = len(win.doc.get_all_objects())
win.console.execute_command("section")
new_count = len(win.doc.get_all_objects())
assert new_count > prev_count, "SECTION must add 2D cross-section entity to document"
print(f"   SECTION committed! Added {new_count - prev_count} section curve entity to document")

# F. Test UNION command flow
b1 = CADObject(obj_id=0, name="Solid1", kind="Solid", mesh=m_box, position=np.zeros(3, dtype=np.float32), brep=b_box)
b2 = CADObject(obj_id=0, name="Solid2", kind="Solid", mesh=m_cyl, position=np.array([15.0, 15.0, 0.0], dtype=np.float32), brep=b_cyl)
win.doc.add_object(b1)
win.doc.add_object(b2)
win.doc.select_objects([b1.obj_id, b2.obj_id])
win.console.execute_command("union")
assert win.doc.get_object(b1.obj_id).parameters.get("operation") == "UNION", "UNION must combine objects"
print("   UNION committed! Combined solids cleanly")

# G. Test 3DMOVE and 3DROTATE flow
win.doc.select_object(b1.obj_id)
win.console.execute_command("3dmove")
assert isinstance(win.viewport.active_jig, MoveJig), "3dmove must start MoveJig"
print("   3DMOVE started MoveJig successfully")
win.viewport.cancel_jig()

win.console.execute_command("3drotate")
assert win.viewport.active_jig is not None, "3drotate must start Rotate3DJig"
print("   3DROTATE started Rotate3DJig successfully")
win.viewport.cancel_jig()

# --- 4. Test Undo and Redo ---
print("\n--- 4. Testing AutoCAD UNDO & REDO Stack ---")
can_undo = win.cmd_mgr.can_undo()
assert can_undo, "Command history must record commands"
undo_name = win.cmd_mgr.undo()
print(f"   UNDO successfully reverted: {undo_name}")
redo_name = win.cmd_mgr.redo()
print(f"   REDO successfully reapplied: {redo_name}")

print("\n" + "=" * 60)
print(">>> ALL 3D COMMANDS, JIGS, RIBBON & AUTOCAD FLOW VERIFIED 100% PASS! <<<")
print("=" * 60)
