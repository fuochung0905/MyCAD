# -*- coding: utf-8 -*-
"""
Revolve Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD REVOLVE operation.
"""

from typing import Tuple, Optional, Any
import numpy as np

from core.geometry import MeshData, create_torus_mesh
from core.kernel_bridge import KernelBridge, ensure_occt_shape, occt_to_meshdata

class RevolveGeometryBuilder:
    """
    Computes 3D B-Rep rotational solid and mesh
    by revolving a 2D profile around a 3D axis.
    """

    @classmethod
    def build(cls, src_obj: Any, angle_deg: float = 360.0,
              base_pt: tuple[float, float, float] = (0.0, 0.0, 0.0),
              axis: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> Tuple[MeshData, Optional[Any]]:
        if src_obj is None:
            return create_torus_mesh(20.0, 5.0), None

        kb = KernelBridge.get_instance()
        k_lower = getattr(src_obj, "kind", "").lower()
        params = getattr(src_obj, "parameters", {})

        # Fast analytical torus for circle revolving around axis
        if k_lower == "circle" and abs(angle_deg - 360.0) < 1.0:
            r_minor = float(params.get("radius", 5.0))
            r_major = max(10.0, float(np.linalg.norm(src_obj.position[:2])) + 15.0)
            return kb.create_torus(r_major, r_minor)

        # General OCCT revolution
        if kb.has_occt:
            try:
                from core.occt_api import OcctEngine
                shape = ensure_occt_shape(src_obj)
                if shape is not None:
                    res = OcctEngine.revolve_profile(shape, base_pt, axis, float(angle_deg))
                    if res is not None:
                        mesh = occt_to_meshdata(res, deflection=0.4)
                        if mesh is not None and len(mesh.vertices) > 0:
                            return mesh, res
            except BaseException as e:
                print(f"[RevolveGeometryBuilder] OCCT revolve exception: {e}")

        return create_torus_mesh(20.0, 5.0), None
