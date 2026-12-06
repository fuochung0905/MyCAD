#pragma once
#include "../CadObject.h"
#include <vector>
#include <algorithm>
#include <cmath>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents a vertex in a 2D lightweight polyline with optional arc bulge.
 */
struct PolylineVertex {
    double x = 0.0;
    double y = 0.0;
    double bulge = 0.0; // tan(included_angle / 4)

    PolylineVertex() = default;
    PolylineVertex(double inX, double inY, double inBulge = 0.0)
        : x(inX), y(inY), bulge(inBulge) {}

    bool isClose(const PolylineVertex& o, double eps = 1e-6) const {
        return (std::abs(x - o.x) <= eps) &&
               (std::abs(y - o.y) <= eps) &&
               (std::abs(bulge - o.bulge) <= eps);
    }
};

/**
 * @brief Represents a CAD LWPOLYLINE entity with sequential vertices, elevation, and closed status.
 */
class CadPolyline : public CadObject {
public:
    std::vector<PolylineVertex> vertices;
    double elevation = 0.0;
    bool isClosed = false;

    CadPolyline() = default;

    CadObjectType getType() const override { return CadObjectType::Polyline; }
    std::string getTypeName() const override { return "LWPOLYLINE"; }

    void addVertex(double x, double y, double bulge = 0.0) {
        vertices.emplace_back(x, y, bulge);
    }

    std::shared_ptr<CadObject> clone() const override {
        auto obj = std::make_shared<CadPolyline>();
        obj->vertices = vertices;
        obj->elevation = elevation;
        obj->isClosed = isClosed;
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
        if (other.getType() != CadObjectType::Polyline) return false;
        const auto& o = static_cast<const CadPolyline&>(other);
        if (isClosed != o.isClosed) return false;
        if (std::abs(elevation - o.elevation) > eps) return false;
        if (vertices.size() != o.vertices.size()) return false;

        for (size_t i = 0; i < vertices.size(); ++i) {
            if (!vertices[i].isClose(o.vertices[i], eps)) return false;
        }
        return true;
    }

    void getBounds(Point3D& outMin, Point3D& outMax) const override {
        if (vertices.empty()) {
            outMin = Point3D(0, 0, elevation);
            outMax = Point3D(0, 0, elevation);
            return;
        }
        outMin.x = vertices[0].x;
        outMin.y = vertices[0].y;
        outMin.z = elevation;
        outMax = outMin;

        for (const auto& v : vertices) {
            outMin.x = std::min(outMin.x, v.x);
            outMin.y = std::min(outMin.y, v.y);
            outMax.x = std::max(outMax.x, v.x);
            outMax.y = std::max(outMax.y, v.y);
        }
    }
};

} // namespace Core
} // namespace MyCAD
