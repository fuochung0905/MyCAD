#pragma once
#include "../CadObject.h"
#include <algorithm>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents a CAD CIRCLE entity with center, radius, and extrusion vector.
 */
class CadCircle : public CadObject {
public:
    Point3D center;
    double radius = 1.0;
    Point3D normal = Point3D(0.0, 0.0, 1.0);

    CadCircle() = default;
    CadCircle(const Point3D& inCenter, double inRadius, const Point3D& inNormal = Point3D(0.0, 0.0, 1.0))
        : center(inCenter), radius(inRadius), normal(inNormal) {}

    CadObjectType getType() const override { return CadObjectType::Circle; }
    std::string getTypeName() const override { return "CIRCLE"; }

    std::shared_ptr<CadObject> clone() const override {
        auto obj = std::make_shared<CadCircle>(center, radius, normal);
        obj->guid = guid;
        obj->handle = handle;
        obj->layer = layer;
        obj->color = color;
        obj->trueColor = trueColor;
        obj->linetype = linetype;
        obj->lineweight = lineweight;
        obj->visible = visible;
        obj->embedXData = embedXData;
        obj->revision = revision;
        return obj;
    }

    bool isGeometryEqual(const CadObject& other, double eps = 1e-6) const override {
        if (other.getType() != CadObjectType::Circle) return false;
        const auto& o = static_cast<const CadCircle&>(other);
        return center.isClose(o.center, eps) && (std::abs(radius - o.radius) <= eps);
    }

    void getBounds(Point3D& outMin, Point3D& outMax) const override {
        outMin = Point3D(center.x - radius, center.y - radius, center.z);
        outMax = Point3D(center.x + radius, center.y + radius, center.z);
    }
};

} // namespace Core
} // namespace MyCAD
