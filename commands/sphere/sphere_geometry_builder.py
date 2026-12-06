# -*- coding: utf-8 -*-
from typing import Tuple, Optional, Any
from core.geometry import MeshData
from core.kernel_bridge import KernelBridge

class SphereGeometryBuilder:
    @classmethod
    def build(cls, radius: float, pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[MeshData, Optional[Any]]:
        r = max(0.01, float(radius))
        kb = KernelBridge.get_instance()
        return kb.create_sphere(r, pos=pos)
