# -*- coding: utf-8 -*-
"""
Box Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD BOX.
"""

from typing import Tuple, Optional, Any
from core.geometry import MeshData, create_box_mesh
from core.kernel_bridge import KernelBridge

class BoxGeometryBuilder:
    """Computes 3D B-Rep and mesh for Box primitives."""

    @classmethod
    def build(cls, dx: float, dy: float, dz: float,
              pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Optional[Any]]:
        w = max(0.01, float(dx))
        d = max(0.01, float(dy))
        h = max(0.01, float(dz))
        kb = KernelBridge.get_instance()
        return kb.create_box(w, d, h, pos=pos)
