import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
MyCAD C++ Core Integration & Performance Verification Test
Tests:
1. Architectural Decoupling: UI vs C++ Core Engine
2. C++ Primitive Generation (Box, Cylinder, Sphere)
3. C++ Möller-Trumbore Raycasting & Pickbox detection
4. C++ 2D Window Selection & Crossing Selection tests
5. C++ 3D Voxel Spatial Clustering (LOD Decimation)
6. C++ Batch Transformations (Translate, Rotate, Scale)
7. Configurable runtime switching between C++ and Python fallback
8. Execution benchmark & performance speedup measurement
"""

import sys
import time
from pathlib import Path
import numpy as np

# Ensure project root is in sys.path
MYCAD_DIR = Path(__file__).resolve().parent
if str(MYCAD_DIR) not in sys.path:
    sys.path.insert(0, str(MYCAD_DIR))

from core.cpp_bridge import is_cpp_available, is_cpp_active, set_cpp_enabled, get_cpp_status
from core.computation_engine import ComputationEngine
from core.geometry import create_box_mesh, create_cylinder_mesh, create_sphere_mesh


def test_cpp_engine_availability():
    print("\n--- 1. Testing C++ Core Engine Initialization ---")
    status = get_cpp_status()
    print(f"Engine Status: {status}")
    assert status["available"] is True, "cad_core.dll should be loaded and available!"
    assert status["active"] is True, "C++ Core should be active by default!"
    print(f"C++ Core Version: {status['version']}")
    print(f"DLL Path: {status['dll_path']}")


def test_primitive_generation():
    print("\n--- 2. Testing Primitive Mesh Generation (C++ vs Python) ---")

    # Generate with C++
    ComputationEngine.set_backend("cpp")
    b_cpp = create_box_mesh(10.0, 20.0, 30.0)
    c_cpp = create_cylinder_mesh(6.0, 30.0, segments=36)
    s_cpp = create_sphere_mesh(10.0, lat_segments=18, lon_segments=36)

    # Generate with Python
    ComputationEngine.set_backend("python")
    b_py = create_box_mesh(10.0, 20.0, 30.0)
    c_py = create_cylinder_mesh(6.0, 30.0, segments=36)
    s_py = create_sphere_mesh(10.0, lat_segments=18, lon_segments=36)

    # Restore C++
    ComputationEngine.set_backend("cpp")

    assert len(b_cpp.vertices) == len(b_py.vertices) == 24, f"Box verts mismatch: {len(b_cpp.vertices)} vs {len(b_py.vertices)}"
    assert len(b_cpp.triangles) == len(b_py.triangles) == 12, "Box triangles mismatch"
    assert len(b_cpp.edges) == len(b_py.edges) == 12, "Box edges mismatch"

    assert len(c_cpp.triangles) == len(c_py.triangles), f"Cylinder tris mismatch: {len(c_cpp.triangles)} vs {len(c_py.triangles)}"
    assert len(s_cpp.triangles) == len(s_py.triangles), f"Sphere tris mismatch: {len(s_cpp.triangles)} vs {len(s_py.triangles)}"

    print(f"  Box:      {len(b_cpp.vertices)} verts, {len(b_cpp.triangles)} tris, {len(b_cpp.edges)} edges [OK]")
    print(f"  Cylinder: {len(c_cpp.vertices)} verts, {len(c_cpp.triangles)} tris, {len(c_cpp.edges)} edges [OK]")
    print(f"  Sphere:   {len(s_cpp.vertices)} verts, {len(s_cpp.triangles)} tris, {len(s_cpp.edges)} edges [OK]")


def test_raycasting():
    print("\n--- 3. Testing Möller-Trumbore Raycasting (C++ vs Python) ---")
    mesh = create_box_mesh(10.0, 10.0, 10.0)
    ray_origin = np.array([0.0, 0.0, 25.0], dtype=np.float32)
    ray_dir = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    obj_pos = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    # C++
    ComputationEngine.set_backend("cpp")
    res_cpp = ComputationEngine.raycast_mesh(ray_origin, ray_dir, obj_pos, mesh.vertices, mesh.triangles)

    # Python
    ComputationEngine.set_backend("python")
    res_py = ComputationEngine.raycast_mesh(ray_origin, ray_dir, obj_pos, mesh.vertices, mesh.triangles)

    # Restore C++
    ComputationEngine.set_backend("cpp")

    assert res_cpp["hit"] is True, "C++ Raycast should hit box face"
    assert res_py["hit"] is True, "Python Raycast should hit box face"
    assert abs(res_cpp["t"] - 20.0) < 1e-3, f"Expected t=20.0, got {res_cpp['t']}"
    assert abs(res_cpp["t"] - res_py["t"]) < 1e-3, f"t mismatch: {res_cpp['t']} vs {res_py['t']}"
    assert np.allclose(res_cpp["hit_point"], np.array([0.0, 0.0, 5.0]), atol=1e-3), "Hit point mismatch"
    assert np.allclose(res_cpp["normal"], np.array([0.0, 0.0, 1.0]), atol=1e-3), "Normal mismatch"

    print(f"  Raycast C++: Hit={res_cpp['hit']}, t={res_cpp['t']:.2f}, Point={res_cpp['hit_point']}, Normal={res_cpp['normal']} [OK]")
    print(f"  Raycast Py:  Hit={res_py['hit']}, t={res_py['t']:.2f}, Point={res_py['hit_point']}, Normal={res_py['normal']} [OK]")


def test_selection_tests():
    print("\n--- 4. Testing 2D Window & Crossing Selection Tests ---")
    # Inside points
    pts_in = np.array([[100, 100], [150, 150], [180, 180]], dtype=np.float32)
    # Outside points
    pts_out = np.array([[50, 50], [300, 300], [150, 150]], dtype=np.float32)

    rect = (80.0, 80.0, 200.0, 200.0) # left, top, right, bottom

    ComputationEngine.set_backend("cpp")
    win_in_cpp = ComputationEngine.test_window_selection(pts_in, *rect)
    win_out_cpp = ComputationEngine.test_window_selection(pts_out, *rect)
    cross_in_cpp = ComputationEngine.test_crossing_selection(pts_in, None, *rect)
    cross_out_cpp = ComputationEngine.test_crossing_selection(pts_out, None, *rect)

    ComputationEngine.set_backend("python")
    win_in_py = ComputationEngine.test_window_selection(pts_in, *rect)
    win_out_py = ComputationEngine.test_window_selection(pts_out, *rect)
    cross_in_py = ComputationEngine.test_crossing_selection(pts_in, None, *rect)
    cross_out_py = ComputationEngine.test_crossing_selection(pts_out, None, *rect)

    ComputationEngine.set_backend("cpp")

    assert win_in_cpp is True and win_in_py is True, "Window select inside should be True"
    assert win_out_cpp is False and win_out_py is False, "Window select outside should be False"
    assert cross_in_cpp is True and cross_in_py is True, "Crossing select inside should be True"
    assert cross_out_cpp is True and cross_out_py is True, "Crossing select overlap should be True"

    print("  Window selection tests match 100% [OK]")
    print("  Crossing selection tests match 100% [OK]")


def test_lod_clustering():
    print("\n--- 5. Testing 3D Voxel Spatial Clustering (LOD Decimation) ---")
    dense_mesh = create_sphere_mesh(10.0, lat_segments=24, lon_segments=48)
    n_dense = len(dense_mesh.triangles)

    ComputationEngine.set_backend("cpp")
    lod_cpp = ComputationEngine.cluster_mesh(dense_mesh.vertices, dense_mesh.triangles, grid_size=3.0)

    ComputationEngine.set_backend("python")
    lod_py = ComputationEngine.cluster_mesh(dense_mesh.vertices, dense_mesh.triangles, grid_size=3.0)

    ComputationEngine.set_backend("cpp")

    assert len(lod_cpp.triangles) < n_dense, "C++ LOD decimation should reduce triangle count"
    assert len(lod_py.triangles) < n_dense, "Python LOD decimation should reduce triangle count"

    reduction_cpp = (n_dense - len(lod_cpp.triangles)) / n_dense * 100.0
    print(f"  Dense Sphere: {n_dense} triangles")
    print(f"  C++ Decimated LOD: {len(lod_cpp.triangles)} triangles ({reduction_cpp:.1f}% reduction) [OK]")
    print(f"  Python Decimated LOD: {len(lod_py.triangles)} triangles [OK]")


def test_batch_transformations():
    print("\n--- 6. Testing Batch Transformations (Translate, Rotate, Scale) ---")
    v = np.array([[10.0, 0.0, 0.0], [0.0, 10.0, 0.0]], dtype=np.float32)

    # Translation
    ComputationEngine.set_backend("cpp")
    ComputationEngine.batch_translate(v, 5.0, -2.0, 10.0)
    assert np.allclose(v[0], [15.0, -2.0, 10.0]), f"Translate failed: {v[0]}"

    # Rotation 90 deg around Z
    pivot = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    axis = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    v2 = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    ComputationEngine.batch_rotate(v2, pivot, axis, np.pi / 2.0)
    assert np.allclose(v2[0], [0.0, 1.0, 0.0], atol=1e-4), f"Rotate failed: {v2[0]}"

    # Scale 2x
    v3 = np.array([[2.0, 3.0, 4.0]], dtype=np.float32)
    ComputationEngine.batch_scale(v3, pivot, 2.0, 2.0, 2.0)
    assert np.allclose(v3[0], [4.0, 6.0, 8.0]), f"Scale failed: {v3[0]}"

    print("  Batch Translate, Rotate, Scale verified [OK]")


def test_configurable_switching():
    print("\n--- 7. Testing Configurable Switching between C++ and Python ---")
    assert ComputationEngine.is_cpp_active() is True

    # Switch to python
    res = ComputationEngine.set_backend("python")
    assert "Python" in res
    assert ComputationEngine.is_cpp_active() is False

    # Switch back to cpp
    res = ComputationEngine.set_backend("cpp")
    assert "C++" in res
    assert ComputationEngine.is_cpp_active() is True

    print("  Runtime backend toggle (C++ <-> Python) verified [OK]")


def test_performance_benchmark():
    print("\n--- 8. High-Performance Benchmark: C++ Core vs Python Fallback ---")
    sphere = create_sphere_mesh(12.0, lat_segments=20, lon_segments=40)
    ray_origin = np.array([0.0, 0.0, 30.0], dtype=np.float32)
    ray_dir = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    pos = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    num_iterations = 200

    # Benchmark C++
    ComputationEngine.set_backend("cpp")
    t0 = time.perf_counter()
    for _ in range(num_iterations):
        ComputationEngine.raycast_mesh(ray_origin, ray_dir, pos, sphere.vertices, sphere.triangles)
    t_cpp = (time.perf_counter() - t0) * 1000.0

    # Benchmark Python
    ComputationEngine.set_backend("python")
    t0 = time.perf_counter()
    for _ in range(num_iterations):
        ComputationEngine.raycast_mesh(ray_origin, ray_dir, pos, sphere.vertices, sphere.triangles)
    t_py = (time.perf_counter() - t0) * 1000.0

    # Restore C++
    ComputationEngine.set_backend("cpp")

    speedup = t_py / max(1e-4, t_cpp)
    print(f"  Iterations:           {num_iterations} raycast queries")
    print(f"  Mesh Triangle Count:  {len(sphere.triangles)} triangles")
    print(f"  C++ Native Core:      {t_cpp:.2f} ms")
    print(f"  Pure Python Fallback: {t_py:.2f} ms")
    print(f"  C++ Speedup Factor:   {speedup:.1f}x FASTER!")


if __name__ == "__main__":
    test_cpp_engine_availability()
    test_primitive_generation()
    test_raycasting()
    test_selection_tests()
    test_lod_clustering()
    test_batch_transformations()
    test_configurable_switching()
    test_performance_benchmark()
    print("\n=======================================================")
    print("ALL C++ CORE INTEGRATION TESTS PASSED SUCCESSFULLY!")
    print("=======================================================")
