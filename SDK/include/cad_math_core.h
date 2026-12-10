// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <vector>
#include <string>

namespace MyCAD {

/**
 * CadMathCore: High-performance computational geometry engine ported from LibreCAD's
 * RS_Math and LC_LineMath algorithms.
 * Direct C++ implementation (zero external DLL dependencies).
 */
class CadMathCore {
public:
    // Line-Line Intersection (Analytical 2D/3D with parallel tolerance)
    static bool IntersectLineLine(const Vec3& p1, const Vec3& p2,
                                  const Vec3& p3, const Vec3& p4,
                                  bool segment_only,
                                  Vec3& out_intersection,
                                  float tolerance = 1e-5f);

    // Line-Circle Intersection (Analytical quadratic solver)
    static int IntersectLineCircle(const Vec3& p1, const Vec3& p2,
                                   const Vec3& center, float radius,
                                   bool segment_only,
                                   Vec3& out_pt1, Vec3& out_pt2,
                                   float tolerance = 1e-5f);

    // Circle-Circle Intersection (Trigonometric/algebraic solver)
    static int IntersectCircleCircle(const Vec3& c1, float r1,
                                     const Vec3& c2, float r2,
                                     Vec3& out_pt1, Vec3& out_pt2,
                                     float tolerance = 1e-5f);

    // Nearest point and projection of point P onto line segment (or infinite line)
    static Vec3 NearestPointOnLine(const Vec3& pt, const Vec3& l1, const Vec3& l2,
                                   bool clamp_to_segment, float* out_dist_sq = nullptr);

    // Perpendicular drop point from P to line (infinite)
    static Vec3 PerpendicularPoint(const Vec3& pt, const Vec3& l1, const Vec3& l2);

    // Fillet (Rounding) calculation between two lines with radius R (from LibreCAD rs_modification)
    static FilletResult CalculateFillet(const Vec3& l1_p1, const Vec3& l1_p2,
                                        const Vec3& l2_p1, const Vec3& l2_p2,
                                        float radius);

    // Chamfer (Bevel) calculation between two lines with distances d1, d2
    static ChamferResult CalculateChamfer(const Vec3& l1_p1, const Vec3& l1_p2,
                                          const Vec3& l2_p1, const Vec3& l2_p2,
                                          float dist1, float dist2);

    // Mathematical formula evaluator (from muParser concept)
    // Evaluates math strings like "100 * sin(3.14159 / 4) + sqrt(25)"
    static double EvaluateExpression(const std::string& expression, bool* out_ok = nullptr);
};

} // namespace MyCAD
