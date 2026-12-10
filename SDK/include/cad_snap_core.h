// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <vector>

namespace MyCAD {

/**
 * CadSnapCore: Real-time precision object snapping (OSNAP) engine
 * Ported from LibreCAD's RS_Snapper architecture.
 * Processes line segments, arcs, and circles in microseconds.
 */
class CadSnapCore {
public:
    static CadSnapResult FindBestSnap(const Vec3& cursor_world,
                                      float aperture_world_dist,
                                      uint32_t active_snap_mask,
                                      const LineSegment3D* lines, int line_count,
                                      const CircleData3D* circles, int circle_count,
                                      const Vec3* ref_point = nullptr); // For Perpendicular snap
};

} // namespace MyCAD
