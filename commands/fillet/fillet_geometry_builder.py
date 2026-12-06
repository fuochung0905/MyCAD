# -*- coding: utf-8 -*-
"""
Fillet Geometry Builder
Clean Architecture: Pure domain geometry computation for 3D solid edge blending (AutoCAD FILLETEDGE).
"""
from __future__ import annotations
from typing import Tuple, Optional, Any
import numpy as np

from core.geometry import MeshData
from core.kernel_bridge import KernelBridge


class FilletGeometryBuilder:
    """Computes rounded fillet transitions on 3D solid edges."""

    @staticmethod
    def build_fillet_solid(brep: Any, radius: float, mesh_fallback: Optional[MeshData] = None) -> Tuple[MeshData, Any]:
        """
        Blends solid edges using OCCT BRepFilletAPI_MakeFillet or falls back to mesh.
        """
        kb = KernelBridge.get_instance()
        safe_radius = max(0.01, float(radius))
        res_mesh, res_brep = kb.fillet_solid(brep, safe_radius, mesh_fallback=mesh_fallback)
        if res_mesh is None and mesh_fallback is not None:
            res_mesh = mesh_fallback.clone()
        return res_mesh, res_brep
