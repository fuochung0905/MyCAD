# -*- coding: utf-8 -*-
"""
Line Command
Clean Architecture: Command executor for AutoCAD LINE.
"""

from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .line_geometry_builder import LineGeometryBuilder

class CreateLineCommand(CADCommand):
    """AutoCAD LINE Command: Generates a 2D/3D Line entity between Start and End points."""

    def __init__(self, doc: CADDocument,
                 start: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 end: tuple[float, float, float] = (100.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, "Create Line")
        self.p1 = np.array(start, dtype=np.float32)
        self.p2 = np.array(end, dtype=np.float32)
        self.custom_name = name
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh, params = LineGeometryBuilder.build(self.p1, self.p2)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "line"]) + 1
            name = self.custom_name or f"Line_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Line",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters=params
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
