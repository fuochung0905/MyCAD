# -*- coding: utf-8 -*-
"""
Revolve Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD REVOLVE.
"""

import math
import numpy as np
from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .revolve_command import RevolveCommand

class RevolveJig(CADJig):
    """
    AutoCAD REVOLVE Interactive Jig:
    Takes 2D profile and dynamically drags revolution angle around axis (X, Y, or Z).
    Enter or click commits RevolveCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, source_id: int, axis_name: str = "Z"):
        super().__init__(doc, cmd_mgr)
        self.source_id = source_id
        self.src_obj = doc.get_object(source_id)
        self.angle_deg = 360.0
        self.axis_name = axis_name.upper()
        self.base_pt = self.src_obj.position.copy() if self.src_obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"REVOLVE ({self.src_obj.name if self.src_obj else ''}): Specify angle of revolution <360>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        dx = float(world_pt[0] - self.base_pt[0])
        dy = float(world_pt[1] - self.base_pt[1])
        angle = math.degrees(math.atan2(dy, dx))
        if angle < 0:
            angle += 360.0
        self.angle_deg = max(10.0, min(360.0, angle))
        self.prompt = f"REVOLVE: Angle = {self.angle_deg:.1f}° (Click or Enter to commit)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        axis_map = {
            "X": (1.0, 0.0, 0.0),
            "Y": (0.0, 1.0, 0.0),
            "Z": (0.0, 0.0, 1.0)
        }
        axis = axis_map.get(self.axis_name, (0.0, 0.0, 1.0))
        cmd = RevolveCommand(self.doc, self.source_id, self.angle_deg, axis)
        success = self.cmd_mgr.execute(cmd)
        self.is_active = False
        return success

    def get_preview_mesh(self):
        return None
