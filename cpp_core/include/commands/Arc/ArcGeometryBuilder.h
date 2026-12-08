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
};

}} // namespace MyCAD::Commands
