# -*- coding: utf-8 -*-
import sys, os
import pytest
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from core.document import CADDocument
from commands.box import CreateBoxCommand, BoxGeometryBuilder
from commands.cylinder import CreateCylinderCommand, CylinderGeometryBuilder
from commands.line import CreateLineCommand, LineGeometryBuilder
from commands.circle import CreateCircleCommand, CircleGeometryBuilder

def test_box_clean_command():
    doc = CADDocument()
    cmd = CreateBoxCommand(doc, 20.0, 30.0, 40.0, position=(10.0, 20.0, 0.0))
    ok = cmd.execute()
    assert ok is True
    obj = cmd.created_obj
    assert obj.kind == "Box"
    assert len(obj.mesh.vertices) >= 8

def test_cylinder_clean_command():
    doc = CADDocument()
    cmd = CreateCylinderCommand(doc, radius=10.0, height=25.0)
    ok = cmd.execute()
    assert ok is True
    obj = cmd.created_obj
    assert obj.kind == "Cylinder"
    assert len(obj.mesh.vertices) >= 20

def test_line_clean_command():
    doc = CADDocument()
    cmd = CreateLineCommand(doc, start=(0,0,0), end=(50,50,0))
    ok = cmd.execute()
    assert ok is True
    obj = cmd.created_obj
    assert obj.kind == "Line"
    assert len(obj.mesh.vertices) == 2

def test_circle_clean_command():
    doc = CADDocument()
    cmd = CreateCircleCommand(doc, radius=15.0, center=(10,10,0))
    ok = cmd.execute()
    assert ok is True
    obj = cmd.created_obj
    assert obj.kind == "Circle"
    assert len(obj.mesh.vertices) >= 16
