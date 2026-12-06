# -*- coding: utf-8 -*-
from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .sphere_geometry_builder import SphereGeometryBuilder

class CreateSphereCommand(CADCommand):
    def __init__(self, doc: CADDocument, radius: float,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Sphere (R={radius:g})")
        self.radius = float(radius)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh, brep = SphereGeometryBuilder.build(self.radius)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Sphere"]) + 1
            name = self.custom_name or f"Sphere_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Sphere",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"radius": self.radius}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
