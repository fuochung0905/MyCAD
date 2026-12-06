# -*- coding: utf-8 -*-
from typing import Tuple, Dict, Any, Optional
import math
import numpy as np
from core.geometry import MeshData, create_arc_mesh

class ArcGeometryBuilder:
    @classmethod
    def build(cls, radius: float, start_angle: float = 0.0, end_angle: float = 180.0,
              normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
              custom_mesh: Optional[MeshData] = None) -> Tuple[MeshData, Dict[str, Any]]:
        r = max(0.01, float(radius))
        mesh = custom_mesh or create_arc_mesh(r, start_angle, end_angle, normal=normal)
        total_ang = (end_angle - start_angle) % 360.0
        arc_len = float((total_ang / 360.0) * 2.0 * math.pi * r)
        params = {
            "radius": r,
            "start_angle": float(start_angle),
            "end_angle": float(end_angle),
            "total_angle": total_ang,
            "arc_length": arc_len,
            "normal": tuple(float(x) for x in normal)
        }
        return mesh, params
