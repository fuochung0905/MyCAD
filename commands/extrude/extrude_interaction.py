# -*- coding: utf-8 -*-
"""
Extrude Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD EXTRUDE.
"""

import math
import numpy as np
from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .extrude_command import ExtrudeCommand
from core.geometry import create_box_mesh, create_cylinder_mesh

class ExtrudeJig(CADJig):
    """
    AutoCAD EXTRUDE Interactive Jig:
    Takes source 2D profile / curve and dynamically drags extrusion height along Z / normal.
    Click or Enter commits ExtrudeCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, source_id: int):
        super().__init__(doc, cmd_mgr)
        self.source_id = source_id
        self.src_obj = doc.get_object(source_id)
        self.height = 20.0
        self.is_vertical_drag = True
        self.base_pt = self.src_obj.position.copy() if self.src_obj else np.zeros(3, dtype=np.float32)
        self.preview_mesh = None
        self.preview_pos = self.base_pt.copy()
        self.prompt = f"EXTRUDE ({self.src_obj.name if self.src_obj else ''}): Specify height of extrusion:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        vert_h = float(world_pt[2] - self.base_pt[2])
        if abs(vert_h) < 0.2:
            vert_h = 0.2 if vert_h >= 0 else -0.2
        self.height = vert_h

        k_lower = self.src_obj.kind.lower() if self.src_obj else "box"
        if k_lower == "circle":
            r = float(self.src_obj.parameters.get("radius", 10.0))
            self.preview_mesh = create_cylinder_mesh(r, abs(self.height), center=False)
        elif k_lower in ("rectangle", "rectang"):
            dx = float(self.src_obj.parameters.get("dx", 20.0))
            dy = float(self.src_obj.parameters.get("dy", 20.0))
            self.preview_mesh = create_box_mesh(dx, dy, abs(self.height), center=False)
        else:
            self.preview_mesh = create_cylinder_mesh(10.0, abs(self.height), center=False)

        if self.height < 0:
            self.preview_pos = self.base_pt + np.array([0.0, 0.0, self.height], dtype=np.float32)
        else:
            self.preview_pos = self.base_pt.copy()

        self.prompt = f"EXTRUDE: Height = {self.height:.2f} (Click or Enter to create solid)"

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        cmd = ExtrudeCommand(self.doc, self.source_id, self.height)
        success = self.cmd_mgr.execute(cmd)
        self.is_active = False
        return success

    def get_preview_mesh(self):
        if self.preview_mesh:
            return self.preview_mesh, self.preview_pos, (0.2, 0.7, 1.0, 0.45)
        return None
