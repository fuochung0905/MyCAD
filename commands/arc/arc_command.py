# -*- coding: utf-8 -*-
from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.geometry import MeshData
from core.document import CADDocument, CADObject
from .arc_geometry_builder import ArcGeometryBuilder

class CreateArcCommand(CADCommand):
    def __init__(self, doc: CADDocument, radius: float = 25.0,
                 start_angle: float = 0.0, end_angle: float = 180.0,
                 center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 mesh: Optional[MeshData] = None,
                 name: str = ""):
        super().__init__(doc, f"Create Arc (R={radius:g})")
        self.radius = float(radius)
        self.start_angle = float(start_angle)
        self.end_angle = float(end_angle)
        self.center = np.array(center, dtype=np.float32)
        self.normal = np.array(normal, dtype=np.float32)
        self.custom_mesh = mesh
        self.custom_name = name
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh, params = ArcGeometryBuilder.build(
                self.radius, self.start_angle, self.end_angle, tuple(self.normal), self.custom_mesh
            )
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "arc"]) + 1
            name = self.custom_name or f"Arc_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Arc",
                mesh=mesh,
                position=self.center.copy(),
                color=layer_col,
                layer=layer,
                parameters=params
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
