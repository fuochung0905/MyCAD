# -*- coding: utf-8 -*-
from typing import Optional
import math
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_arc_mesh, create_3point_arc_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .arc_command import CreateArcCommand

class ArcJig(CADJig):
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0  # 0: start point, 1: second point, 2: end point
        self.p1: Optional[np.ndarray] = None
        self.p2: Optional[np.ndarray] = None
        self.p3: Optional[np.ndarray] = None
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "ARC: Specify start point of arc:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"ARC: Start point ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 1:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"ARC: Second point on arc ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 2:
            try:
                arc_mesh, r, center = create_3point_arc_mesh(self.p1, self.p2, world_pt)
                self.preview_mesh = arc_mesh
                self.preview_pos = center.copy()
                self.prompt = f"ARC: Radius = {r:.2f} (Click end point to commit)"
            except Exception:
                self.preview_mesh = None

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.p1 = world_pt.copy()
            self.stage = 1
            self.prompt = "ARC: Specify second point of arc:"
            return False
        elif self.stage == 1:
            if np.linalg.norm(world_pt - self.p1) < 0.1:
                return False
            self.p2 = world_pt.copy()
            self.stage = 2
            self.prompt = "ARC: Specify end point of arc:"
            return False
        elif self.stage == 2:
            try:
                arc_mesh, r, center = create_3point_arc_mesh(self.p1, self.p2, world_pt)
                v1 = self.p1 - center
                v3 = world_pt - center
                sa = math.degrees(math.atan2(v1[1], v1[0])) % 360.0
                ea = math.degrees(math.atan2(v3[1], v3[0])) % 360.0
                cmd = CreateArcCommand(self.doc, radius=r, start_angle=sa, end_angle=ea, center=tuple(center), mesh=arc_mesh)
                self.cmd_mgr.execute(cmd)
                self.is_active = False
                self.preview_mesh = None
                return True
            except Exception:
                return False
        return False

    def get_preview_mesh(self):
        if self.stage == 2 and self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (0.2, 1.0, 0.4, 0.8)
        return None
