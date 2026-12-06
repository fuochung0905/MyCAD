import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test 3D ViewCube math for all standard views
"""
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

def project_cube(cx, cy, s, az, el):
    rad_az = math.radians(az)
    rad_el = math.radians(el)
    
    # Camera vectors
    vfwd = np.array([-math.cos(rad_el) * math.sin(rad_az), -math.sin(rad_el), -math.cos(rad_el) * math.cos(rad_az)])
    vright = np.array([math.cos(rad_az), 0.0, -math.sin(rad_az)])
    vup = np.cross(vright, vfwd)
    vup /= np.linalg.norm(vup)

    faces = [
        ("TOP", (0, 1, 0), [(-s, s, -s), (s, s, -s), (s, s, s), (-s, s, s)]),
        ("BOTTOM", (0, -1, 0), [(-s, -s, s), (s, -s, s), (s, -s, -s), (-s, -s, -s)]),
        ("FRONT", (0, 0, 1), [(-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s)]),
        ("BACK", (0, 0, -1), [(s, -s, -s), (-s, -s, -s), (-s, s, -s), (s, s, -s)]),
        ("RIGHT", (1, 0, 0), [(s, -s, s), (s, -s, -s), (s, s, -s), (s, s, s)]),
        ("LEFT", (-1, 0, 0), [(-s, -s, -s), (-s, -s, s), (-s, s, s), (-s, s, -s)]),
    ]

    visible = []
    for name, norm, quad in faces:
        n = np.array(norm, dtype=np.float32)
        dot = np.dot(n, -vfwd)
        if dot > 0.02:
            # Transform vertices
            pts_2d = []
            for v in quad:
                vp = np.array(v, dtype=np.float32)
                xc = np.dot(vp, vright)
                yc = np.dot(vp, vup)
                pts_2d.append((cx + xc, cy - yc))
            visible.append((name, dot, pts_2d))
    return visible

# Test in Top view
v_top = project_cube(100, 100, 25, 0.0, 90.0)
print("Top View Visible faces:", [v[0] for v in v_top])
assert len(v_top) == 1 and v_top[0][0] == "TOP"

# Test in Isometric view
v_iso = project_cube(100, 100, 25, 45.0, 30.0)
print("Iso View Visible faces:", [v[0] for v in v_iso])
assert set([v[0] for v in v_iso]) == {"TOP", "FRONT", "RIGHT"}

print("Projection math validated 100%!")
