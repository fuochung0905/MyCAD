#pragma once
#include "../../cad_types.h"

namespace MyCAD { namespace Commands {

struct Arc3PointResult {
    bool is_valid = false;
    Vec3 center{};
    float radius = 0.0f;
    float start_angle_rad = 0.0f;
    float end_angle_rad = 0.0f;
};

class ArcGeometryBuilder {
public:
    static Arc3PointResult BuildFromThreePoints(const Vec3& p1, const Vec3& p2, const Vec3& p3);
    static Arc3PointResult BuildFromCenterStartEnd(const Vec3& center, const Vec3& start, const Vec3& end_or_cursor, bool reverse_direction = false);
    static Arc3PointResult BuildFromStartEndRadius(const Vec3& start, const Vec3& end, double radius, bool reverse_direction = false);
};

}} 
