# -*- coding: utf-8 -*-
import sys, os
import pytest
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from core.document import CADDocument
from commands.command_manager import CommandManager
from commands.sweep import SweepCommand, SweepGeometryBuilder, SweepJig
from commands.line import CreateLineCommand
from commands.circle import CreateCircleCommand

def test_sweep_geometry_builder():
    doc = CADDocument()
    cmd1 = CreateCircleCommand(doc, radius=5.0, center=(0,0,0))
    cmd1.execute()
    c = cmd1.created_obj

    cmd2 = CreateLineCommand(doc, start=(0,0,0), end=(0,0,30))
    cmd2.execute()
    l = cmd2.created_obj

    mesh, brep = SweepGeometryBuilder.build(c, l)
    assert mesh is not None
    assert len(mesh.vertices) > 0
    assert len(mesh.triangles) > 0

def test_sweep_command_execution():
    doc = CADDocument()
    cmd1 = CreateCircleCommand(doc, radius=5.0, center=(0,0,0))
    cmd1.execute()
    c = cmd1.created_obj

    cmd2 = CreateLineCommand(doc, start=(0,0,0), end=(0,0,50))
    cmd2.execute()
    l = cmd2.created_obj

    cmd_sw = SweepCommand(doc, c.obj_id, l.obj_id)
    ok = cmd_sw.execute()
    assert ok is True
    assert cmd_sw.created_obj is not None
    assert cmd_sw.created_obj.kind == "Solid"
    # Verify position is [0, 0, 0] to prevent double-offset
    np.testing.assert_allclose(cmd_sw.created_obj.position, [0.0, 0.0, 0.0])

    # Test undo
    cmd_sw.undo()
    assert doc.get_object(cmd_sw.created_obj.obj_id) is None


def test_sweep_coplanar_circle_and_line_auto_align():
    """Tests sweeping a circle in XY plane along a line in XY plane (auto-aligned to 3D cylinder)."""
    doc = CADDocument()
    cmd1 = CreateCircleCommand(doc, radius=5.0, center=(10, 20, 0))
    cmd1.execute()
    c = cmd1.created_obj

    cmd2 = CreateLineCommand(doc, start=(30, -10, 0), end=(80, 20, 0))
    cmd2.execute()
    l = cmd2.created_obj

    cmd_sw = SweepCommand(doc, c.obj_id, l.obj_id)
    assert cmd_sw.execute() is True
    solid = cmd_sw.created_obj
    assert solid is not None
    # Verify 3D solid thickness in Z (must be ~10.0, NOT 0.0 flat ribbon)
    z_thickness = solid.mesh.vertices[:, 2].max() - solid.mesh.vertices[:, 2].min()
    assert z_thickness > 9.0


def test_sweep_polyline_corner_not_flattened():
    """Tests sweeping along an L-shaped path (đường gấp khúc); verifies no flattening at corner."""
    from core.geometry import create_polyline_mesh
    from core.document import CADObject

    doc = CADDocument()
    cmd1 = CreateCircleCommand(doc, radius=5.0, center=(0, 0, 0))
    cmd1.execute()
    c = cmd1.created_obj

    # L-shaped polyline path: vertical then 90-deg horizontal turn
    pts = [(0.0, 0.0, 0.0), (0.0, 0.0, 40.0), (40.0, 0.0, 40.0)]
    poly_mesh = create_polyline_mesh(pts, closed=False)
    poly_obj = CADObject(obj_id=0, name="L_Path", kind="Polyline", mesh=poly_mesh, position=np.zeros(3, dtype=np.float32))
    doc.add_object(poly_obj)

    cmd_sw = SweepCommand(doc, c.obj_id, poly_obj.obj_id)
    assert cmd_sw.execute() is True
    solid = cmd_sw.created_obj
    assert solid is not None

    # Check horizontal segment (X > 20) after the 90-degree corner
    seg2_pts = solid.mesh.vertices[solid.mesh.vertices[:, 0] > 20]
    assert len(seg2_pts) > 0
    z_thickness_seg2 = seg2_pts[:, 2].max() - seg2_pts[:, 2].min()
    y_thickness_seg2 = seg2_pts[:, 1].max() - seg2_pts[:, 1].min()

    # Must be a 3D tube (both Z and Y diameters ~10.0), NOT flattened to 0.0!
    assert z_thickness_seg2 > 8.0, f"Corner flattened! Z thickness was {z_thickness_seg2}"
    assert y_thickness_seg2 > 8.0, f"Corner flattened! Y thickness was {y_thickness_seg2}"


def test_sweep_wireframe_has_rich_edges_and_isolines():
    """Verify that swept 3D solids generate smooth circular rims and dense isoline ribs."""
    from commands.sweep.sweep_command import SweepCommand
    from commands.circle.circle_command import CreateCircleCommand
    from commands.line.line_command import CreateLineCommand

    doc = CADDocument()
    cmd1 = CreateCircleCommand(doc, radius=5.0, center=(0, 0, 0))
    cmd1.execute()
    c = cmd1.created_obj

    cmd2 = CreateLineCommand(doc, start=(0, 0, 0), end=(0, 0, 50))
    cmd2.execute()
    l = cmd2.created_obj

    cmd_sw = SweepCommand(doc, c.obj_id, l.obj_id)
    assert cmd_sw.execute() is True
    solid = cmd_sw.created_obj
    assert solid is not None

    # Should have dense boundary edges and isolines (> 100 edge segments)
    assert len(solid.mesh.edges) >= 100, f"Expected >= 100 edges, got {len(solid.mesh.edges)}"


def test_sweep_l_path_never_tapers_to_cone_or_whiskers():
    """Verify that sweeping a circle along an L-shaped polyline produces a uniform tube (not cones, zero whiskers)."""
    from commands.sweep.sweep_command import SweepCommand
    from commands.circle.circle_command import CreateCircleCommand
    from commands.primitive_commands import CreatePolylineCommand

    doc = CADDocument()
    # Circle at an offset (e.g. center=(20, 0, 0))
    cmd_c = CreateCircleCommand(doc, radius=5.0, center=(20, 0, 0))
    cmd_c.execute()
    c = cmd_c.created_obj

    # L-shaped path: (0, 0, 0) -> (0, 0, 30) -> (30, 0, 30)
    cmd_pl = CreatePolylineCommand(doc, points=[(0, 0, 0), (0, 0, 30), (30, 0, 30)])
    cmd_pl.execute()
    pl = cmd_pl.created_obj

    cmd_sw = SweepCommand(doc, c.obj_id, pl.obj_id)
    assert cmd_sw.execute() is True
    solid = cmd_sw.created_obj
    assert solid is not None

    v = solid.mesh.vertices
    # Overall bounding box must cover full path with diameter 10:
    # X in [-5, 30], Y in [-5, 5], Z in [0, 35]
    assert np.isclose(v[:, 0].min(), -5.0, atol=0.5)
    assert np.isclose(v[:, 0].max(), 30.0, atol=0.5)
    assert np.isclose(v[:, 1].min(), -5.0, atol=0.5)
    assert np.isclose(v[:, 1].max(), 5.0, atol=0.5)
    assert np.isclose(v[:, 2].min(), 0.0, atol=0.5)
    assert np.isclose(v[:, 2].max(), 35.0, atol=0.5)

    # Wireframe edges must be 100% inside the solid boundary (zero whiskers)
    ed = solid.mesh.edges.reshape(-1, 3)
    assert np.all(ed >= v.min(axis=0) - 1e-4)
    assert np.all(ed <= v.max(axis=0) + 1e-4)
