# -*- coding: utf-8 -*-
"""
Move Command
Clean Architecture: Application transaction command for translating objects in 3D WCS.
"""
from __future__ import annotations
import numpy as np
from typing import Optional

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject


class MoveCommand(CADCommand):
    """AutoCAD MOVE Command: Translates an object by delta vector."""

    def __init__(self, doc: CADDocument, obj_id: int, dx: float, dy: float, dz: float):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Move {name} by ({dx:g}, {dy:g}, {dz:g})")
        self.obj_id = obj_id
        self.delta = np.array([dx, dy, dz], dtype=np.float32)

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False
        obj.position += self.delta
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj:
            obj.position -= self.delta
            self.doc.notify_doc_changed()


# Backward compatibility alias
TranslateCommand = MoveCommand
