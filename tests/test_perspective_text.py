import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Visual inspection test of perspective-mapped text on ViewCube
"""
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

s = 22.0
FACES_DEF = [
    ("TOP", (0, 1, 0), [(-s, s, -s), (s, s, -s), (s, s, s), (-s, s, s)]),
    ("BOTTOM", (0, -1, 0), [(-s, -s, s), (s, -s, s), (s, -s, -s), (-s, -s, -s)]),
    ("FRONT", (0, 0, 1), [(-s, s, s), (s, s, s), (s, -s, s), (-s, -s, s)]),
    ("BACK", (0, 0, -1), [(s, s, -s), (-s, s, -s), (-s, -s, -s), (s, -s, -s)]),
    ("RIGHT", (1, 0, 0), [(s, s, s), (s, s, -s), (s, -s, -s), (s, -s, s)]),
    ("LEFT", (-1, 0, 0), [(-s, s, -s), (-s, s, s), (-s, -s, s), (-s, -s, -s)]),
]

img = QtGui.QImage(200, 200, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
img.fill(QtGui.QColor(30, 32, 35))
p = QtGui.QPainter(img)
p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)
p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)

az = 35.0
el = 25.0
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

# Sort visible faces by depth
vis = []
for name, norm, quad3d in FACES_DEF:
    n = np.array(norm, dtype=np.float32)
    dot = np.dot(n, -vfwd)
    if dot > 0.02:
        screen_pts = []
        depth = 0.0
        for v in quad3d:
            vp = np.array(v, dtype=np.float32)
            xc = np.dot(vp, vright)
            yc = np.dot(vp, vup)
            zc = -np.dot(vp, vfwd)
            screen_pts.append(QtCore.QPointF(cx + xc, cy - yc))
            depth += zc
        vis.append((name, dot, depth / 4.0, screen_pts, n))

vis.sort(key=lambda x: x[2])

for name, dot, depth, pts, n in vis:
    poly = QtGui.QPolygonF(pts)
    p.save()
    # Draw face polygon
    p.setBrush(QtGui.QBrush(QtGui.QColor(200, 205, 210)))
    p.setPen(QtGui.QPen(QtGui.QColor(90, 100, 110), 1.2))
    p.drawPolygon(poly)

    # Apply perspective transformation to map text cleanly onto the 3D face!
    xform = QtGui.QTransform.quadToQuad(ref_quad, poly)
    p.setTransform(xform, False)

    # Draw crisp bold text
    font = QtGui.QFont("Segoe UI", 21, QtGui.QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(QtGui.QColor(40, 45, 52))
    p.drawText(QtCore.QRectF(-50, -50, 100, 100), QtCore.Qt.AlignmentFlag.AlignCenter, name)
    p.restore()

p.end()
out_test = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/test_mapped_text.png"
img.save(out_test)
print(f"Saved test image to {out_test}")
