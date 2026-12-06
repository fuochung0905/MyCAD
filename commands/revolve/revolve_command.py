# -*- coding: utf-8 -*-
"""
Revolve Command
Clean Architecture: Command executor for AutoCAD REVOLVE.
"""

from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .revolve_geometry_builder import RevolveGeometryBuilder

class RevolveCommand(CADCommand):
    """AutoCAD REVOLVE Command: Revolves 2D curves around an axis by specified angle."""

    def __init__(self, doc: CADDocument, source_id: int, angle_deg: float = 360.0,
                 axis: tuple[float, float, float] = (0.0, 0.0, 1.0)):
        super().__init__(doc, f"Revolve (Angle={angle_deg:g}°)")
        self.source_id = source_id
        self.angle_deg = float(angle_deg)
        self.axis = np.array(axis, dtype=np.float32)
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        src = self.doc.get_object(self.source_id)
        if not src:
            return False

        if self.created_obj is None:
            base_pt = tuple(float(x) for x in src.position)
            axis_tuple = tuple(float(x) for x in self.axis)
            mesh, brep = RevolveGeometryBuilder.build(src, self.angle_deg, base_pt=base_pt, axis=axis_tuple)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Solid"]) + 1
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (0.2, 0.8, 0.9, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=f"Revolve_{count}",
                kind="Solid",
                mesh=mesh,
                position=src.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"operation": "REVOLVE", "source_id": self.source_id, "angle": self.angle_deg}
            )

        self.doc.add_object(self.created_obj)
        self.doc.select_object(self.created_obj.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
            self.doc.notify_doc_changed()
