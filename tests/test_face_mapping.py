import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test perspective mapped text on all 6 faces
"""
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

s = 22.0
FACES_DEF = [
    # name, normal, [Top-Left, Top-Right, Bottom-Right, Bottom-Left] in 3D
    ("TOP", (0, 1, 0), [(-s, s, -s), (s, s, -s), (s, s, s), (-s, s, s)]),
    ("BOTTOM", (0, -1, 0), [(-s, -s, s), (s, -s, s), (s, -s, -s), (-s, -s, -s)]),
    ("FRONT", (0, 0, 1), [(-s, s, s), (s, s, s), (s, -s, s), (-s, -s, s)]),
    ("BACK", (0, 0, -1), [(s, s, -s), (-s, s, -s), (-s, -s, -s), (s, -s, -s)]),
    ("RIGHT", (1, 0, 0), [(s, s, s), (s, s, -s), (s, -s, -s), (s, -s, s)]),
    ("LEFT", (-1, 0, 0), [(-s, s, -s), (-s, s, s), (-s, -s, s), (-s, -s, -s)]),
]

def test_projection(az, el):
    rad_az = math.radians(az)
    rad_el = math.radians(el)
    vfwd = np.array([-math.cos(rad_el) * math.sin(rad_az), -math.sin(rad_el), -math.cos(rad_el) * math.cos(rad_az)], dtype=np.float32)
    vright = np.array([math.cos(rad_az), 0.0, -math.sin(rad_az)], dtype=np.float32)
    vup = np.cross(vright, vfwd)
    vup /= np.linalg.norm(vup)

    cx, cy = 100.0, 100.0
    ref_quad = QtGui.QPolygonF([
        QtCore.QPointF(-50, -50),
        QtCore.QPointF(50, -50),
        QtCore.QPointF(50, 50),
        QtCore.QPointF(-50, 50)
    ])

    for name, norm, quad3d in FACES_DEF:
        n = np.array(norm, dtype=np.float32)
        dot = np.dot(n, -vfwd)
        if dot > 0.05:
            screen_pts = []
            for v in quad3d:
                vp = np.array(v, dtype=np.float32)
                xc = np.dot(vp, vright)
                yc = np.dot(vp, vup)
                screen_pts.append(QtCore.QPointF(cx + xc, cy - yc))
            target_poly = QtGui.QPolygonF(screen_pts)
            xform = QtGui.QTransform.quadToQuad(ref_quad, target_poly)
            assert xform is not None, f"Failed xform for {name}"
            print(f"Face {name} mapped successfully at az={az}, el={el}")

test_projection(35.0, 25.0)
test_projection(0.0, 90.0)
print("All face mappings valid!")
