# -*- coding: utf-8 -*-
"""
Box Command
Clean Architecture: Command executor for AutoCAD BOX.
"""

from typing import Optional
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .box_geometry_builder import BoxGeometryBuilder

class CreateBoxCommand(CADCommand):
    """Command to generate a parametric 3D Box (AutoCAD 3DSOLID / BOX)."""

    def __init__(self, doc: CADDocument, dx: float, dy: float, dz: float,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Box ({dx:g}x{dy:g}x{dz:g})")
        self.dx = float(dx)
        self.dy = float(dy)
        self.dz = float(dz)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh, brep = BoxGeometryBuilder.build(self.dx, self.dy, self.dz)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Box"]) + 1
            name = self.custom_name or f"Box_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Box",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"dx": self.dx, "dy": self.dy, "dz": self.dz}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
