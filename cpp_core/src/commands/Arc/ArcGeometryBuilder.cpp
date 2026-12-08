#include "../../../include/commands/Arc/ArcGeometryBuilder.h"
#include <cmath>

namespace MyCAD { namespace Commands {

Arc3PointResult ArcGeometryBuilder::BuildFromThreePoints(const Vec3& p1, const Vec3& p2, const Vec3& p3) {
    Arc3PointResult res{};
    double ax = p1.x, ay = p1.y;
    double bx = p2.x, by = p2.y;
    double cx = p3.x, cy = p3.y;
    double d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
    if (std::fabs(d) < 1e-6) {
        return res;
    }

    double a2 = ax * ax + ay * ay;
    double b2 = bx * bx + by * by;
    double c2 = cx * cx + cy * cy;
    double ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d;
    double uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d;
    double r = std::sqrt((ax - ux) * (ax - ux) + (ay - uy) * (ay - uy));

    res.is_valid = true;
    res.center = Vec3{ static_cast<float>(ux), static_cast<float>(uy), p1.z };
    res.radius = static_cast<float>(r);
    res.start_angle_rad = static_cast<float>(std::atan2(ay - uy, ax - ux));
    res.end_angle_rad = static_cast<float>(std::atan2(cy - uy, cx - ux));
    return res;
}

}} // namespace MyCAD::Commands
