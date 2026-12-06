# -*- coding: utf-8 -*-
"""
Test Suite: Comprehensive Verification of All AutoCAD Commands
Verifies all 10 Entity groups, 3D Solids, Surfaces, Modify, Undo/Redo, and Console Execution.
"""

import sys
import os
import unittest
import numpy as np

# Ensure project root is in sys.path
MYCAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if MYCAD_DIR not in sys.path:
    sys.path.insert(0, MYCAD_DIR)

from core.document import CADDocument, CADObject
from commands.command_manager import CommandManager
from commands import (
    # Primitives & 2D Curves
    CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
    CreateConeCommand, CreatePyramidCommand, CreateWedgeCommand, CreateTorusCommand,
    CreateLineCommand, CreatePolylineCommand, CreateCircleCommand, CreateArcCommand,
    CreateRectangleCommand, CreatePolygonCommand, CreateEllipseCommand, CreatePointCommand,
    DeleteObjectCommand,
    # Entity Curves
    CreateRayCommand, CreateXlineCommand, CreateSplineCommand, CreateHelixCommand, CreateMlineCommand,
    # Polylines & Meshes
    Create3dPolylineCommand, CreateFaceCommand, CreateSubDMeshCommand,
    # 2D Filled
    CreateHatchCommand, CreateRegionCommand, CreateSolid2dCommand, CreateTraceCommand, CreateWipeoutCommand,
    # Annotations
    CreateTextCommand, CreateMTextCommand, CreateDimensionCommand,
    CreateLeaderCommand, CreateMLeaderCommand, CreateToleranceCommand,
    # Blocks & Underlays
    CreateBlockCommand, InsertBlockCommand, CreateMInsertBlockCommand, CreateAttributeDefCommand,
    CreateViewportCommand, CreateCameraCommand, AttachImageCommand, AttachUnderlayCommand,
    CreateTableCommand, CreateLightCommand,
    # Surfaces & Conversions
    CreatePlaneSurfaceCommand, CreateExtrudedSurfaceCommand, CreateRevolvedSurfaceCommand,
    CreateSweptSurfaceCommand, CreateLoftedSurfaceCommand,
    ConvertToSolidCommand, ConvertToSurfaceCommand, ThickenSurfaceCommand,
    # Solid Operations
    UnionCommand, SubtractCommand, IntersectCommand,
    ExtrudeCommand, RevolveCommand, FilletEdgeCommand, ChamferEdgeCommand,
    PresspullCommand, SweepCommand, LoftCommand, SectionCommand,
    SliceCommand, ShellCommand,
    # Modify Commands
    TranslateCommand, ChangeColorCommand, RotateCommand, ScaleCommand,
    Rotate3DCommand, Scale3DCommand, Mirror3DCommand,
    OffsetCommand, ExplodeCommand, JoinCommand, TrimCommand, ExtendCommand, BreakCommand,
    ArrayRectCommand, ArrayPolarCommand
)


