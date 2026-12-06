# -*- coding: utf-8 -*-
"""
Line Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD LINE.
"""

from typing import Optional
import math
import numpy as np

from core.jig import CADJig
from core.geometry import MeshData, create_line_mesh
from core.document import CADDocument
from commands.command_manager import CommandManager
from .line_command import CreateLineCommand

class LineJig(CADJig):
    """
    AutoCAD LINE Interactive Jig:
    Stage 0: Pick start point (or snap to 3D vertex / OSNAP).
    Stage 1: Drag cursor -> real-time rubber-band line preview with length and angle readout.
    Click -> creates CADObject Line, sets start point = current point, and continues chain drawing!
    Right-click, Enter, or Escape finishes the command.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.stage = 0
        self.start_pt: Optional[np.ndarray] = None
        self.current_pt: Optional[np.ndarray] = None
        self.chain_count = 0
        self.preview_mesh: Optional[MeshData] = None
        self.preview_pos = np.zeros(3, dtype=np.float32)
        self.prompt = "LINE: Specify first point (click on grid or 3D geometry):"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 0:
            self.prompt = f"LINE: First point ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
            self.preview_mesh = None
        elif self.stage == 1:
            self.current_pt = world_pt.copy()
            dx = float(world_pt[0] - self.start_pt[0])
            dy = float(world_pt[1] - self.start_pt[1])
            dz = float(world_pt[2] - self.start_pt[2])
            length = math.sqrt(dx * dx + dy * dy + dz * dz)
            angle = math.degrees(math.atan2(dy, dx)) % 360.0
            self.preview_mesh = create_line_mesh(self.start_pt, world_pt)
            self.preview_pos = np.zeros(3, dtype=np.float32)
            self.prompt = f"LINE: Length = {length:.2f}, Angle = {angle:.1f}° (Click next point, Enter to finish)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.start_pt = world_pt.copy()
            self.stage = 1
            self.prompt = "LINE: Specify next point:"
            return False
        elif self.stage == 1:
            dx = float(world_pt[0] - self.start_pt[0])
            dy = float(world_pt[1] - self.start_pt[1])
            dz = float(world_pt[2] - self.start_pt[2])
            if math.sqrt(dx * dx + dy * dy + dz * dz) < 1e-3:
                return False

            cmd = CreateLineCommand(self.doc, tuple(self.start_pt), tuple(world_pt))
            self.cmd_mgr.execute(cmd)
            self.chain_count += 1
            self.start_pt = world_pt.copy()
            self.preview_mesh = None
            self.prompt = f"LINE: Segment {self.chain_count} added. Specify next point (or Enter/Esc to finish):"
            return False
        return False

    def on_enter(self) -> bool:
        self.is_active = False
        self.preview_mesh = None
        return True

    def get_preview_mesh(self):
        if self.stage == 1 and self.preview_mesh is not None:
            return self.preview_mesh, self.preview_pos, (1.0, 1.0, 0.0, 0.8)
        return None
