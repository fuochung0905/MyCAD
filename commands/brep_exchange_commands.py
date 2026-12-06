# -*- coding: utf-8 -*-
"""
MyCAD B-Rep Exchange Commands
Implements BREPOUT / EXPORTBREP and BREPIN / IMPORTBREP for OpenUSD B-Rep
and interoperability with OCCT/STEP.
"""

from __future__ import annotations
import os
from typing import Optional, List
import numpy as np
from .base_command import CADCommand

try:
    from ..core.document import CADObject, CADDocument
    from ..core.kernel_bridge import KernelBridge
except (ImportError, ValueError):
    from core.document import CADObject, CADDocument
    from core.kernel_bridge import KernelBridge


class ExportBrepCommand:
    """AutoCAD BREPOUT / EXPORTBREP: Exports 3D B-Rep solids to OpenUSD (.usda / .usd)."""

    @staticmethod
    def execute(doc: CADDocument, filepath: str, obj_ids: Optional[List[int]] = None) -> bool:
        kb = KernelBridge.get_instance()
        if not kb.has_usd_brep:
            return False

        if obj_ids:
            objs = [doc.get_object(oid) for oid in obj_ids]
        else:
            objs = doc.get_selected_objects() or doc.get_all_objects()

        objs = [o for o in objs if o and o.brep is not None]
        if not objs:
            # If no direct brep attribute, generate on the fly
            all_solids = [o for o in doc.get_all_objects() if o.kind.lower() in ("box", "cylinder", "sphere", "cone", "pyramid", "torus", "solid")]
            if all_solids:
                s0 = all_solids[0]
                k = s0.kind.lower()
                if k == "box":
                    _, brep = kb.create_box(s0.parameters.get("dx", 10), s0.parameters.get("dy", 10), s0.parameters.get("dz", 10))
                elif k == "cylinder":
                    _, brep = kb.create_cylinder(s0.parameters.get("radius", 5), s0.parameters.get("height", 15))
                elif k == "sphere":
                    _, brep = kb.create_sphere(s0.parameters.get("radius", 10))
                else:
                    _, brep = kb.create_box(10, 10, 10)
                return kb.export_usd_brep(brep, filepath)
            return False

        # Export the first available B-Rep
        return kb.export_usd_brep(objs[0].brep, filepath)


class ImportBrepCommand(CADCommand):
    """AutoCAD BREPIN / IMPORTBREP: Imports OpenUSD (.usda / .usd) B-Rep solids into drawing."""

    def __init__(self, doc: CADDocument, filepath: str):
        super().__init__(doc, f"Import B-Rep '{os.path.basename(filepath)}'")
        self.filepath = filepath
        self.imported_objects: list[CADObject] = []

    def execute(self) -> bool:
        if not os.path.exists(self.filepath):
            return False

        kb = KernelBridge.get_instance()
        items = kb.import_usd_brep(self.filepath)
        if not items:
            return False

        layer = getattr(self.doc, "current_layer", "0")
        layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)

        for i, (mesh, brep) in enumerate(items, 1):
            obj = CADObject(
                obj_id=0,
                name=f"Brep_Import_{i}",
                kind="Solid",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"source_file": self.filepath}
            )
            self.imported_objects.append(obj)
            self.doc.add_object(obj)

        self.doc.select_objects([o.obj_id for o in self.imported_objects])
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for o in self.imported_objects:
            self.doc.remove_object(o.obj_id)
        self.doc.notify_doc_changed()
