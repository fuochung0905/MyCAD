# -*- coding: utf-8 -*-
"""
Cylinder Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD CYLINDER.
"""

from typing import Optional
import math
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_cylinder_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .cylinder_command import CreateCylinderCommand

class CylinderJig(CADJig):
    """
    AutoCAD CYLINDER Interactive Jig:
    Stage 0: Pick center point of base.
    Stage 1: Drag radius on XY ground plane.
    Stage 2: Drag height vertically along +Z.
    Click -> commits CreateCylinderCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0
        self.center: Optional[np.ndarray] = None
        self.radius = 10.0
        self.height = 20.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "CYLINDER: Specify center point of base:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"CYLINDER: Center point ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            r = math.sqrt(dx * dx + dy * dy)
            self.radius = max(0.5, r)
            self.preview_mesh = create_cylinder_mesh(self.radius, 0.2, center=False)
            self.preview_pos = self.center.copy()
            self.prompt = f"CYLINDER: Radius = {self.radius:.1f} (Click second point for radius, or type value)"
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.center[2])
            if abs(vert_h) < 0.2:
                vert_h = 0.2 if vert_h >= 0 else -0.2
            self.height = vert_h
            self.preview_mesh = create_cylinder_mesh(self.radius, abs(self.height), center=False)
            if self.height >= 0:
                self.preview_pos = self.center.copy()
            else:
                self.preview_pos = self.center + np.array([0.0, 0.0, self.height], dtype=np.float32)
            self.prompt = f"CYLINDER: Height = {self.height:.1f} (Click to commit, or type height)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.stage = 1
            self.prompt = "CYLINDER: Specify radius:"
            return False
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            r = math.sqrt(dx * dx + dy * dy)
            if r > 0.1:
                self.radius = r
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = self.center.copy()
            self.prompt = "CYLINDER: Specify height:"
            return False
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.center[2])
            h = abs(vert_h) if abs(vert_h) >= 0.5 else 10.0
            pos = self.center.copy() if vert_h >= 0 else (self.center + np.array([0.0, 0.0, vert_h], dtype=np.float32))
            cmd = CreateCylinderCommand(self.doc, radius=self.radius, height=h, position=tuple(pos))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            self.is_vertical_drag = False
            self.preview_mesh = None
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (0.2, 0.8, 0.4, 0.45)
        return None
