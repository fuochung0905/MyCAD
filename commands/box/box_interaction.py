# -*- coding: utf-8 -*-
"""
Box Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD BOX.
"""

from typing import Optional
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_box_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .box_command import CreateBoxCommand

class BoxJig(CADJig):
    """
    AutoCAD BOX Interactive Jig:
    Stage 0: Pick first corner on ground plane.
    Stage 1: Drag opposite corner (Length X & Width Y on XY plane).
    Stage 2: Drag height vertically along +Z.
    Click -> commits CreateBoxCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0
        self.pt1: Optional[np.ndarray] = None
        self.pt2: Optional[np.ndarray] = None
        self.height: Optional[float] = None
        self.dim_x = 10.0
        self.dim_y = 10.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "BOX: Specify first corner point (click on model or grid):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"BOX: First corner ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 1:
            dx = float(world_pt[0] - self.pt1[0])
            dy = float(world_pt[1] - self.pt1[1])
            self.dim_x = abs(dx) if abs(dx) > 0.5 else 1.0
            self.dim_y = abs(dy) if abs(dy) > 0.5 else 1.0
            base_x = min(self.pt1[0], world_pt[0])
            base_y = min(self.pt1[1], world_pt[1])
            self.preview_mesh = create_box_mesh(self.dim_x, self.dim_y, 0.2, center=False)
            self.preview_pos = np.array([base_x, base_y, self.pt1[2]], dtype=np.float32)
            self.prompt = f"BOX: Size = {self.dim_x:.1f} x {self.dim_y:.1f} (Click second corner, or type dimensions)"
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.pt1[2])
            if abs(vert_h) < 0.2:
                vert_h = 0.2 if vert_h >= 0 else -0.2
            self.height = vert_h
            base_x = min(self.pt1[0], self.pt2[0])
            base_y = min(self.pt1[1], self.pt2[1])
            base_z = self.pt1[2] if self.height >= 0 else self.pt1[2] + self.height
            self.preview_mesh = create_box_mesh(self.dim_x, self.dim_y, abs(self.height), center=False)
            self.preview_pos = np.array([base_x, base_y, base_z], dtype=np.float32)
            self.prompt = f"BOX: Height = {self.height:.1f} (Click to commit, or type height)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.pt1 = world_pt.copy()
            self.stage = 1
            self.prompt = "BOX: Specify other corner:"
            return False
        elif self.stage == 1:
            dx = float(world_pt[0] - self.pt1[0])
            dy = float(world_pt[1] - self.pt1[1])
            if abs(dx) < 0.2 and abs(dy) < 0.2:
                return False
            self.pt2 = world_pt.copy()
            self.dim_x = max(0.5, abs(dx))
            self.dim_y = max(0.5, abs(dy))
            self.stage = 2
            self.is_vertical_drag = True
            self.base_pt = np.array([min(self.pt1[0], self.pt2[0]), min(self.pt1[1], self.pt2[1]), self.pt1[2]], dtype=np.float32)
            self.prompt = "BOX: Specify height:"
            return False
        elif self.stage == 2:
            vert_h = float(world_pt[2] - self.pt1[2])
            h = abs(vert_h) if abs(vert_h) >= 0.5 else 10.0
            base_x = min(self.pt1[0], self.pt2[0])
            base_y = min(self.pt1[1], self.pt2[1])
            base_z = self.pt1[2] if vert_h >= 0 else self.pt1[2] + vert_h
            cmd = CreateBoxCommand(self.doc, self.dim_x, self.dim_y, h, position=(base_x, base_y, base_z))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            self.is_vertical_drag = False
            self.preview_mesh = None
            return True
        return False

    def get_preview_mesh(self):
        if self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (0.2, 0.6, 1.0, 0.45)
        return None
