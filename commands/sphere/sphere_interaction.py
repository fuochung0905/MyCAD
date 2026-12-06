# -*- coding: utf-8 -*-
from typing import Optional
import math
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_sphere_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .sphere_command import CreateSphereCommand

class SphereJig(CADJig):
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0
        self.center: Optional[np.ndarray] = None
        self.radius = 10.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "SPHERE: Specify center point of sphere:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"SPHERE: Center ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            dz = float(world_pt[2] - self.center[2])
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            self.radius = max(0.5, r)
            self.preview_mesh = create_sphere_mesh(self.radius, lat_segments=12, lon_segments=20)
            self.preview_pos = self.center.copy()
            self.prompt = f"SPHERE: Radius = {self.radius:.1f} (Click to commit)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.stage = 1
            self.prompt = "SPHERE: Specify radius:"
            return False
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            dz = float(world_pt[2] - self.center[2])
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            if r > 0.1:
                self.radius = r
            cmd = CreateSphereCommand(self.doc, radius=self.radius, position=tuple(self.center))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            self.preview_mesh = None
            return True
        return False

    def get_preview_mesh(self):
        if self.stage == 1 and self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (0.8, 0.4, 0.9, 0.45)
        return None
