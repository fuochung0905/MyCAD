# -*- coding: utf-8 -*-
"""
Line Geometry Builder
Clean Architecture: Pure geometric calculation for AutoCAD LINE.
"""

from typing import Tuple, Dict, Any
import numpy as np
from core.geometry import MeshData, create_line_mesh

class LineGeometryBuilder:
    """Computes geometry and spatial attributes for 2D/3D Line segments."""

    @classmethod
    def build(cls, p1: tuple[float, float, float] | np.ndarray,
              p2: tuple[float, float, float] | np.ndarray) -> Tuple[MeshData, Dict[str, Any]]:
        pt1 = np.array(p1, dtype=np.float32)
        pt2 = np.array(p2, dtype=np.float32)
        mesh = create_line_mesh(pt1, pt2)
        dx = float(pt2[0] - pt1[0])
        dy = float(pt2[1] - pt1[1])
        dz = float(pt2[2] - pt1[2])
        length = float(np.linalg.norm([dx, dy, dz]))
        angle_deg = float(np.degrees(np.arctan2(dy, dx))) % 360.0
        params = {
            "start": (float(pt1[0]), float(pt1[1]), float(pt1[2])),
            "end": (float(pt2[0]), float(pt2[1]), float(pt2[2])),
            "delta_x": dx, "delta_y": dy, "delta_z": dz,
            "length": length, "angle": angle_deg
        }
        return mesh, params
