# -*- coding: utf-8 -*-
"""
Clean Architecture Unit Tests: Move, Boolean (Union, Subtract, Intersect), and FilletEdge
Tests domain logic builders and application command execution.
"""
import pytest
import numpy as np

from core.document import CADDocument, CADObject
from core.geometry import create_box_mesh, create_cylinder_mesh
from commands.command_manager import CommandManager

from commands.move import MoveCommand, MoveGeometryBuilder
from commands.boolean import UnionCommand, SubtractCommand, IntersectCommand, BooleanGeometryBuilder
from commands.fillet import FilletEdgeCommand, FilletGeometryBuilder


def test_move_geometry_builder_and_command():
    doc = CADDocument()
    cmd_mgr = CommandManager()
    
    mesh = create_box_mesh(10.0, 10.0, 10.0)
    obj = CADObject(obj_id=0, name="Box1", kind="Solid", mesh=mesh, position=np.array([5.0, 5.0, 0.0], dtype=np.float32))
    doc.add_object(obj)

    # Test MoveGeometryBuilder
    p0 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    p1 = np.array([10.0, 20.0, 0.0], dtype=np.float32)
    delta, dist = MoveGeometryBuilder.calculate_displacement(p0, p1)
    assert np.allclose(delta, [10.0, 20.0, 0.0])
    assert dist > 22.0

    # Test axis constrain (dominant Y axis)
    delta_c, _ = MoveGeometryBuilder.calculate_displacement(p0, p1, constrain_axis=True)
    assert np.allclose(delta_c, [0.0, 20.0, 0.0])

    # Test MoveCommand execution and undo
    cmd = MoveCommand(doc, obj.obj_id, 10.0, 0.0, 0.0)
    assert cmd_mgr.execute(cmd)
    assert np.allclose(obj.position, [15.0, 5.0, 0.0])

    cmd_mgr.undo()
    assert np.allclose(obj.position, [5.0, 5.0, 0.0])


def test_boolean_commands_and_builders():
    doc = CADDocument()
    cmd_mgr = CommandManager()

    mesh1 = create_box_mesh(10.0, 10.0, 10.0)
    b1 = CADObject(obj_id=0, name="SolidA", kind="Solid", mesh=mesh1, position=np.zeros(3, dtype=np.float32))
    doc.add_object(b1)

    mesh2 = create_box_mesh(10.0, 10.0, 10.0)
    b2 = CADObject(obj_id=0, name="SolidB", kind="Solid", mesh=mesh2, position=np.array([5.0, 0.0, 0.0], dtype=np.float32))
    doc.add_object(b2)

    # 1. Test Union
    cmd_union = UnionCommand(doc, [b1.obj_id, b2.obj_id])
    assert cmd_mgr.execute(cmd_union)
    assert doc.get_object(b2.obj_id) is None  # b2 merged into b1
    assert "Union" in b1.name

    # Undo Union
    cmd_mgr.undo()
    assert doc.get_object(b2.obj_id) is not None

    # 2. Test Subtract
    cmd_sub = SubtractCommand(doc, b1.obj_id, [b2.obj_id])
    assert cmd_mgr.execute(cmd_sub)
    assert "Subtract" in b1.name
    cmd_mgr.undo()

    # 3. Test Intersect
    cmd_int = IntersectCommand(doc, [b1.obj_id, b2.obj_id])
    assert cmd_mgr.execute(cmd_int)
    assert "Intersect" in b1.name


def test_fillet_geometry_builder_and_command():
    doc = CADDocument()
    cmd_mgr = CommandManager()

    mesh = create_box_mesh(10.0, 10.0, 10.0)
    box = CADObject(obj_id=0, name="FilletBox", kind="Solid", mesh=mesh, position=np.zeros(3, dtype=np.float32))
    doc.add_object(box)

    cmd_fillet = FilletEdgeCommand(doc, box.obj_id, radius=2.0)
    assert cmd_mgr.execute(cmd_fillet)
    assert box.parameters.get("fillet_radius") == 2.0

    cmd_mgr.undo()
    assert box.mesh is not None
