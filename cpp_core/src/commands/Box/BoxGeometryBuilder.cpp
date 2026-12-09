#include "commands/Box/BoxGeometryBuilder.h"
#include <algorithm>
#include <cmath>

namespace MyCAD { namespace Commands {

namespace {
inline BoxBoundsResult MakeBoxResult(
    bool is_3d,
    double x0, double y0, double z0,
    double x1, double y1, double z1)
{
    BoxBoundsResult res{};
    res.min_x = static_cast<float>(std::min(x0, x1));
    res.max_x = static_cast<float>(std::max(x0, x1));
    res.min_y = static_cast<float>(std::min(y0, y1));
    res.max_y = static_cast<float>(std::max(y0, y1));
    res.min_z = static_cast<float>(std::min(z0, z1));
    res.max_z = static_cast<float>(std::max(z0, z1));
    res.dx = res.max_x - res.min_x;
    res.dy = res.max_y - res.min_y;
    res.dz = res.max_z - res.min_z;
    res.center_x = (res.min_x + res.max_x) * 0.5f;
    res.center_y = (res.min_y + res.max_y) * 0.5f;
    res.center_z = (res.min_z + res.max_z) * 0.5f;
    res.is_3d = is_3d;
    res.is_valid = is_3d
        ? (res.dx > 1e-4f && res.dy > 1e-4f && res.dz > 1e-4f)
        : (res.dx > 1e-4f || res.dy > 1e-4f);
    return res;
}
} // namespace

BoxBoundsResult BoxGeometryBuilder::ComputeBaseBounds(
    const Vec3& p0, const Vec3& p1_or_cursor, bool center_mode, bool cube_mode)
{
    if (cube_mode) {
        double side = std::hypot(
            static_cast<double>(p1_or_cursor.x) - p0.x,
            static_cast<double>(p1_or_cursor.y) - p0.y);
        return ComputeCube(p0, side, center_mode);
    }

    if (center_mode) {
        double hx = std::abs(static_cast<double>(p1_or_cursor.x) - p0.x);
        double hy = std::abs(static_cast<double>(p1_or_cursor.y) - p0.y);
        return MakeBoxResult(false, p0.x - hx, p0.y - hy, p0.z, p0.x + hx, p0.y + hy, p0.z);
    }

    return MakeBoxResult(false, p0.x, p0.y, p0.z, p1_or_cursor.x, p1_or_cursor.y, p0.z);
}

BoxBoundsResult BoxGeometryBuilder::ComputeBoxFromCursor(
    const Vec3& p0, const Vec3& p1, const Vec3& height_cursor, bool center_mode)
{
    double dz = std::abs(static_cast<double>(height_cursor.z) - p0.z) > 1e-4
        ? (static_cast<double>(height_cursor.z) - p0.z)
        : std::hypot(
            static_cast<double>(height_cursor.x) - p1.x,
            static_cast<double>(height_cursor.y) - p1.y);
    if (std::abs(dz) < 1e-4) dz = 0.01;
    return ComputeBoxFromHeight(p0, p1, dz, center_mode);
}

BoxBoundsResult BoxGeometryBuilder::ComputeBoxFromHeight(
    const Vec3& p0, const Vec3& p1, double height, bool center_mode)
{
    double x0, y0, x1, y1;
    if (center_mode) {
        double hx = std::abs(static_cast<double>(p1.x) - p0.x);
        double hy = std::abs(static_cast<double>(p1.y) - p0.y);
        x0 = p0.x - hx;
        x1 = p0.x + hx;
        y0 = p0.y - hy;
        y1 = p0.y + hy;
    } else {
        x0 = p0.x;
        x1 = p1.x;
        y0 = p0.y;
        y1 = p1.y;
    }

    double z0 = center_mode ? (p0.z - std::abs(height) * 0.5) : p0.z;
    double z1 = center_mode ? (p0.z + std::abs(height) * 0.5) : (p0.z + height);
    return MakeBoxResult(true, x0, y0, z0, x1, y1, z1);
}

BoxBoundsResult BoxGeometryBuilder::ComputeCube(const Vec3& p0, double side, bool center_mode)
{
    double s = std::abs(side);
    if (s < 1e-4) return BoxBoundsResult{};
    if (center_mode) {
        double h = s * 0.5;
        return MakeBoxResult(true, p0.x - h, p0.y - h, p0.z - h, p0.x + h, p0.y + h, p0.z + h);
    }
    return MakeBoxResult(true, p0.x, p0.y, p0.z, p0.x + s, p0.y + s, p0.z + s);
}

float BoxGeometryBuilder::ComputeHeightFromRay(
    const Vec3& anchor_xy, float base_z, const Vec3& ray_origin, const Vec3& ray_dir)
{
    // Closest point on vertical line L(s) = (anchor_xy.x, anchor_xy.y, base_z) + s*(0,0,1)
    // to mouse ray R(t) = ray_origin + t*ray_dir.
    double wx = static_cast<double>(anchor_xy.x) - ray_origin.x;
    double wy = static_cast<double>(anchor_xy.y) - ray_origin.y;
    double wz = static_cast<double>(base_z) - ray_origin.z;

    double dx = ray_dir.x;
    double dy = ray_dir.y;
    double dz = ray_dir.z;

    double c = dx * dx + dy * dy + dz * dz;
    double b = dz; // u . d where u = (0,0,1)
    double denom = c - b * b; // dx*dx + dy*dy
    if (denom < 1e-8) {
        // Top-down view: ray is nearly parallel to Z axis
        return 0.0f;
    }

    double f = dx * wx + dy * wy + dz * wz;
    double e = wz; // u . w
    double s = (b * f - c * e) / denom;
    return static_cast<float>(s);
}

}} // namespace MyCAD::Commands
