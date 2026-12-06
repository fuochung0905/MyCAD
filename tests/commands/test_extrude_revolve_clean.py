# -*- coding: utf-8 -*-
import sys, os
import pytest
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from core.document import CADDocument
from commands.circle import CreateCircleCommand
from commands.extrude import ExtrudeCommand, ExtrudeGeometryBuilder
from commands.revolve import RevolveCommand, RevolveGeometryBuilder

def test_extrude_clean_command():
    doc = CADDocument()
    cmd_c = CreateCircleCommand(doc, radius=10.0, center=(0,0,0))
    cmd_c.execute()
    c = cmd_c.created_obj

    cmd_ext = ExtrudeCommand(doc, c.obj_id, height=35.0)
    ok = cmd_ext.execute()
    assert ok is True
    obj = cmd_ext.created_obj
    assert obj.kind == "Solid"
    assert len(obj.mesh.vertices) > 0

def test_revolve_clean_command():
    doc = CADDocument()
    cmd_c = CreateCircleCommand(doc, radius=5.0, center=(20,0,0))
    cmd_c.execute()
    c = cmd_c.created_obj

    cmd_rev = RevolveCommand(doc, c.obj_id, angle_deg=360.0)
    ok = cmd_rev.execute()
    assert ok is True
    obj = cmd_rev.created_obj
    assert obj.kind == "Solid"
    assert len(obj.mesh.vertices) > 0
