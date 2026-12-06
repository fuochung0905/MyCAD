import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification Script for Opening ALL AutoCAD DXF and DWG Files.
Tests seamless offline native loading of both DXF and DWG formats via embedded LibreDWG + ezdxf.
"""

import os
import sys
import numpy as np
from PySide6 import QtWidgets, QtCore
from ui.viewport import CADViewport
from core.document import CADDocument
from core.autocad_loader import AutoCADLoader

def run_verification():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

    print("\n=======================================================")
    print("=== TEST 1: Opening AutoCAD DXF Drawing (.dxf)      ===")
    print("=======================================================")

    dxf_path = os.path.abspath("test_autocad_sample_project.dxf")
    assert os.path.exists(dxf_path), f"Missing DXF sample: {dxf_path}"

    doc = CADDocument()
    res_dxf = AutoCADLoader.load_file(dxf_path, doc)
    assert res_dxf.success, f"DXF load failed: {res_dxf.error_message}"
    print(f"   DXF File: '{os.path.basename(dxf_path)}'")
    print(f"   Version: {res_dxf.acad_version}")
    print(f"   Objects Reconstructed: {res_dxf.object_count}")
    print(f"   Layers Extracted: {res_dxf.layer_count}")
    print(f"   Duration: {res_dxf.duration_sec*1000:.2f} ms [OK]")
    assert res_dxf.object_count > 0, "Must load non-zero objects from DXF"

    print("\n=======================================================")
    print("=== TEST 2: Opening AutoCAD DWG Binary Drawing (.dwg)===")
    print("=======================================================")

    dwg_path = os.path.abspath("test_sample.dwg")
    assert os.path.exists(dwg_path), f"Missing DWG sample: {dwg_path}"

    doc_dwg = CADDocument()
    res_dwg = AutoCADLoader.load_file(dwg_path, doc_dwg)
    assert res_dwg.success, f"DWG load failed: {res_dwg.error_message}"
    print(f"   DWG File: '{os.path.basename(dwg_path)}'")
    print(f"   Version: {res_dwg.acad_version}")
    print(f"   Objects Reconstructed: {res_dwg.object_count}")
    print(f"   Layers Extracted: {res_dwg.layer_count}")
    print(f"   Duration: {res_dwg.duration_sec*1000:.2f} ms [OK]")
    assert res_dwg.object_count > 0, "Must load non-zero objects from DWG"

    print("\n=======================================================")
    print("=== TEST 3: UI Viewport Rendering & Auto Zoom Extents ===")
    print("=======================================================")

    vp = CADViewport(doc_dwg)
    vp.resize(1000, 750)
    vp.show()
    app.processEvents()

    vp.zoom_extents(animate=False)
    vp.update()
    app.processEvents()

    # Capture rendered viewport image of the loaded DWG
    capture_path = os.path.abspath("C:/Users/Admin/.gemini/antigravity/brain/4b254627-bf2e-41ac-a1c4-37b10812f88b/cad_dwg_file_opened_display.png")
    vp.grab().save(capture_path)
    print(f"   Saved rendered DWG viewport capture: {capture_path} [OK]")

    print("\n=======================================================")
    print("=== TEST 4: Exporting directly to DWG and Re-opening ===")
    print("=======================================================")

    export_dwg_path = os.path.abspath("test_export_roundtrip.dwg")
    export_ok = AutoCADLoader.export_dxf(doc, export_dwg_path, version="R2018")
    assert export_ok, "Export to DWG failed"
    assert os.path.exists(export_dwg_path) and os.path.getsize(export_dwg_path) > 0, "DWG export file must exist"
    print(f"   Exported scene to DWG: '{os.path.basename(export_dwg_path)}' ({os.path.getsize(export_dwg_path)} bytes) [OK]")

    doc_reopen = CADDocument()
    res_reopen = AutoCADLoader.load_file(export_dwg_path, doc_reopen)
    assert res_reopen.success, f"Re-opening exported DWG failed: {res_reopen.error_message}"
    print(f"   Re-opened exported DWG: {res_reopen.object_count} objects, {res_reopen.layer_count} layers [OK]")

    # Cleanup temporary test files
    if os.path.exists(export_dwg_path):
        os.remove(export_dwg_path)

    print("\n==========================================================================")
    print("--- ALL DXF AND DWG FILE OPENING & EXPORTING TESTS PASSED 100%! ---")
    print("==========================================================================")

if __name__ == "__main__":
    run_verification()
