#pragma once
#include <cmath>
#include <string>
#include <sstream>
#include <iomanip>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents a 3D coordinate point in CAD Cartesian space.
 */
struct Point3D {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    Point3D() = default;
    Point3D(double inX, double inY, double inZ = 0.0) : x(inX), y(inY), z(inZ) {}

    bool isClose(const Point3D& other, double eps = 1e-6) const {
        return (std::abs(x - other.x) <= eps) &&
               (std::abs(y - other.y) <= eps) &&
               (std::abs(z - other.z) <= eps);
    }

    double distanceTo(const Point3D& other) const {
        double dx = x - other.x;
        double dy = y - other.y;
        double dz = z - other.z;
        return std::sqrt(dx * dx + dy * dy + dz * dz);
    }

    Point3D operator+(const Point3D& o) const { return Point3D(x + o.x, y + o.y, z + o.z); }
    Point3D operator-(const Point3D& o) const { return Point3D(x - o.x, y - o.y, z - o.z); }
    Point3D operator*(double s) const { return Point3D(x * s, y * s, z * s); }
    Point3D operator/(double s) const { return Point3D(x / s, y / s, z / s); }

    std::string toString() const {
        std::ostringstream ss;
        ss << std::fixed << std::setprecision(6) << "(" << x << ", " << y << ", " << z << ")";
        return ss.str();
    }
};

} // namespace Core
} // namespace MyCAD
