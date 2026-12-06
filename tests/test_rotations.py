import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

s = 22.0
rotations = [
    [(-s, -s, s), (s, -s, s), (s, -s, -s), (-s, -s, -s)],
    [(s, -s, s), (-s, -s, s), (-s, -s, -s), (s, -s, -s)],
    [(-s, -s, -s), (s, -s, -s), (s, -s, s), (-s, -s, s)],
    [(s, -s, -s), (-s, -s, -s), (-s, -s, s), (s, -s, s)],
]

img = QtGui.QImage(400, 400, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
img.fill(QtGui.QColor(30, 32, 35))
p = QtGui.QPainter(img)
p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)
p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)

az = 135.0
el = -25.0
rad_az = math.radians(az)
rad_el = math.radians(el)
vfwd = np.array([-math.cos(rad_el) * math.sin(rad_az), -math.sin(rad_el), -math.cos(rad_el) * math.cos(rad_az)], dtype=np.float32)
vright = np.array([math.cos(rad_az), 0.0, -math.sin(rad_az)], dtype=np.float32)
vup = np.cross(vright, vfwd)
vup /= np.linalg.norm(vup)

ref_quad = QtGui.QPolygonF([
    QtCore.QPointF(-50, -50), QtCore.QPointF(50, -50),
    QtCore.QPointF(50, 50), QtCore.QPointF(-50, 50)
])

centers = [(100, 100), (300, 100), (100, 300), (300, 300)]
for idx, (cx, cy) in enumerate(centers):
    quad3d = rotations[idx]
    screen_pts = []
    for v in quad3d:
        vp = np.array(v, dtype=np.float32)
        xc = np.dot(vp, vright)
        yc = np.dot(vp, vup)
        screen_pts.append(QtCore.QPointF(cx + xc, cy - yc))
    poly = QtGui.QPolygonF(screen_pts)
    p.save()
    p.setBrush(QtGui.QBrush(QtGui.QColor(200, 205, 210)))
    p.setPen(QtGui.QPen(QtGui.QColor(90, 100, 110), 1.2))
    p.drawPolygon(poly)
    xform = QtGui.QTransform.quadToQuad(ref_quad, poly)
    p.setTransform(xform, False)
    font = QtGui.QFont("Segoe UI", 20, QtGui.QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(QtGui.QColor(40, 45, 52))
    p.drawText(QtCore.QRectF(-50, -50, 100, 100), QtCore.Qt.AlignmentFlag.AlignCenter, f"BOTTOM {idx}")
    p.restore()

p.end()
out_test = "C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/test_bottom_rotations.png"
img.save(out_test)
print(f"Saved rotations test to {out_test}")
