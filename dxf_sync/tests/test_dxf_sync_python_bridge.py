# -*- coding: utf-8 -*-
"""
Python ctypes wrapper test for MyCAD C++ DXF Synchronization Engine (dxf_sync.dll).
"""

import os
import sys
import ctypes

class CadSyncStats(ctypes.Structure):
    _fields_ = [
        ("unchangedCount", ctypes.c_int),
        ("modifiedCount", ctypes.c_int),
        ("addedCount", ctypes.c_int),
        ("deletedCount", ctypes.c_int),
        ("success", ctypes.c_int),
    ]

def test_c_api():
    dll_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bin", "dxf_sync.dll"))
    assert os.path.exists(dll_path), f"DLL not found: {dll_path}"

    lib = ctypes.CDLL(dll_path)

    # Function signatures
    lib.cad_sync_create_document.restype = ctypes.c_void_p
    lib.cad_sync_create_document.argtypes = [ctypes.c_char_p, ctypes.c_uint]

    lib.cad_sync_destroy_document.restype = None
    lib.cad_sync_destroy_document.argtypes = [ctypes.c_void_p]

    lib.cad_sync_add_layer.restype = ctypes.c_int
    lib.cad_sync_add_layer.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]

    lib.cad_sync_add_line.restype = ctypes.c_int
    lib.cad_sync_add_line.argtypes = [
        ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double
    ]

    lib.cad_sync_add_circle.restype = ctypes.c_int
    lib.cad_sync_add_circle.argtypes = [
        ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double
    ]

    lib.cad_sync_export_dxf.restype = ctypes.c_int
    lib.cad_sync_export_dxf.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]

    lib.cad_sync_import_and_diff.restype = CadSyncStats
    lib.cad_sync_import_and_diff.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]

    lib.cad_sync_get_object_count.restype = ctypes.c_int
    lib.cad_sync_get_object_count.argtypes = [ctypes.c_void_p]

    print("=== Testing C++ DXF Sync DLL via Python ctypes ===")

    # 1. Create document
    doc = lib.cad_sync_create_document(b"DOC-PYTHON-001", 1)
    assert doc is not None

    # 2. Add layer & entities
    lib.cad_sync_add_layer(doc, b"WALL", 1, 0x00FF0000, b"Continuous")
    lib.cad_sync_add_line(doc, b"LINE-1", b"WALL", 1, 0.0, 0.0, 0.0, 1000.0, 0.0, 0.0)
    lib.cad_sync_add_circle(doc, b"CIRCLE-1", b"WALL", 1, 500.0, 500.0, 0.0, 250.0)

    count = lib.cad_sync_get_object_count(doc)
    print(f"Entities in C++ database: {count}")
    assert count == 2

    # 3. Export to DXF
    dxf_out = os.path.abspath("test_python_export.dxf")
    manifest_out = os.path.abspath("test_python_export.dxf.manifest")
    res_exp = lib.cad_sync_export_dxf(doc, dxf_out.encode("utf-8"), manifest_out.encode("utf-8"))
    assert res_exp == 1
    assert os.path.exists(dxf_out)
    assert os.path.exists(manifest_out)
    print(f"Exported DXF: {os.path.getsize(dxf_out)} bytes")

    # 4. Clean up
    lib.cad_sync_destroy_document(doc)
    print(">>> Python C-API Integration Test PASSED! <<<")

if __name__ == "__main__":
    test_c_api()
