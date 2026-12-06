# -*- coding: utf-8 -*-
"""
Union Command
Clean Architecture: Application transaction command for AutoCAD UNION.
"""
from __future__ import annotations
from typing import List, Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .boolean_geometry_builder import BooleanGeometryBuilder


class UnionCommand(CADCommand):
    """AutoCAD UNION Command: Combines two or more 3D solids into a single B-Rep solid."""

    def __init__(self, doc: CADDocument, obj_ids: List[int]):
        super().__init__(doc, "Union Solids")
        self.obj_ids = list(obj_ids)
        self.backup_objects: List[CADObject] = []
        self.result_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if len(self.obj_ids) < 2:
            return False

        objs = [self.doc.get_object(oid) for oid in self.obj_ids]
        objs = [o for o in objs if o is not None]
        if len(objs) < 2:
            return False

        self.backup_objects = [o.clone() for o in objs]
        first_id = objs[0].obj_id
        target = self.doc.get_object(first_id)
        if not target:
            return False

        curr_mesh, curr_brep = BooleanGeometryBuilder.build_union(objs)

        target.mesh = curr_mesh
        target.brep = curr_brep
        target.position = np.zeros(3, dtype=np.float32)
        target.name = f"{target.name}_Union"

        # Remove tool objects from document
        for tool in objs[1:]:
            self.doc.remove_object(tool.obj_id)

        self.doc.select_object(first_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if not self.backup_objects:
            return
        first = self.backup_objects[0]
        t = self.doc.get_object(first.obj_id)
        if t:
            t.mesh = first.mesh.clone()
            t.position = first.position.copy()
            t.brep = first.brep
            t.name = first.name
        for old in self.backup_objects[1:]:
            self.doc.add_object(old.clone())
        self.doc.notify_doc_changed()
