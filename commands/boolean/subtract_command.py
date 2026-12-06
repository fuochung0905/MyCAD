# -*- coding: utf-8 -*-
"""
Subtract Command
Clean Architecture: Application transaction command for AutoCAD SUBTRACT.
"""
from __future__ import annotations
from typing import List, Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .boolean_geometry_builder import BooleanGeometryBuilder


class SubtractCommand(CADCommand):
    """AutoCAD SUBTRACT Command: Cuts tool solids from a base 3D solid."""

    def __init__(self, doc: CADDocument, base_id: int, tool_ids: List[int]):
        super().__init__(doc, "Subtract Solids")
        self.base_id = base_id
        self.tool_ids = list(tool_ids)
        self.backup_objects: List[CADObject] = []

    def execute(self) -> bool:
        base_obj = self.doc.get_object(self.base_id)
        if not base_obj or not self.tool_ids:
            return False

        tools = [self.doc.get_object(tid) for tid in self.tool_ids]
        tools = [t for t in tools if t is not None]
        if not tools:
            return False

        self.backup_objects = [base_obj.clone()] + [t.clone() for t in tools]

        curr_mesh, curr_brep = BooleanGeometryBuilder.build_subtract(base_obj, tools)

        base_obj.mesh = curr_mesh
        base_obj.brep = curr_brep
        base_obj.position = np.zeros(3, dtype=np.float32)
        base_obj.name = f"{base_obj.name}_Subtract"

        for tool in tools:
            self.doc.remove_object(tool.obj_id)

        self.doc.select_object(self.base_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if not self.backup_objects:
            return
        orig_base = self.backup_objects[0]
        base_obj = self.doc.get_object(self.base_id)
        if base_obj:
            base_obj.mesh = orig_base.mesh.clone()
            base_obj.position = orig_base.position.copy()
            base_obj.brep = orig_base.brep
            base_obj.name = orig_base.name
        for old_tool in self.backup_objects[1:]:
            self.doc.add_object(old_tool.clone())
        self.doc.notify_doc_changed()
