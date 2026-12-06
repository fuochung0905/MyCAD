import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Test Suite verifying LibreCAD Geometry Math, Expression Evaluation,
and OSNAP Engine Ported Directly into MyCAD C++ Core.
"""

import sys
import numpy as np
from core.cpp_bridge import (
    is_cpp_active, get_cpp_status, CadSnapFlags,
    cpp_math_intersect_line_line,
    cpp_math_intersect_line_circle,
    cpp_math_intersect_circle_circle,
    cpp_math_nearest_point_on_line,
    cpp_math_calculate_fillet,
    cpp_math_calculate_chamfer,
    cpp_math_eval_expression,
    cpp_snap_find_best,
)

def run_tests():
    print("=================================================================")
    print("=== TEST SUITE: LIBRECAD ALGORITHMS PORTED TO MYCAD C++ CORE ===")
    print("=================================================================")

    status = get_cpp_status()
    print(f"C++ Core Status: {status}")
    assert is_cpp_active(), "C++ Core DLL must be loaded and active!"

    # 1. Line-Line Intersection (LibreCAD LC_LineMath / RS_Math)
    print("\n--- 1. Testing Line-Line Intersection (RS_Math algorithm) ---")
    p1 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    p2 = np.array([10.0, 10.0, 0.0], dtype=np.float32)
    p3 = np.array([0.0, 10.0, 0.0], dtype=np.float32)
    p4 = np.array([10.0, 0.0, 0.0], dtype=np.float32)

    inter = cpp_math_intersect_line_line(p1, p2, p3, p4, segment_only=True)
    assert inter is not None, "Lines should intersect!"
    np.testing.assert_allclose(inter, [5.0, 5.0, 0.0], atol=1e-4)
    print(f"   Intersection: {inter} (Expected: [5.0, 5.0, 0.0]) [OK]")

    # Parallel lines test
    p_par1 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    p_par2 = np.array([10.0, 0.0, 0.0], dtype=np.float32)
    p_par3 = np.array([0.0, 5.0, 0.0], dtype=np.float32)
    p_par4 = np.array([10.0, 5.0, 0.0], dtype=np.float32)
    inter_par = cpp_math_intersect_line_line(p_par1, p_par2, p_par3, p_par4, segment_only=True)
    assert inter_par is None, "Parallel lines must return None!"
    print("   Parallel lines properly detected as non-intersecting [OK]")

    # 2. Line-Circle Intersection (LibreCAD RS_Math)
    print("\n--- 2. Testing Line-Circle Intersection (RS_Math algorithm) ---")
    center = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    radius = 5.0
    lp1 = np.array([-10.0, 3.0, 0.0], dtype=np.float32)
    lp2 = np.array([10.0, 3.0, 0.0], dtype=np.float32)
    pts = cpp_math_intersect_line_circle(lp1, lp2, center, radius, segment_only=True)
    assert len(pts) == 2, f"Should have 2 intersection points, got {len(pts)}"
    # y=3, x = +/- sqrt(25 - 9) = +/- 4
    np.testing.assert_allclose(sorted([pts[0][0], pts[1][0]]), [-4.0, 4.0], atol=1e-4)
    print(f"   Line-Circle intersection points: x = {pts[0][0]:.1f}, {pts[1][0]:.1f} (Expected: -4.0, 4.0) [OK]")

    # 3. Circle-Circle Intersection (LibreCAD RS_Math)
    print("\n--- 3. Testing Circle-Circle Intersection (RS_Math algorithm) ---")
    c1 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    r1 = 5.0
    c2 = np.array([6.0, 0.0, 0.0], dtype=np.float32)
    r2 = 5.0
    cc_pts = cpp_math_intersect_circle_circle(c1, r1, c2, r2)
    assert len(cc_pts) == 2, f"Expected 2 intersection points, got {len(cc_pts)}"
    # Symmetric across x=3, y = +/- 4
    np.testing.assert_allclose([p[0] for p in cc_pts], [3.0, 3.0], atol=1e-4)
    np.testing.assert_allclose(sorted([p[1] for p in cc_pts]), [-4.0, 4.0], atol=1e-4)
    print(f"   Circle-Circle intersection points: {cc_pts[0]}, {cc_pts[1]} [OK]")

    # 4. Nearest Projection Point (LibreCAD LC_LineMath)
    print("\n--- 4. Testing Nearest Point On Line (LC_LineMath algorithm) ---")
    query_pt = np.array([5.0, 8.0, 0.0], dtype=np.float32)
    proj, dist_sq = cpp_math_nearest_point_on_line(query_pt, p1, p2, clamp_to_segment=True)
    # Line y=x, projection of (5,8) is (6.5, 6.5)
    np.testing.assert_allclose(proj, [6.5, 6.5, 0.0], atol=1e-4)
    print(f"   Projection of (5,8) onto y=x: {proj} (Expected: [6.5, 6.5, 0.0]) [OK]")

    # 5. Fillet (Rounding) Calculation (LibreCAD rs_modification)
    print("\n--- 5. Testing Fillet Corner Calculation (rs_modification algorithm) ---")
    # Two perpendicular lines meeting at (10, 0): line1 along x-axis, line2 along y-axis
    f_l1_p1 = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    f_l1_p2 = np.array([10.0, 0.0, 0.0], dtype=np.float32)
    f_l2_p1 = np.array([10.0, 0.0, 0.0], dtype=np.float32)
    f_l2_p2 = np.array([10.0, 10.0, 0.0], dtype=np.float32)
    fillet_r = 2.0
    fillet_info = cpp_math_calculate_fillet(f_l1_p1, f_l1_p2, f_l2_p1, f_l2_p2, fillet_r)
    assert fillet_info is not None and fillet_info["success"], "Fillet calculation failed!"
    print(f"   Fillet Center: {fillet_info['arc_center']}")
    print(f"   Tangent Pt 1: {fillet_info['tangent_pt1']}, Tangent Pt 2: {fillet_info['tangent_pt2']} [OK]")

    # 6. Chamfer (Bevel) Calculation (LibreCAD rs_modification)
    print("\n--- 6. Testing Chamfer Calculation (rs_modification algorithm) ---")
    chamfer_info = cpp_math_calculate_chamfer(f_l1_p1, f_l1_p2, f_l2_p1, f_l2_p2, 3.0, 4.0)
    assert chamfer_info is not None and chamfer_info["success"], "Chamfer calculation failed!"
    print(f"   Chamfer Pt 1: {chamfer_info['chamfer_pt1']}, Chamfer Pt 2: {chamfer_info['chamfer_pt2']} [OK]")

    # 7. Math Expression Evaluator (LibreCAD muParser concept)
    print("\n--- 7. Testing Math Formula Evaluation (muParser concept) ---")
    expr1 = "100 * cos(pi / 3) + sqrt(16)"
    val1, ok1 = cpp_math_eval_expression(expr1)
    assert ok1, f"Failed to evaluate: {expr1}"
    np.testing.assert_allclose(val1, 54.0, atol=1e-4)
    print(f"   '{expr1}' = {val1:.2f} (Expected: 54.00) [OK]")

    expr2 = "sqrt(30^2 + 40^2)"
    val2, ok2 = cpp_math_eval_expression(expr2)
    assert ok2, f"Failed to evaluate: {expr2}"
    np.testing.assert_allclose(val2, 50.0, atol=1e-4)
    print(f"   '{expr2}' = {val2:.2f} (Expected: 50.00) [OK]")

    # 8. Precision OSNAP Engine (LibreCAD RS_Snapper)
    print("\n--- 8. Testing Precision OSNAP Engine (RS_Snapper algorithm) ---")
    lines_scene = [
        (np.array([0.0, 0.0, 0.0], dtype=np.float32), np.array([20.0, 0.0, 0.0], dtype=np.float32), 1),
        (np.array([10.0, -10.0, 0.0], dtype=np.float32), np.array([10.0, 10.0, 0.0], dtype=np.float32), 2),
    ]
    circles_scene = [
        (np.array([50.0, 50.0, 0.0], dtype=np.float32), 10.0, np.array([0.0, 0.0, 1.0], dtype=np.float32), 3)
    ]

    # Test snap to ENDPOINT: cursor near (20.2, 0.1)
    cursor_near_end = np.array([20.2, 0.1, 0.0], dtype=np.float32)
    snap_end = cpp_snap_find_best(cursor_near_end, aperture_dist=1.0,
                                  active_mask=CadSnapFlags.SNAP_ENDPOINT,
                                  lines_list=lines_scene, circles_list=circles_scene)
    assert snap_end is not None, "Should snap to endpoint!"
    assert snap_end["snap_type"] == CadSnapFlags.SNAP_ENDPOINT
    np.testing.assert_allclose(snap_end["snap_point"], [20.0, 0.0, 0.0], atol=1e-4)
    print(f"   Snapped to ENDPOINT at: {snap_end['snap_point']} [OK]")

    # Test snap to MIDPOINT: cursor near (10.1, 0.2)
    cursor_near_mid = np.array([10.1, 0.2, 0.0], dtype=np.float32)
    snap_mid = cpp_snap_find_best(cursor_near_mid, aperture_dist=1.0,
                                  active_mask=CadSnapFlags.SNAP_MIDPOINT,
                                  lines_list=lines_scene, circles_list=circles_scene)
    assert snap_mid is not None, "Should snap to midpoint!"
    assert snap_mid["snap_type"] == CadSnapFlags.SNAP_MIDPOINT
    np.testing.assert_allclose(snap_mid["snap_point"], [10.0, 0.0, 0.0], atol=1e-4)
    print(f"   Snapped to MIDPOINT at: {snap_mid['snap_point']} [OK]")

    # Test snap to INTERSECTION: lines cross at (10, 0)
    snap_inter = cpp_snap_find_best(cursor_near_mid, aperture_dist=1.0,
                                    active_mask=CadSnapFlags.SNAP_INTERSECTION,
                                    lines_list=lines_scene, circles_list=circles_scene)
    assert snap_inter is not None, "Should snap to intersection!"
    assert snap_inter["snap_type"] == CadSnapFlags.SNAP_INTERSECTION
    np.testing.assert_allclose(snap_inter["snap_point"], [10.0, 0.0, 0.0], atol=1e-4)
    print(f"   Snapped to INTERSECTION at: {snap_inter['snap_point']} [OK]")

    # Test snap to CENTER: cursor near (49.8, 50.2)
    cursor_near_center = np.array([49.8, 50.2, 0.0], dtype=np.float32)
    snap_center = cpp_snap_find_best(cursor_near_center, aperture_dist=1.0,
                                     active_mask=CadSnapFlags.SNAP_CENTER,
                                     lines_list=lines_scene, circles_list=circles_scene)
    assert snap_center is not None, "Should snap to center!"
    assert snap_center["snap_type"] == CadSnapFlags.SNAP_CENTER
    np.testing.assert_allclose(snap_center["snap_point"], [50.0, 50.0, 0.0], atol=1e-4)
    print(f"   Snapped to CENTER at: {snap_center['snap_point']} [OK]")

    print("\n=================================================================")
    print("--- ALL 8 LIBRECAD PORTED CORE TESTS COMPLETED 100% SUCCESSFULLY! ---")
    print("=================================================================")

if __name__ == "__main__":
    run_tests()
