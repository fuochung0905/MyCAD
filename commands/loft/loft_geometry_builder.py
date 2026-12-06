# -*- coding: utf-8 -*-
"""
Loft Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD LOFT operation.
"""

from typing import Tuple, Optional, Any, List
import numpy as np

from core.geometry import MeshData, create_cylinder_mesh
from core.kernel_bridge import KernelBridge, ensure_occt_shape, occt_to_meshdata

class LoftGeometryBuilder:
    """
    Computes 3D B-Rep loft solid/surface passing smoothly
    through a sequence of 2 or more cross-section curves.
    """

    @classmethod
    def build(cls, section_objs: List[Any], is_solid: bool = True) -> Tuple[MeshData, Optional[Any]]:
        if not section_objs or len(section_objs) < 2:
            return create_cylinder_mesh(10.0, 30.0), None

        kb = KernelBridge.get_instance()
        if kb.has_occt:
            try:
                from core.occt_api import OcctEngine
                shapes = [ensure_occt_shape(s) for s in section_objs]
                shapes = [s for s in shapes if s is not None]
                if len(shapes) >= 2:
                    res = OcctEngine.loft_profiles(shapes, is_solid=is_solid)
                    if res is not None:
                        mesh = occt_to_meshdata(res, deflection=0.4)
                        if mesh is not None and len(mesh.vertices) > 0:
                            return mesh, res
            except BaseException as e:
                print(f"[LoftGeometryBuilder] OCCT loft exception: {e}")

        # Secondary usd_brep
        if kb.has_usd_brep:
            try:
                mesh, brep = kb.loft_profiles(section_objs)
                if mesh is not None:
                    return mesh, brep
            except Exception as e:
                print(f"[LoftGeometryBuilder] usd_brep loft exception: {e}")

        return create_cylinder_mesh(10.0, 30.0), None
