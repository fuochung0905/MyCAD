// -*- coding: utf-8 -*-
#include "selection_core.h"
#include <algorithm>
#include <cmath>

namespace MyCAD {

static inline bool LineSegmentIntersectsAABB(float x0, float y0, float x1, float y1,
                                            float rx0, float ry0, float rx1, float ry1) {
    // Liang-Barsky 2D line clipping algorithm
    float dx = x1 - x0;
    float dy = y1 - y0;

    float p[4] = { -dx, dx, -dy, dy };
    float q[4] = { x0 - rx0, rx1 - x0, y0 - ry0, ry1 - y0 };

    float u1 = 0.0f;
    float u2 = 1.0f;

    for (int i = 0; i < 4; ++i) {
        if (std::abs(p[i]) < 1e-7f) {
            if (q[i] < 0.0f) return false; // Parallel and outside
        } else {
            float t = q[i] / p[i];
            if (p[i] < 0.0f) {
                if (t > u2) return false;
                if (t > u1) u1 = t;
            } else {
                if (t < u1) return false;
                if (t < u2) u2 = t;
            }
        }
    }

    return u1 <= u2;
}

bool SelectionCore::TestWindowSelection(const float* screen_pts_xy, int point_count,
                                        float rect_left, float rect_top, float rect_right, float rect_bottom) {
    if (!screen_pts_xy || point_count <= 0) return false;

    float min_rx = std::min(rect_left, rect_right);
    float max_rx = std::max(rect_left, rect_right);
    float min_ry = std::min(rect_top, rect_bottom);
    float max_ry = std::max(rect_top, rect_bottom);

    for (int i = 0; i < point_count; ++i) {
        float x = screen_pts_xy[2 * i];
        float y = screen_pts_xy[2 * i + 1];

        if (x < min_rx || x > max_rx || y < min_ry || y > max_ry) {
            return false;
        }
    }

    return true;
}

bool SelectionCore::TestCrossingSelection(const float* screen_pts_xy, int point_count,
                                          const EdgeIndices* edges, int edge_count,
                                          float rect_left, float rect_top, float rect_right, float rect_bottom) {
    if (!screen_pts_xy || point_count <= 0) return false;

    float min_rx = std::min(rect_left, rect_right);
    float max_rx = std::max(rect_left, rect_right);
    float min_ry = std::min(rect_top, rect_bottom);
    float max_ry = std::max(rect_top, rect_bottom);

    // 1. Check if any vertex lies inside the rectangle
    float min_px = screen_pts_xy[0], max_px = screen_pts_xy[0];
    float min_py = screen_pts_xy[1], max_py = screen_pts_xy[1];

    for (int i = 0; i < point_count; ++i) {
        float x = screen_pts_xy[2 * i];
        float y = screen_pts_xy[2 * i + 1];

        if (x < min_px) min_px = x;
        if (x > max_px) max_px = x;
        if (y < min_py) min_py = y;
        if (y > max_py) max_py = y;

        if (x >= min_rx && x <= max_rx && y >= min_ry && y <= max_ry) {
            return true;
        }
    }

    // Quick 2D bounding box rejection: If bounding boxes don't intersect, no crossing
    if (max_px < min_rx || min_px > max_rx || max_py < min_ry || min_py > max_ry) {
        return false;
    }

    // 2. Check if any wireframe/boundary edge intersects the rectangle
    if (edges && edge_count > 0) {
        for (int e = 0; e < edge_count; ++e) {
            int32_t i0 = edges[e].v0;
            int32_t i1 = edges[e].v1;
            if (i0 < 0 || i0 >= point_count || i1 < 0 || i1 >= point_count) continue;

            float x0 = screen_pts_xy[2 * i0];
            float y0 = screen_pts_xy[2 * i0 + 1];
            float x1 = screen_pts_xy[2 * i1];
            float y1 = screen_pts_xy[2 * i1 + 1];

            if (LineSegmentIntersectsAABB(x0, y0, x1, y1, min_rx, min_ry, max_rx, max_ry)) {
                return true;
            }
        }
    }

    // 3. Fallback: If 2D bounding boxes overlap significantly
    if (min_px <= max_rx && max_px >= min_rx && min_py <= max_ry && max_py >= min_ry) {
        return true;
    }

    return false;
}

} // namespace MyCAD
