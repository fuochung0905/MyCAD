# -*- coding: utf-8 -*-
"""
Fillet Command
Clean Architecture: Application transaction command for AutoCAD FILLETEDGE.
"""
from __future__ import annotations
from typing import Optional, Any
import numpy as np

from commands.base_command import CADCommand
from core.geometry import MeshData
from core.document import CADDocument, CADObject
from .fillet_geometry_builder import FilletGeometryBuilder


class FilletEdgeCommand(CADCommand):
    """AutoCAD FILLETEDGE Command: Rounds the edges of a 3D solid with radius R."""

    def __init__(self, doc: CADDocument, obj_id: int, radius: float = 2.0):
        super().__init__(doc, f"Fillet Edge (R={radius:g})")
        self.obj_id = obj_id
        self.radius = float(radius)
        self.old_mesh: Optional[MeshData] = None
        self.old_brep: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep

        res_mesh, res_brep = FilletGeometryBuilder.build_fillet_solid(
            obj.brep, self.radius, mesh_fallback=obj.mesh
        )
        if res_mesh is not None:
            obj.mesh = res_mesh
        if res_brep is not None:
            obj.brep = res_brep
        obj.parameters["fillet_radius"] = self.radius
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            self.doc.notify_doc_changed()
