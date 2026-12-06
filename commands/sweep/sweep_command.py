# -*- coding: utf-8 -*-
"""
Sweep Command
Part of Clean Architecture: Command Executor handling Document transactions,
Undo/Redo, and object lifecycle for AutoCAD SWEEP.
"""

from typing import Optional, Any
import numpy as np

from commands.base_command import CADCommand
from core.document import CADDocument, CADObject
from .sweep_geometry_builder import SweepGeometryBuilder

class SweepCommand(CADCommand):
    """AutoCAD SWEEP Command: Sweeps a 2D profile along a 3D path curve."""

    def __init__(self, doc: CADDocument, profile_id: int, path_id: int):
        super().__init__(doc, "Sweep Profile along Path")
        self.profile_id = profile_id
        self.path_id = path_id
        self.created_obj: Optional[CADObject] = None

    def execute(self) -> bool:
        # Resolve objects from IDs or instance references
        prof = self.profile_id if hasattr(self.profile_id, "mesh") else self.doc.get_object(self.profile_id)
        path = self.path_id if hasattr(self.path_id, "mesh") else self.doc.get_object(self.path_id)

        # Fallback 1: Resolve from currently selected objects if any ID was missing
        if not prof or not path:
            selected = self.doc.get_selected_objects()
            if len(selected) >= 2:
                prof = prof or selected[0]
                path = path or selected[1]
            elif len(selected) == 1:
                if not prof:
                    prof = selected[0]
                elif not path and selected[0].obj_id != prof.obj_id:
                    path = selected[0]

        # Fallback 2: Resolve from available curve objects in document
        if not prof or not path:
            all_objs = self.doc.get_all_objects()
            curves = [o for o in all_objs if getattr(o, "kind", "").lower() in ("circle", "arc", "line", "polyline", "spline", "ellipse")]
            if not prof and len(curves) > 0:
                prof = curves[0]
            if not path:
                remain = [c for c in curves if prof is None or c.obj_id != prof.obj_id]
                if remain:
                    path = remain[0]

        if not prof or not path:
            print(f"[SweepCommand] Error: Missing profile ({prof}) or path ({path})")
            return False

        # Smart AutoCAD profile/path resolution:
        # If profile is an open guide curve (Line, Polyline) and path is a closed profile (Circle, Ellipse),
        # automatically swap them so SWEEP creates the intended 3D solid tube instead of a non-manifold surface of revolution.
        prof_k = getattr(prof, "kind", "").lower()
        path_k = getattr(path, "kind", "").lower()
        if prof_k in ("line", "polyline", "3dpolyline") and path_k in ("circle", "ellipse"):
            prof, path = path, prof

        if self.created_obj is None:
            # Delegate geometric computation to SweepGeometryBuilder
            mesh, brep = SweepGeometryBuilder.build(prof, path)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Solid"]) + 1
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (0.2, 0.8, 0.9, 1.0)

            # NOTE: OCCT B-Rep pipe vertices are in World Coordinates along the path.
            # Setting position = (0,0,0) ensures exact path placement with zero double-offset!
            self.created_obj = CADObject(
                obj_id=0,
                name=f"Sweep_{count}",
                kind="Solid",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"operation": "SWEEP", "profile_id": getattr(prof, "obj_id", 0), "path_id": getattr(path, "obj_id", 0)}
            )

        self.doc.add_object(self.created_obj)
        self.doc.select_object(self.created_obj.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
            self.doc.notify_doc_changed()
