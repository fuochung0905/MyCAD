# -*- coding: utf-8 -*-
"""
Move Geometry Builder
Clean Architecture: Pure domain geometry logic for 3D translation & displacement vectors.
"""
from __future__ import annotations
import numpy as np
from typing import Tuple

class MoveGeometryBuilder:
    """Calculates translation deltas, axis snapping, and preview transformations."""

    @staticmethod
    def calculate_displacement(base_point: np.ndarray, current_point: np.ndarray,
                               constrain_axis: bool = False) -> Tuple[np.ndarray, float]:
        """
        Calculates 3D displacement vector and euclidean distance.
        If constrain_axis is True, locks translation to dominant X, Y, or Z axis.
        """
        p0 = np.asarray(base_point, dtype=np.float32)
        p1 = np.asarray(current_point, dtype=np.float32)
        delta = p1 - p0

        if constrain_axis:
            abs_d = np.abs(delta)
            dominant = int(np.argmax(abs_d))
            constrained = np.zeros(3, dtype=np.float32)
            constrained[dominant] = delta[dominant]
            delta = constrained

        distance = float(np.linalg.norm(delta))
        return delta, distance
