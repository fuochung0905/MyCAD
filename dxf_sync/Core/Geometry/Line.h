#pragma once
#include "../CadObject.h"
#include <algorithm>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents a CAD LINE entity between start and end 3D coordinates.
 */
class CadLine : public CadObject {
public:
    Point3D start;
    Point3D end;

    CadLine() = default;
    CadLine(const Point3D& inStart, const Point3D& inEnd)
        : start(inStart), end(inEnd) {}

    CadObjectType getType() const override { return CadObjectType::Line; }
    std::string getTypeName() const override { return "LINE"; }

    std::shared_ptr<CadObject> clone() const override {
        auto obj = std::make_shared<CadLine>(start, end);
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
        if (other.getType() != CadObjectType::Line) return false;
        const auto& o = static_cast<const CadLine&>(other);
        // Direct matching or reversed direction matching
        bool direct = start.isClose(o.start, eps) && end.isClose(o.end, eps);
        bool reversed = start.isClose(o.end, eps) && end.isClose(o.start, eps);
        return direct || reversed;
    }

    void getBounds(Point3D& outMin, Point3D& outMax) const override {
        outMin.x = std::min(start.x, end.x);
        outMin.y = std::min(start.y, end.y);
        outMin.z = std::min(start.z, end.z);

        outMax.x = std::max(start.x, end.x);
        outMax.y = std::max(start.y, end.y);
        outMax.z = std::max(start.z, end.z);
    }

    double length() const {
        return start.distanceTo(end);
    }
};

} // namespace Core
} // namespace MyCAD