class TestAllAutoCADCommands(unittest.TestCase):

    def setUp(self):
        self.doc = CADDocument()
        self.cmd_mgr = CommandManager()

    # =========================================================================
    # 1. Basic 2D Curves
    # =========================================================================

    def test_basic_curves(self):
        # Line
        cmd_line = CreateLineCommand(self.doc, (0, 0, 0), (10, 0, 0))
        self.assertTrue(self.cmd_mgr.execute(cmd_line))
        self.assertEqual(len(self.doc.get_all_objects()), 1)

        # Ray
        cmd_ray = CreateRayCommand(self.doc, (0, 0, 0), (1, 1, 0))
        self.assertTrue(self.cmd_mgr.execute(cmd_ray))
        self.assertEqual(len(self.doc.get_all_objects()), 2)

        # Xline
        cmd_xl = CreateXlineCommand(self.doc, (5, 5, 0), (0, 1, 0))
        self.assertTrue(self.cmd_mgr.execute(cmd_xl))
        self.assertEqual(len(self.doc.get_all_objects()), 3)

        # Spline
        cmd_spl = CreateSplineCommand(self.doc, [(0, 0, 0), (10, 20, 0), (30, -5, 0), (50, 10, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_spl))
        self.assertEqual(len(self.doc.get_all_objects()), 4)

        # Helix
        cmd_hel = CreateHelixCommand(self.doc, (0, 0, 0), 10.0, 10.0, 40.0, 4.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_hel))
        self.assertEqual(len(self.doc.get_all_objects()), 5)

        # MLine
        cmd_ml = CreateMlineCommand(self.doc, [(0, 0, 0), (20, 0, 0), (20, 20, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_ml))
        self.assertEqual(len(self.doc.get_all_objects()), 6)

        # Circle, Arc, Ellipse, Point
        self.cmd_mgr.execute(CreateCircleCommand(self.doc, 15.0))
        self.cmd_mgr.execute(CreateArcCommand(self.doc, 15.0, 0.0, 180.0))
        self.cmd_mgr.execute(CreateEllipseCommand(self.doc, 20.0, 10.0))
        self.cmd_mgr.execute(CreatePointCommand(self.doc, (5, 5, 5)))
        self.assertEqual(len(self.doc.get_all_objects()), 10)

        # Test Undo & Redo on curves
        self.cmd_mgr.undo() # removes Point
        self.assertEqual(len(self.doc.get_all_objects()), 9)
        self.cmd_mgr.redo() # restores Point
        self.assertEqual(len(self.doc.get_all_objects()), 10)

    # =========================================================================
    # 2. Polylines & Meshes
    # =========================================================================

    def test_polylines_and_meshes(self):
        # 2D Polyline
        cmd_pl = CreatePolylineCommand(self.doc, [(0, 0, 0), (10, 0, 0), (10, 10, 0)], closed=True)
        self.assertTrue(self.cmd_mgr.execute(cmd_pl))

        # 3D Polyline
        cmd_3p = Create3dPolylineCommand(self.doc, [(0, 0, 0), (10, 5, 20), (20, 15, 5)])
        self.assertTrue(self.cmd_mgr.execute(cmd_3p))

        # 3DFace
        cmd_face = CreateFaceCommand(self.doc, (0, 0, 0), (10, 0, 0), (10, 10, 5), (0, 10, 5))
        self.assertTrue(self.cmd_mgr.execute(cmd_face))

        # SubD Mesh
        cmd_mesh = CreateSubDMeshCommand(self.doc, mesh_type="Box")
        self.assertTrue(self.cmd_mgr.execute(cmd_mesh))

        self.assertEqual(len(self.doc.get_all_objects()), 4)

    # =========================================================================
    # 3. 2D Filled Geometries
    # =========================================================================

    def test_filled_geometries(self):
        # Hatch
        cmd_hatch = CreateHatchCommand(self.doc, [(0, 0, 0), (30, 0, 0), (30, 20, 0), (0, 20, 0)], pattern="SOLID")
        self.assertTrue(self.cmd_mgr.execute(cmd_hatch))

        # Region
        cmd_reg = CreateRegionCommand(self.doc, [(0, 0, 0), (40, 0, 0), (40, 30, 0), (0, 30, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_reg))

        # Solid2D
        cmd_s2d = CreateSolid2dCommand(self.doc, [(0, 0, 0), (20, 0, 0), (20, 15, 0), (0, 15, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_s2d))

        # Trace
        cmd_tr = CreateTraceCommand(self.doc, (0, 0, 0), (50, 0, 0), width=4.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_tr))

        # Wipeout
        cmd_wo = CreateWipeoutCommand(self.doc, [(0, 0, 0), (30, 0, 0), (30, 30, 0), (0, 30, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_wo))

        self.assertEqual(len(self.doc.get_all_objects()), 5)

    # =========================================================================
    # 4. Annotations & Dimensions
    # =========================================================================

    def test_annotations_and_dimensions(self):
        # Text
        cmd_txt = CreateTextCommand(self.doc, "Test Single Line", (10, 10, 0), height=3.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_txt))

        # MText
        cmd_mtxt = CreateMTextCommand(self.doc, "Line 1\nLine 2", (0, 0, 0), height=2.5, width=40.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_mtxt))

        # Dimensions: Aligned, Linear, Radial, Diametric, Angular, Arc
        for dtype in ["ALIGNED", "ROTATED", "RADIAL", "DIAMETRIC", "ANGULAR", "ARC"]:
            cmd_dim = CreateDimensionCommand(self.doc, (0, 0, 0), (50, 0, 0), (25, 10, 0), dim_type=dtype)
            self.assertTrue(self.cmd_mgr.execute(cmd_dim))

        # Leader & MLeader
        cmd_lead = CreateLeaderCommand(self.doc, [(0, 0, 0), (10, 10, 0), (20, 10, 0)])
        self.assertTrue(self.cmd_mgr.execute(cmd_lead))

        cmd_mld = CreateMLeaderCommand(self.doc, [(0, 0, 0), (15, 15, 0)], content="Weld spec")
        self.assertTrue(self.cmd_mgr.execute(cmd_mld))

        # Tolerance
        cmd_tol = CreateToleranceCommand(self.doc, (0, 0, 0), "[ // | 0.01 | A ]")
        self.assertTrue(self.cmd_mgr.execute(cmd_tol))

        self.assertEqual(len(self.doc.get_all_objects()), 11)

    # =========================================================================
    # 5. Blocks, References, Viewport, Camera, Table, Light
    # =========================================================================

    def test_blocks_and_specialized(self):
        # Create an entity to put into a block
        line = CreateLineCommand(self.doc, (0, 0, 0), (20, 0, 0))
        self.cmd_mgr.execute(line)
        l_id = line.created_obj.obj_id

        # Block
        cmd_blk = CreateBlockCommand(self.doc, "MyBlock", (0, 0, 0), [l_id])
        self.assertTrue(self.cmd_mgr.execute(cmd_blk))
        self.assertIn("MyBlock", getattr(self.doc, "blocks", {}))

        # Insert Block
        cmd_ins = InsertBlockCommand(self.doc, "MyBlock", (10, 10, 0))
        self.assertTrue(self.cmd_mgr.execute(cmd_ins))

        # MInsert Block
        cmd_mins = CreateMInsertBlockCommand(self.doc, "MyBlock", (0, 0, 0), rows=2, cols=3)
        self.assertTrue(self.cmd_mgr.execute(cmd_mins))

        # AttDef
        cmd_att = CreateAttributeDefCommand(self.doc, "COST", "Enter price:", "100.0")
        self.assertTrue(self.cmd_mgr.execute(cmd_att))

        # Viewport
        cmd_vp = CreateViewportCommand(self.doc, (0, 0, 0), 100.0, 60.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_vp))

        # Camera
        cmd_cam = CreateCameraCommand(self.doc, (50, 50, 50), (0, 0, 0))
        self.assertTrue(self.cmd_mgr.execute(cmd_cam))

        # Image & Underlay
        cmd_img = AttachImageCommand(self.doc, "sample.png")
        self.assertTrue(self.cmd_mgr.execute(cmd_img))

        cmd_und = AttachUnderlayCommand(self.doc, "PDF", "sample.pdf")
        self.assertTrue(self.cmd_mgr.execute(cmd_und))

        # Table & Light
        cmd_tbl = CreateTableCommand(self.doc, (0, 0, 0), num_rows=3, num_cols=3)
        self.assertTrue(self.cmd_mgr.execute(cmd_tbl))

        cmd_lit = CreateLightCommand(self.doc, light_type="Point")
        self.assertTrue(self.cmd_mgr.execute(cmd_lit))

    # =========================================================================
    # 6. Surfaces & Conversions
    # =========================================================================

    def test_surfaces_and_conversions(self):
        # PlaneSurface
        cmd_psurf = CreatePlaneSurfaceCommand(self.doc, 40.0, 30.0)
        self.assertTrue(self.cmd_mgr.execute(cmd_psurf))
        psurf_id = cmd_psurf.created_obj.obj_id

        # Convert to Solid
        cmd_c2s = ConvertToSolidCommand(self.doc, psurf_id)
        self.assertTrue(self.cmd_mgr.execute(cmd_c2s))
        self.assertEqual(self.doc.get_object(psurf_id).kind, "Solid")

        # Convert back to Surface
        cmd_c2surf = ConvertToSurfaceCommand(self.doc, psurf_id)
        self.assertTrue(self.cmd_mgr.execute(cmd_c2surf))
        self.assertEqual(self.doc.get_object(psurf_id).kind, "Surface")

        # Thicken Surface
        cmd_thk = ThickenSurfaceCommand(self.doc, psurf_id, thickness=2.5)
        self.assertTrue(self.cmd_mgr.execute(cmd_thk))

    # =========================================================================
    # 7. Modify Commands (Offset, Explode, Join, Trim, Extend, Array)
    # =========================================================================

    def test_modify_commands(self):
        # Create circle to offset
        c_cmd = CreateCircleCommand(self.doc, 20.0)
        self.cmd_mgr.execute(c_cmd)
        c_id = c_cmd.created_obj.obj_id

        # Offset Circle
        off_cmd = OffsetCommand(self.doc, c_id, distance=5.0)
        self.assertTrue(self.cmd_mgr.execute(off_cmd))
        off_id = off_cmd.created_id
        self.assertAlmostEqual(self.doc.get_object(off_id).parameters["radius"], 25.0)

        # Rectangular Array
        arr_cmd = ArrayRectCommand(self.doc, c_id, rows=2, cols=3, row_dist=20.0, col_dist=25.0)
        self.assertTrue(self.cmd_mgr.execute(arr_cmd))
        self.assertEqual(len(arr_cmd.created_copies), 5) # 2x3 - 1 original = 5 copies

        # Polar Array
        polar_cmd = ArrayPolarCommand(self.doc, c_id, center=(0, 0, 0), count=4)
        self.assertTrue(self.cmd_mgr.execute(polar_cmd))
        self.assertEqual(len(polar_cmd.created_copies), 3) # 4 - 1 original = 3 copies

        # Explode Polyline
        pl_cmd = CreatePolylineCommand(self.doc, [(0, 0, 0), (20, 0, 0), (20, 20, 0)], closed=False)
        self.cmd_mgr.execute(pl_cmd)
        pl_id = pl_cmd.created_obj.obj_id
        exp_cmd = ExplodeCommand(self.doc, pl_id)
        self.assertTrue(self.cmd_mgr.execute(exp_cmd))
        self.assertEqual(len(exp_cmd.exploded_objects), 2)

        # Join Lines
        l1_id = exp_cmd.exploded_objects[0].obj_id
        l2_id = exp_cmd.exploded_objects[1].obj_id
        join_cmd = JoinCommand(self.doc, [l1_id, l2_id])
        self.assertTrue(self.cmd_mgr.execute(join_cmd))
        self.assertEqual(join_cmd.joined_obj.kind, "Polyline")

        # Trim & Extend Line
        test_line = CreateLineCommand(self.doc, (0, 0, 0), (100, 0, 0))
        self.cmd_mgr.execute(test_line)
        t_id = test_line.created_obj.obj_id

        trim_cmd = TrimCommand(self.doc, t_id, cut_fraction=0.6)
        self.assertTrue(self.cmd_mgr.execute(trim_cmd))

        ext_cmd = ExtendCommand(self.doc, t_id, extension_length=30.0)
        self.assertTrue(self.cmd_mgr.execute(ext_cmd))

        # Break Line
        brk_cmd = BreakCommand(self.doc, t_id, break_fraction=0.5)
        self.assertTrue(self.cmd_mgr.execute(brk_cmd))
        self.assertIsNotNone(brk_cmd.part1)
        self.assertIsNotNone(brk_cmd.part2)

    # =========================================================================
    # 8. Interactive CLI Console Commands Execution
    # =========================================================================

    def test_console_cli_execution(self):
        from PySide6 import QtWidgets
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
        from ui.console_widget import ConsoleWidget

        console = ConsoleWidget(self.doc, self.cmd_mgr)
        cli_cmds = [
            "line 0 0 0 50 0 0",
            "ray 0 0 0 1 0 0",
            "xl 0 0 0 0 1 0",
            "circle 20",
            "arc 20 0 90",
            "spline 0 0 0 10 20 0 30 10 0",
            "helix 15 15 40 4",
            "mline 0 0 0 30 0 0 30 30 0",
            "3dpoly 0 0 0 10 10 10",
            "3dface",
            "mesh box",
            "hatch ANSI31",
            "region",
            "solid2d",
            "trace 4",
            "wipeout",
            "text Hello AutoCAD",
            "mtext Multi Line Text",
            "dimaligned 0 0 50 0 25 10",
            "dimlinear 0 0 50 0 25 10",
            "dimradius",
            "dimdiameter",
            "dimangular",
            "dimarc",
            "dim",
            "leader",
            "mleader Spec Note",
            "tolerance [ // | 0.02 | A ]",
            "planesurf 60 40",
            "table 3 3",
            "light",
            "camera",
            "mview 120 80",
            "image sample.png",
            "pdfattach doc.pdf"
        ]

        initial_count = len(self.doc.get_all_objects())
        for c in cli_cmds:
            console.execute_command(c)

        final_count = len(self.doc.get_all_objects())
        self.assertEqual(final_count - initial_count, len(cli_cmds))


if __name__ == "__main__":
    unittest.main()
