# -*- coding: utf-8 -*-
"""
Fillet Interaction
Clean Architecture: Presentation/Viewport interaction layer for AutoCAD FILLETEDGE.
"""
from __future__ import annotations
from typing import Optional
import numpy as np

from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .fillet_command import FilletEdgeCommand


class FilletEdgeJig(CADJig):
    """
    AutoCAD FILLETEDGE Interactive Jig:
    Specifies fillet radius R with real-time prompt and commits FilletEdgeCommand.
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, obj_id: int):
        super().__init__(doc, cmd_mgr)
        self.obj_id = obj_id
        self.obj = doc.get_object(obj_id)
        self.radius = 2.0
        self.base_pt = self.obj.position.copy() if self.obj else np.zeros(3, dtype=np.float32)
        self.prompt = f"FILLETEDGE ({self.obj.name if self.obj else ''}): Specify fillet radius <{self.radius:.1f}>:"

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        dist = float(np.linalg.norm(world_pt[:2] - self.base_pt[:2]))
        if dist > 0.1:
            self.radius = min(20.0, max(0.5, dist))
            self.prompt = f"FILLETEDGE: Specify fillet radius [Radius: {self.radius:.2f}]:"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        return self.on_enter()

    def on_enter(self) -> bool:
        cmd = FilletEdgeCommand(self.doc, self.obj_id, radius=self.radius)
        success = self.cmd_mgr.execute(cmd)
        self.is_active = False
        if self.viewport:
            self.viewport.update()
        return success

    def get_preview_mesh(self):
        return None
