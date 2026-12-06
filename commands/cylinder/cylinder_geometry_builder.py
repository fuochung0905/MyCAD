# -*- coding: utf-8 -*-
"""
Cylinder Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD CYLINDER.
"""

from typing import Tuple, Optional, Any
from core.geometry import MeshData
from core.kernel_bridge import KernelBridge

class CylinderGeometryBuilder:
    """Computes 3D B-Rep and mesh for Cylinder primitives."""

    @classmethod
    def build(cls, radius: float, height: float,
              pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Optional[Any]]:
        r = max(0.01, float(radius))
        h = max(0.01, float(height))
        kb = KernelBridge.get_instance()
        return kb.create_cylinder(r, h, pos=pos)
