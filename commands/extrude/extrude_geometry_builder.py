# -*- coding: utf-8 -*-
"""
Extrude Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD EXTRUDE operation.
"""

from typing import Tuple, Optional, Any
import numpy as np

from core.geometry import MeshData, create_cylinder_mesh, create_box_mesh
from core.kernel_bridge import KernelBridge, ensure_occt_shape, occt_to_meshdata

class ExtrudeGeometryBuilder:
    """
    Computes 3D B-Rep extrusion solid and surface mesh
    by linearly projecting a 2D profile along a direction vector.
    """

    @classmethod
    def build(cls, src_obj: Any, height: float, direction: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> Tuple[MeshData, Optional[Any]]:
        if src_obj is None:
            return create_cylinder_mesh(10.0, height), None

        kb = KernelBridge.get_instance()
        k_lower = getattr(src_obj, "kind", "").lower()
        params = getattr(src_obj, "parameters", {})

        # Fast analytical generation for standard shapes
        if k_lower == "circle":
            r = float(params.get("radius", 10.0))
            return kb.create_cylinder(r, height)
        elif k_lower in ("rectangle", "rectang"):
            dx = float(params.get("dx", 20.0))
            dy = float(params.get("dy", 20.0))
            return kb.create_box(dx, dy, height)

        # General OCCT extrusion
        if kb.has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = ensure_occt_shape(src_obj)
                if shape is not None:
                    vec = (float(direction[0] * height), float(direction[1] * height), float(direction[2] * height))
                    res = OcctEngine.extrude_profile(shape, vec)
                    if res is not None:
                        mesh = occt_to_meshdata(res, deflection=0.4)
                        if mesh is not None and len(mesh.vertices) > 0:
                            return mesh, res
            except BaseException as e:
                print(f"[ExtrudeGeometryBuilder] OCCT extrude exception: {e}")

        # Fallback
        return create_cylinder_mesh(10.0, height), None
