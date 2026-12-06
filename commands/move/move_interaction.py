# -*- coding: utf-8 -*-
"""
Move Interaction
Clean Architecture: Presentation/Viewport interaction layer for AutoCAD MOVE interactive Jig.
"""
from __future__ import annotations
from typing import Optional
import numpy as np

from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .move_geometry_builder import MoveGeometryBuilder
from .move_command import MoveCommand


class MoveJig(CADJig):
    """
    AutoCAD MOVE Interactive Jig:
    Stage 0: Pick Base Point.
    Stage 1: Interactively drag to Second Point of displacement with real-time ghost preview.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.stage = 0
        self.base_pt: Optional[np.ndarray] = None
        self.obj = doc.get_object(obj_id)
        self.original_pos = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.current_pos = self.original_pos.copy()
        self.prompt = f"MOVE ({self.obj.name if self.obj else ''}): Specify base point:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.stage == 1 and self.base_pt is not None:
            delta, dist = MoveGeometryBuilder.calculate_displacement(self.base_pt, world_pt, constrain_axis=shift_held)
            self.current_pos = self.original_pos + delta
            self.prompt = f"MOVE: Specify second point [Offset: ({delta[0]:.2f}, {delta[1]:.2f}, {delta[2]:.2f}), Distance: {dist:.2f}]:"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        if self.stage == 0:
            self.base_pt = world_pt.copy()
            self.stage = 1
            self.prompt = "MOVE: Specify second point of displacement:"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()
            return False
        elif self.stage == 1:
            delta, _ = MoveGeometryBuilder.calculate_displacement(self.base_pt, world_pt)
            cmd = MoveCommand(self.doc, self.obj_id, float(delta[0]), float(delta[1]), float(delta[2]))
            self.cmd_mgr.execute(cmd)
            self.is_active = False
            if self.viewport:
                self.viewport.update()
            return True
        return False

    def get_preview_mesh(self):
        if self.obj:
            color = (1.0, 0.8, 0.1, 0.45)
            return self.obj.mesh, self.current_pos, color
        return None
