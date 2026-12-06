# -*- coding: utf-8 -*-
"""
Loft Command
Clean Architecture: Command executor for AutoCAD LOFT.
"""

from typing import List, Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .loft_geometry_builder import LoftGeometryBuilder

class LoftCommand(CADCommand):
    """AutoCAD LOFT Command: Lofts a 3D solid through multiple cross sections."""

    def __init__(self, doc: CADDocument, section_ids: List[int]):
        super().__init__(doc, f"Loft {len(section_ids)} Sections")
        self.section_ids = list(section_ids)
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if len(self.section_ids) < 2:
            return False

        secs = [self.doc.get_object(sid) for sid in self.section_ids]
        secs = [s for s in secs if s is not None]
        if len(secs) < 2:
            return False

        if self.created_obj is None:
            mesh, brep = LoftGeometryBuilder.build(secs)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Solid"]) + 1
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (0.3, 0.7, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=f"Loft_{count}",
                kind="Solid",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"operation": "LOFT", "section_ids": self.section_ids}
            )

        self.doc.add_object(self.created_obj)
        self.doc.select_object(self.created_obj.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
            self.doc.notify_doc_changed()
