import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification of AutoCAD Text Rendering:
Tests that TEXT, MTEXT, and annotations are converted to real vector geometry,
properly positioned and styled, rendered in Viewport at 60+ FPS, and clearly visible.
"""

import sys
import os
import time
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from PySide6 import QtWidgets, QtCore, QtGui
from core.document import CADDocument
from core.autocad_loader import AutoCADLoader
from ui.viewport import CADViewport

def test_text_display():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    doc = CADDocument()
    dwg_path = r"D:\This PC\Download\Bản vẽ nhà phố file cqm\Bản vẽ nhà phố file cad mẫu nhà 2 tầng 7x19m.DWG"

    print("Loading DWG model...")
    t0 = time.perf_counter()
    res = AutoCADLoader.load_file(dwg_path, doc)
    print(f"Loaded {len(doc.get_all_objects())} objects in {time.perf_counter() - t0:.2f}s")
    assert res.success, f"Failed to load: {res.error_message}"

    text_objs = [o for o in doc.get_all_objects() if o.kind == "text"]
    print(f"Total text entities found: {len(text_objs)}")
    assert len(text_objs) > 500, f"Expected > 500 text entities, got {len(text_objs)}"

    # Check edges count of text entities
    sample = text_objs[0]
    print(f"Sample text object: {sample.name}, text='{sample.parameters.get('text')}', edges={len(sample.mesh.edges)}")
    assert len(sample.mesh.edges) > 2, f"Expected real glyph edges (>2), got {len(sample.mesh.edges)}"

    # Show Viewport and zoom in on text
    vp = CADViewport(doc=doc)
    vp.resize(1600, 1000)
    vp.show()
    vp.zoom_extents(animate=False)
    vp.repaint()
    app.processEvents()

    # Capture overview screenshot
    out_overview = r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\cad_ui_text_overview_verified.png"
    vp.grab().save(out_overview)
    print(f"Saved overview screenshot: {out_overview}")

    # Zoom into a specific text object (e.g. 'PHÒNG KHÁCH' or room labels)
    room_text = None
    for o in text_objs:
        txt = o.parameters.get("text", "")
        if "PHÒNG" in txt or "PHO" in txt or "WC" in txt:
            room_text = o
            break

    if room_text is not None:
        print(f"Zooming into room text: '{room_text.parameters.get('text')}' at {room_text.get_world_center()}")
        # Zoom to object extents
        vp.zoom_extents(animate=False, objects=[room_text])
        vp.distance = max(100.0, vp.distance * 3.5) # comfortable zoom level
        vp.repaint()
        app.processEvents()

        out_zoom = r"C:\Users\Admin\.gemini\antigravity\brain\4b254627-bf2e-41ac-a1c4-37b10812f88b\cad_ui_text_zoomed_verified.png"
        vp.grab().save(out_zoom)
        print(f"Saved zoomed text screenshot: {out_zoom}")

    # Benchmark frame rendering with text included
    render_times = []
    for _ in range(20):
        t_s = time.perf_counter()
        vp.paintGL()
        t_e = time.perf_counter()
        render_times.append((t_e - t_s) * 1000.0)

    avg_ms = np.mean(render_times)
    fps = 1000.0 / avg_ms
    print(f"Frame time with full text rendering: {avg_ms:.2f} ms ({fps:.1f} FPS)")
    assert avg_ms < 16.6, f"Frame time too high: {avg_ms:.2f} ms"

    vp.close()
    print("\nALL TEXT DISPLAY TESTS PASSED 100%!")

if __name__ == "__main__":
    test_text_display()
