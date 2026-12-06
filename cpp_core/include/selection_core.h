// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"

namespace MyCAD {

class SelectionCore {
public:
    // Window Selection: Returns true if ALL vertices are inside the 2D window rectangle
    static bool TestWindowSelection(const float* screen_pts_xy, int point_count,
                                    float rect_left, float rect_top, float rect_right, float rect_bottom);

    // Crossing Selection: Returns true if ANY vertex is inside OR ANY edge crosses the 2D window boundary
    static bool TestCrossingSelection(const float* screen_pts_xy, int point_count,
                                      const EdgeIndices* edges, int edge_count,
                                      float rect_left, float rect_top, float rect_right, float rect_bottom);
};

} // namespace MyCAD
