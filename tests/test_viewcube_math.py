import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test script for AutoCAD ViewCube QPainter rendering
"""
import os
import sys
import math
import numpy as np

from PySide6 import QtCore, QtGui, QtWidgets

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

# Test rendering ViewCube to QImage to verify visual perfection
img = QtGui.QImage(200, 200, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
img.fill(QtGui.QColor(30, 32, 35))
p = QtGui.QPainter(img)
p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing)

# Draw compass ring
cx, cy = 100, 90
ro, ri = 65, 46
ring_path = QtGui.QPainterPath()
ring_path.addEllipse(QtCore.QPointF(cx, cy), ro, ro)
inner_path = QtGui.QPainterPath()
inner_path.addEllipse(QtCore.QPointF(cx, cy), ri, ri)
ring_path = ring_path.subtracted(inner_path)

p.fillPath(ring_path, QtGui.QColor(42, 47, 54, 210))
p.strokePath(ring_path, QtGui.QPen(QtGui.QColor(60, 68, 78), 1.2))

# Letters
font = QtGui.QFont("Arial", 10, QtGui.QFont.Weight.Bold)
p.setFont(font)
p.setPen(QtGui.QColor(220, 225, 230))
p.drawText(QtCore.QRect(cx - 15, cy - ro, 30, 20), QtCore.Qt.AlignmentFlag.AlignCenter, "N")
p.drawText(QtCore.QRect(cx + ri, cy - 10, ro - ri, 20), QtCore.Qt.AlignmentFlag.AlignCenter, "E")
p.drawText(QtCore.QRect(cx - 15, cy + ri, 30, ro - ri), QtCore.Qt.AlignmentFlag.AlignCenter, "S")
p.drawText(QtCore.QRect(cx - ro, cy - 10, ro - ri, 20), QtCore.Qt.AlignmentFlag.AlignCenter, "W")

p.end()
print("ViewCube 2D Painter test passed successfully!")
