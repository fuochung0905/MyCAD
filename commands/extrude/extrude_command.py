# -*- coding: utf-8 -*-
"""
Extrude Command
Clean Architecture: Command executor for AutoCAD EXTRUDE.
"""

from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .extrude_geometry_builder import ExtrudeGeometryBuilder

class ExtrudeCommand(CADCommand):
    """AutoCAD EXTRUDE Command: Extrudes 2D curves or profile along normal by height."""

    def __init__(self, doc: CADDocument, source_id: int, height: float = 20.0,
                 direction: tuple[float, float, float] = (0.0, 0.0, 1.0)):
        super().__init__(doc, f"Extrude (H={height:g})")
        self.source_id = source_id
        self.height = float(height)
        self.direction = np.array(direction, dtype=np.float32)
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        src = self.doc.get_object(self.source_id)
        if not src:
            return False

        if self.created_obj is None:
            mesh, brep = ExtrudeGeometryBuilder.build(src, self.height, tuple(self.direction))
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Solid"]) + 1
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (0.2, 0.8, 0.9, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=f"Extrude_{count}",
                kind="Solid",
                mesh=mesh,
                position=src.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"operation": "EXTRUDE", "source_id": self.source_id, "height": self.height}
            )

        self.doc.add_object(self.created_obj)
        self.doc.select_object(self.created_obj.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
            self.doc.notify_doc_changed()
