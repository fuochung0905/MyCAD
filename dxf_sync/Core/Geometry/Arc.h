#pragma once
#include "../CadObject.h"
#include <algorithm>
#include <cmath>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents a CAD ARC entity with center, radius, start and end angles (in degrees, CCW).
 */
class CadArc : public CadObject {
public:
    Point3D center;
    double radius = 1.0;
    double startAngleDeg = 0.0;
    double endAngleDeg = 360.0;
    Point3D normal = Point3D(0.0, 0.0, 1.0);

    CadArc() = default;
    CadArc(const Point3D& inCenter, double inRadius, double inStartDeg, double inEndDeg,
           const Point3D& inNormal = Point3D(0.0, 0.0, 1.0))
        : center(inCenter), radius(inRadius), startAngleDeg(inStartDeg), endAngleDeg(inEndDeg), normal(inNormal) {}

    CadObjectType getType() const override { return CadObjectType::Arc; }
    std::string getTypeName() const override { return "ARC"; }

    std::shared_ptr<CadObject> clone() const override {
        auto obj = std::make_shared<CadArc>(center, radius, startAngleDeg, endAngleDeg, normal);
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
        if (other.getType() != CadObjectType::Arc) return false;
        const auto& o = static_cast<const CadArc&>(other);
        return center.isClose(o.center, eps) &&
               (std::abs(radius - o.radius) <= eps) &&
               (std::abs(startAngleDeg - o.startAngleDeg) <= eps || std::abs(std::abs(startAngleDeg - o.startAngleDeg) - 360.0) <= eps) &&
               (std::abs(endAngleDeg - o.endAngleDeg) <= eps || std::abs(std::abs(endAngleDeg - o.endAngleDeg) - 360.0) <= eps);
    }

    void getBounds(Point3D& outMin, Point3D& outMax) const override {
        outMin = Point3D(center.x - radius, center.y - radius, center.z);
        outMax = Point3D(center.x + radius, center.y + radius, center.z);
    }
};

} // namespace Core
} // namespace MyCAD
