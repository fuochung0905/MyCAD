# -*- coding: utf-8 -*-
"""
Circle Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD CIRCLE.
"""

from typing import Tuple, Dict, Any, Optional
import math
import numpy as np
from core.geometry import MeshData, create_circle_mesh

class CircleGeometryBuilder:
    """Computes geometry and spatial attributes for 2D Circles."""

    @classmethod
    def build(cls, radius: float, normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
              custom_mesh: Optional[MeshData] = None) -> Tuple[MeshData, Dict[str, Any]]:
        r = max(0.01, float(radius))
        mesh = custom_mesh or create_circle_mesh(r, normal=normal)
        circ = float(2.0 * math.pi * r)
        area = float(math.pi * (r ** 2))
        params = {
            "radius": r,
            "diameter": r * 2.0,
            "circumference": circ,
            "area": area,
            "normal": tuple(float(x) for x in normal)
        }
        return mesh, params
