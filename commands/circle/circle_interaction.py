# -*- coding: utf-8 -*-
"""
Circle Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD CIRCLE.
"""

from typing import Optional
import math
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_circle_mesh, create_line_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .circle_command import CreateCircleCommand

class CircleJig(CADJig):
    """
    AutoCAD CIRCLE Interactive Jig:
    Stage 0: Pick center point.
    Stage 1: Drag radius -> dynamic circle wireframe preview + radial rubber-band line.
    Click -> commits CreateCircleCommand to document.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0
        self.center: Optional[np.ndarray] = None
        self.radius = 25.0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "CIRCLE: Specify center point for circle:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.preview_mesh = None
            self.preview_pos = world_pt.copy()
            self.prompt = f"CIRCLE: Center point ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            dz = float(world_pt[2] - self.center[2])
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            self.radius = max(0.5, r)
            circ_mesh = create_circle_mesh(self.radius, normal=(0.0, 0.0, 1.0))
            radial_line = create_line_mesh(np.zeros(3, dtype=np.float32), world_pt - self.center)
            combined_verts = np.vstack([circ_mesh.vertices, radial_line.vertices])
            combined_edges = np.vstack([circ_mesh.edges, radial_line.edges])
            self.preview_mesh = MeshData(vertices=combined_verts, edges=combined_edges)
            self.preview_pos = self.center.copy()
            self.prompt = f"CIRCLE: Radius = {self.radius:.2f}, Diameter = {self.radius * 2.0:.2f} (Click to commit)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.center = world_pt.copy()
            self.stage = 1
            self.prompt = "CIRCLE: Specify radius of circle:"
            return False
        elif self.stage == 1:
            dx = float(world_pt[0] - self.center[0])
            dy = float(world_pt[1] - self.center[1])
            dz = float(world_pt[2] - self.center[2])
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            if r > 0.1:
                self.radius = r
            cmd = CreateCircleCommand(self.doc, radius=self.radius, center=tuple(self.center))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            self.preview_mesh = None
            return True
        return False

    def get_preview_mesh(self):
        if self.stage == 1 and self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (0.0, 1.0, 1.0, 0.8)
        return None
