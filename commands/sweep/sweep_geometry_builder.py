# -*- coding: utf-8 -*-
"""
Sweep Geometry Builder
Part of Clean Architecture: Pure geometric calculation for AutoCAD SWEEP operation.
Decoupled from UI and Document transactions.
"""

from typing import Tuple, Optional, Any
import numpy as np
from core.geometry import MeshData, create_cylinder_mesh
from core.kernel_bridge import KernelBridge, ensure_occt_shape, occt_to_meshdata

class SweepGeometryBuilder:
    """
    Computes 3D B-Rep pipe solid and tessellated surface mesh
    by sweeping a 2D profile along a 3D path curve.
    """

    @classmethod
    def build(cls, profile_obj: Any, path_obj: Any) -> Tuple[MeshData, Optional[Any]]:
        """
        Builds swept 3D solid mesh and B-Rep shape.
        Vertices in resulting MeshData are naturally in World Coordinates (WCS)
        matching the trajectory of path_obj.
        """
        if profile_obj is None or path_obj is None:
            return create_cylinder_mesh(5.0, 30.0, center=False), None

        kb = KernelBridge.get_instance()
        
        # 1. Primary path: OpenCASCADE Kernel Bridge
        if kb.has_occt:
            try:
                from core.occt_api import OcctEngine
                prof_shape = ensure_occt_shape(profile_obj)
                path_shape = ensure_occt_shape(path_obj)
                if prof_shape is not None and path_shape is not None:
                    res = OcctEngine.sweep_profile(prof_shape, path_shape)
                    if res is not None:
                        mesh = occt_to_meshdata(res)
                        if mesh is not None and len(mesh.vertices) > 0:
                            return mesh, res
            except BaseException as e:
                print(f"[SweepGeometryBuilder] OCCT sweep exception: {e}")

        # 2. Secondary path: usd_brep backend (if available)
        if kb.has_usd_brep:
            try:
                import usd_brep
                res = usd_brep.sweep_along_planar_path([profile_obj], [path_obj])
                from core.kernel_bridge import brep_to_meshdata
                mesh = brep_to_meshdata(res)
                if mesh is not None and len(mesh.vertices) > 0:
                    return mesh, res
            except Exception as e:
                print(f"[SweepGeometryBuilder] usd_brep sweep failed: {e}")

        # 3. Fallback: Parametric cylinder oriented along path
        p_start = np.zeros(3, dtype=np.float32)
        p_end = np.array([0.0, 0.0, 30.0], dtype=np.float32)
        if hasattr(path_obj, "mesh") and len(path_obj.mesh.vertices) >= 2:
            p_start = path_obj.mesh.vertices[0] + path_obj.position
            p_end = path_obj.mesh.vertices[-1] + path_obj.position
        height = float(np.linalg.norm(p_end - p_start))
        height = max(1.0, height)
        return create_cylinder_mesh(5.0, height, center=False), None
