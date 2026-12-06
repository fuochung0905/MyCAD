# -*- coding: utf-8 -*-
"""
Cylinder Command
Clean Architecture: Command executor for AutoCAD CYLINDER.
"""

from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .cylinder_geometry_builder import CylinderGeometryBuilder

class CreateCylinderCommand(CADCommand):
    """Command to generate a parametric 3D Cylinder (AutoCAD 3DSOLID / CYLINDER)."""

    def __init__(self, doc: CADDocument, radius: float, height: float,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Cylinder (R={radius:g}, H={height:g})")
        self.radius = float(radius)
        self.height = float(height)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh, brep = CylinderGeometryBuilder.build(self.radius, self.height)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Cylinder"]) + 1
            name = self.custom_name or f"Cylinder_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Cylinder",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"radius": self.radius, "height": self.height}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
