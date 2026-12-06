# -*- coding: utf-8 -*-
"""
AutoCAD Color Index (ACI 0..256) <-> RGBA (0..1) conversion utilities.
"""

from __future__ import annotations
from typing import Tuple

# Standard AutoCAD ACI 1..9
_ACI_STANDARD: dict[int, Tuple[int, int, int]] = {
    1: (255, 0, 0),       # Red
    2: (255, 255, 0),     # Yellow
    3: (0, 255, 0),       # Green
    4: (0, 255, 255),     # Cyan
    5: (0, 0, 255),       # Blue
    6: (255, 0, 255),     # Magenta
    7: (255, 255, 255),   # White/Black
    8: (128, 128, 128),   # Dark Gray
    9: (192, 192, 192),   # Light Gray
}

# Grayscale ACI 250..255
_ACI_GRAYSCALE: dict[int, Tuple[int, int, int]] = {
    250: (51, 51, 51),
    251: (91, 91, 91),
    252: (132, 132, 132),
    253: (173, 173, 173),
    254: (214, 214, 214),
    255: (255, 255, 255),
}


def aci_to_rgb255(aci: int) -> Tuple[int, int, int]:
    """Converts an AutoCAD Color Index (0..256) to (R, G, B) in 0..255."""
    if aci in _ACI_STANDARD:
        return _ACI_STANDARD[aci]
    if aci in _ACI_GRAYSCALE:
        return _ACI_GRAYSCALE[aci]
    if aci <= 0 or aci >= 256:
        return (255, 255, 255)

    # ACI 10..249: 24 hue families x 5 lightness x 2 saturation
    idx = aci - 10
    hue_idx = idx // 10          # 0..23
    rem = idx % 10               # 0..9
    sat_idx = rem % 2            # 0 = full, 1 = half
    lum_idx = rem // 2           # 0..4 (brightest to darkest)

    hue = (hue_idx / 24.0) * 360.0
    lum_table = [0.50, 0.70, 0.40, 0.30, 0.20]
    lightness = lum_table[lum_idx]
    saturation = 1.0 if sat_idx == 0 else 0.5

    # HSL to RGB
    c = (1.0 - abs(2.0 * lightness - 1.0)) * saturation
    x = c * (1.0 - abs((hue / 60.0) % 2.0 - 1.0))
    m = lightness - c / 2.0

    if hue < 60:
        r1, g1, b1 = c, x, 0.0
    elif hue < 120:
        r1, g1, b1 = x, c, 0.0
    elif hue < 180:
        r1, g1, b1 = 0.0, c, x
    elif hue < 240:
        r1, g1, b1 = 0.0, x, c
    elif hue < 300:
        r1, g1, b1 = x, 0.0, c
    else:
        r1, g1, b1 = c, 0.0, x

    return (
        int(round((r1 + m) * 255)),
        int(round((g1 + m) * 255)),
        int(round((b1 + m) * 255)),
    )


def aci_to_rgba(aci: int, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    """Converts an AutoCAD Color Index (0..256) to normalized RGBA (0..1)."""
    r, g, b = aci_to_rgb255(aci)
    return (r / 255.0, g / 255.0, b / 255.0, float(alpha))


def rgba_to_aci(rgba: Tuple[float, float, float, float]) -> int:
    """Finds the closest standard AutoCAD Color Index (1..9) for an RGBA tuple."""
    r = int(round(rgba[0] * 255))
    g = int(round(rgba[1] * 255))
    b = int(round(rgba[2] * 255))
    best_aci = 7
    best_dist = 10**9
    for aci, (sr, sg, sb) in _ACI_STANDARD.items():
        d = (r - sr) ** 2 + (g - sg) ** 2 + (b - sb) ** 2
        if d < best_dist:
            best_dist = d
            best_aci = aci
    return best_aci
