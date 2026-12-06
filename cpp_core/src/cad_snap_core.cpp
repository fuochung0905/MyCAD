// -*- coding: utf-8 -*-
#include "cad_snap_core.h"
#include "cad_math_core.h"
#include <cmath>
#include <algorithm>

namespace MyCAD {

CadSnapResult CadSnapCore::FindBestSnap(const Vec3& cursor_world,
                                        float aperture_world_dist,
                                        uint32_t active_snap_mask,
                                        const LineSegment3D* lines, int line_count,
                                        const CircleData3D* circles, int circle_count,
                                        const Vec3* ref_point)
{
    CadSnapResult best_result = {};
    best_result.snapped = 0;
    best_result.distance_sq = aperture_world_dist * aperture_world_dist;

    if (active_snap_mask == SNAP_NONE) {
        return best_result;
    }

    auto check_snap_candidate = [&](const Vec3& pt, uint32_t snap_type, int32_t entity_id) {
        float d_sq = (cursor_world - pt).length_sq();
        if (d_sq <= best_result.distance_sq) {
            best_result.snapped = 1;
            best_result.snap_type = snap_type;
            best_result.snap_point = pt;
            best_result.distance_sq = d_sq;
            best_result.entity_id = entity_id;
        }
    };

    // 1. SNAP_ENDPOINT: Lines start & end
    if (active_snap_mask & SNAP_ENDPOINT) {
        for (int i = 0; i < line_count; ++i) {
            check_snap_candidate(lines[i].p1, SNAP_ENDPOINT, lines[i].entity_id);
            check_snap_candidate(lines[i].p2, SNAP_ENDPOINT, lines[i].entity_id);
        }
    }

    // 2. SNAP_MIDPOINT: Lines center
    if (active_snap_mask & SNAP_MIDPOINT) {
        for (int i = 0; i < line_count; ++i) {
            Vec3 mid = (lines[i].p1 + lines[i].p2) * 0.5f;
            check_snap_candidate(mid, SNAP_MIDPOINT, lines[i].entity_id);
        }
    }

    // 3. SNAP_CENTER & SNAP_QUADRANT: Circles
    for (int i = 0; i < circle_count; ++i) {
        if (active_snap_mask & SNAP_CENTER) {
            check_snap_candidate(circles[i].center, SNAP_CENTER, circles[i].entity_id);
        }
        if (active_snap_mask & SNAP_QUADRANT) {
            float r = circles[i].radius;
            Vec3 c = circles[i].center;
            check_snap_candidate(Vec3(c.x + r, c.y, c.z), SNAP_QUADRANT, circles[i].entity_id);
            check_snap_candidate(Vec3(c.x - r, c.y, c.z), SNAP_QUADRANT, circles[i].entity_id);
            check_snap_candidate(Vec3(c.x, c.y + r, c.z), SNAP_QUADRANT, circles[i].entity_id);
            check_snap_candidate(Vec3(c.x, c.y - r, c.z), SNAP_QUADRANT, circles[i].entity_id);
        }
    }

    // 4. SNAP_INTERSECTION: Line-Line intersections
    if (active_snap_mask & SNAP_INTERSECTION) {
        for (int i = 0; i < line_count; ++i) {
            for (int j = i + 1; j < line_count; ++j) {
                Vec3 inter;
                if (CadMathCore::IntersectLineLine(lines[i].p1, lines[i].p2,
                                                   lines[j].p1, lines[j].p2,
                                                   true, inter)) {
                    check_snap_candidate(inter, SNAP_INTERSECTION, lines[i].entity_id);
                }
            }
        }
        // Line-Circle intersections
        for (int i = 0; i < line_count; ++i) {
            for (int j = 0; j < circle_count; ++j) {
                Vec3 pt1, pt2;
                int n = CadMathCore::IntersectLineCircle(lines[i].p1, lines[i].p2,
                                                         circles[j].center, circles[j].radius,
                                                         true, pt1, pt2);
                if (n >= 1) check_snap_candidate(pt1, SNAP_INTERSECTION, lines[i].entity_id);
                if (n >= 2) check_snap_candidate(pt2, SNAP_INTERSECTION, lines[i].entity_id);
            }
        }
    }

    // 5. SNAP_PERPENDICULAR: From ref_point to line
    if ((active_snap_mask & SNAP_PERPENDICULAR) && ref_point != nullptr) {
        for (int i = 0; i < line_count; ++i) {
            Vec3 perp = CadMathCore::NearestPointOnLine(*ref_point, lines[i].p1, lines[i].p2, true);
            check_snap_candidate(perp, SNAP_PERPENDICULAR, lines[i].entity_id);
        }
    }

    // 6. SNAP_NEAREST: Closest point on any line
    if (active_snap_mask & SNAP_NEAREST) {
        for (int i = 0; i < line_count; ++i) {
            float dist_sq = 0.0f;
            Vec3 nearest = CadMathCore::NearestPointOnLine(cursor_world, lines[i].p1, lines[i].p2, true, &dist_sq);
            if (dist_sq <= best_result.distance_sq) {
                best_result.snapped = 1;
                best_result.snap_type = SNAP_NEAREST;
                best_result.snap_point = nearest;
                best_result.distance_sq = dist_sq;
                best_result.entity_id = lines[i].entity_id;
            }
        }
    }

    return best_result;
}

} // namespace MyCAD
