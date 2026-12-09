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

Arc3PointResult ArcGeometryBuilder::BuildFromCenterStartEnd(const Vec3& center, const Vec3& start, const Vec3& end_or_cursor, bool reverse_direction) {
    Arc3PointResult res{};
    double r = std::hypot(static_cast<double>(start.x) - center.x, static_cast<double>(start.y) - center.y);
    if (r < 1e-4) return res;

    constexpr double kPi = 3.14159265358979323846;
    double a0 = std::atan2(static_cast<double>(start.y) - center.y, static_cast<double>(start.x) - center.x);
    double a1 = std::atan2(static_cast<double>(end_or_cursor.y) - center.y, static_cast<double>(end_or_cursor.x) - center.x);
    double sweep = a1 - a0;
    if (!reverse_direction) {
        while (sweep < 0.0) sweep += 2.0 * kPi;
        while (sweep >= 2.0 * kPi) sweep -= 2.0 * kPi;
        res.start_angle_rad = static_cast<float>(a0);
        res.end_angle_rad = static_cast<float>(a0 + sweep);
    } else {
        while (sweep > 0.0) sweep -= 2.0 * kPi;
        while (sweep <= -2.0 * kPi) sweep += 2.0 * kPi;
        res.start_angle_rad = static_cast<float>(a0 + sweep);
        res.end_angle_rad = static_cast<float>(a0);
    }
    res.is_valid = true;
    res.center = center;
    res.radius = static_cast<float>(r);
    return res;
}

Arc3PointResult ArcGeometryBuilder::BuildFromStartEndRadius(const Vec3& start, const Vec3& end, double radius, bool reverse_direction) {
    Arc3PointResult res{};
    double dx = static_cast<double>(end.x) - start.x;
    double dy = static_cast<double>(end.y) - start.y;
    double chord = std::hypot(dx, dy);
    if (chord < 1e-4 || radius < chord * 0.5 - 1e-4) return res;

    double r = std::max(radius, chord * 0.5);
    double mx = (start.x + end.x) * 0.5;
    double my = (start.y + end.y) * 0.5;
    double nx = -dy / chord;
    double ny = dx / chord;
    double h = std::sqrt(std::max(0.0, r * r - (chord * 0.5) * (chord * 0.5)));
    double sign = reverse_direction ? -1.0 : 1.0;
    Vec3 center{
        static_cast<float>(mx + nx * h * sign),
        static_cast<float>(my + ny * h * sign),
        start.z
    };
    return BuildFromCenterStartEnd(center, start, end, reverse_direction);
}

}}
