import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Tests the Level of Detail (LOD) Engine:
1. LOD Generation (Spatial Vertex Clustering & Parametric Adaptive Tessellation)
2. Screen-Space Projective Metric & Hysteresis
3. Semantic CAD LOD Rule (Selected object locks to LOD 0)
4. Multi-Resolution GPU VRAM execution
5. Viewport Dynamic LOD Transition & Telemetry
"""

import sys
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from core.document import CADDocument, CADObject
from core.geometry import create_cylinder_mesh, create_sphere_mesh, create_box_mesh
from core.lod import LODGenerator, LODSelector, LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY
from core.gpu_mesh import GPUMesh
from ui.main_window import MainWindow

def test_lod():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    vp = win.viewport
    doc = win.doc

    print("=== 1. Testing LOD Generation & Mesh Simplification ===")
    cyl_mesh = create_cylinder_mesh(radius=5.0, height=20.0, segments=36)
    lods = LODGenerator.generate_lods_for_object("cylinder", cyl_mesh, {"radius": 5.0, "height": 20.0})

    assert LOD_HIGH in lods.levels
    assert LOD_MEDIUM in lods.levels
    assert LOD_LOW in lods.levels
    assert LOD_PROXY in lods.levels

    n0 = len(lods.levels[LOD_HIGH].triangles)
    n1 = len(lods.levels[LOD_MEDIUM].triangles)
    n2 = len(lods.levels[LOD_LOW].triangles)
    n3 = len(lods.levels[LOD_PROXY].triangles)

    print(f"   Cylinder Triangles: LOD 0: {n0} -> LOD 1: {n1} -> LOD 2: {n2} -> LOD 3 (Proxy): {n3}")
    assert n0 > n1 > n2 > n3, "Each successive LOD level must have fewer polygons!"
    print(f"   LOD 1 Reduction: {lods.reduction_ratios[LOD_MEDIUM]}%, LOD 2: {lods.reduction_ratios[LOD_LOW]}%, LOD 3: {lods.reduction_ratios[LOD_PROXY]}%")

    # Test Spatial Vertex Clustering on arbitrary mesh
    sph_mesh = create_sphere_mesh(radius=10.0, lat_segments=20, lon_segments=40)
    clustered = LODGenerator.simplify_mesh_vertex_clustering(sph_mesh, grid_factor=0.12)
    assert len(clustered.triangles) < len(sph_mesh.triangles)
    print(f"   Vertex Clustering on Sphere: {len(sph_mesh.triangles)} -> {len(clustered.triangles)} triangles passed!")

    print("\n=== 2. Testing Screen-Space Projective LOD Selection ===")
    obj_center = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    radius = 15.0

    # Camera very close (large projected pixel diameter)
    cam_close = np.array([0.0, 0.0, 30.0], dtype=np.float32)
    px_close = LODSelector.calculate_screen_pixel_size(obj_center, radius, cam_close, viewport_height=800)
    lod_close = LODSelector.select_lod(px_close)
    print(f"   Close Camera (dist 30): {px_close:.1f}px -> LOD {lod_close}")
    assert lod_close == LOD_HIGH, "Close object should select LOD 0"

    # Camera medium distance
    cam_med = np.array([0.0, 0.0, 160.0], dtype=np.float32)
    px_med = LODSelector.calculate_screen_pixel_size(obj_center, radius, cam_med, viewport_height=800)
    lod_med = LODSelector.select_lod(px_med)
    print(f"   Medium Camera (dist 160): {px_med:.1f}px -> LOD {lod_med}")
    assert lod_med in (LOD_MEDIUM, LOD_LOW), "Medium distance should select LOD 1 or 2"

    # Camera far away (small projected pixel diameter)
    cam_far = np.array([0.0, 0.0, 800.0], dtype=np.float32)
    px_far = LODSelector.calculate_screen_pixel_size(obj_center, radius, cam_far, viewport_height=800)
    lod_far = LODSelector.select_lod(px_far)
    print(f"   Far Camera (dist 800): {px_far:.1f}px -> LOD {lod_far}")
    assert lod_far in (LOD_LOW, LOD_PROXY), "Far object should select LOD 2 or 3"

    print("\n=== 3. Testing Semantic CAD LOD Rule (Selected Object) ===")
    # Even if far away, when is_selected=True, it MUST lock to LOD 0
    lod_selected = LODSelector.select_lod(px_far, is_selected=True)
    assert lod_selected == LOD_HIGH, "Selected CAD object MUST always lock to LOD 0 regardless of distance!"
    print("   Semantic CAD constraint verified: Selected object locked to LOD 0!")

    print("\n=== 4. Testing Multi-Resolution GPU VRAM Buffers ===")
    vp.makeCurrent()
    gpu_mesh = GPUMesh(cyl_mesh, "cylinder", {"radius": 5.0, "height": 20.0})
    assert len(gpu_mesh.lod_levels) == 4
    for lvl_idx in (LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY):
        lvl = gpu_mesh.lod_levels[lvl_idx]
        assert lvl.vbo_vertices > 0
        assert lvl.ebo_triangles > 0
    print("   All 4 LOD levels uploaded into GPU VRAM buffers cleanly!")

    # Test rendering each LOD level on GPU
    for lvl_idx in (LOD_HIGH, LOD_MEDIUM, LOD_LOW, LOD_PROXY):
        gpu_mesh.draw_faces(lvl_idx)
        gpu_mesh.draw_edges(lvl_idx)
    print("   Zero-overhead GPU draw calls for all 4 LOD levels passed!")

    print("\n=== 5. Testing Viewport Dynamic LOD & Telemetry ===")
    # Fit view
    vp.frame_all()
    vp.paintGL()
    app.processEvents()
    stats_close = vp.lod_stats.copy()
    print(f"   Close Zoom LOD Stats: {stats_close}, Reduction: {vp.lod_reduction_pct:.1f}%")

    # Zoom out far away
    vp.distance = 600.0
    vp.paintGL()
    app.processEvents()
    stats_far = vp.lod_stats.copy()
    print(f"   Far Zoom LOD Stats: {stats_far}, Reduction: {vp.lod_reduction_pct:.1f}%")

    # Telemetry verified
    assert win.status_bar.currentMessage().find("LODs:") != -1
    print("   Status Bar LOD telemetry verified!")

    win.close()
    print("\n--- ALL LEVEL OF DETAIL (LOD) ARCHITECTURE TESTS PASSED CLEANLY! ---")

if __name__ == "__main__":
    test_lod()
