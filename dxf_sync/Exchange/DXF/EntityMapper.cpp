#include "EntityMapper.h"
#include "../../Core/Geometry/Line.h"
#include "../../Core/Geometry/Circle.h"
#include "../../Core/Geometry/Arc.h"
#include "../../Core/Geometry/Polyline.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

std::shared_ptr<Core::CadObject> EntityMapper::fromRawEntity(const RawEntity& raw) {
    std::shared_ptr<Core::CadObject> result = nullptr;

    // --- 1. Map LINE ---
    if (raw.type == "LINE") {
        Core::Point3D p1, p2;
        for (const auto& g : raw.groups) {
            if (g.code == 10) p1.x = g.asDouble();
            else if (g.code == 20) p1.y = g.asDouble();
            else if (g.code == 30) p1.z = g.asDouble();
            else if (g.code == 11) p2.x = g.asDouble();
            else if (g.code == 21) p2.y = g.asDouble();
            else if (g.code == 31) p2.z = g.asDouble();
        }
        result = std::make_shared<Core::CadLine>(p1, p2);
    }
    // --- 2. Map CIRCLE ---
    else if (raw.type == "CIRCLE") {
        Core::Point3D center;
        double radius = 1.0;
        for (const auto& g : raw.groups) {
            if (g.code == 10) center.x = g.asDouble();
            else if (g.code == 20) center.y = g.asDouble();
            else if (g.code == 30) center.z = g.asDouble();
            else if (g.code == 40) radius = g.asDouble();
        }
        result = std::make_shared<Core::CadCircle>(center, radius);
    }
    // --- 3. Map ARC ---
    else if (raw.type == "ARC") {
        Core::Point3D center;
        double radius = 1.0;
        double startDeg = 0.0;
        double endDeg = 360.0;
        for (const auto& g : raw.groups) {
            if (g.code == 10) center.x = g.asDouble();
            else if (g.code == 20) center.y = g.asDouble();
            else if (g.code == 30) center.z = g.asDouble();
            else if (g.code == 40) radius = g.asDouble();
            else if (g.code == 50) startDeg = g.asDouble();
            else if (g.code == 51) endDeg = g.asDouble();
        }
        result = std::make_shared<Core::CadArc>(center, radius, startDeg, endDeg);
    }
    // --- 4. Map LWPOLYLINE ---
    else if (raw.type == "LWPOLYLINE") {
        auto poly = std::make_shared<Core::CadPolyline>();
        double curX = 0.0, curY = 0.0, curBulge = 0.0;
        bool hasX = false, hasY = false;

        for (const auto& g : raw.groups) {
            if (g.code == 70) {
                poly->isClosed = (g.asInt() & 1) != 0;
            } else if (g.code == 38) {
                poly->elevation = g.asDouble();
            } else if (g.code == 10) {
                if (hasX && hasY) {
                    poly->addVertex(curX, curY, curBulge);
                    curBulge = 0.0;
                    hasY = false;
                }
                curX = g.asDouble();
                hasX = true;
            } else if (g.code == 20) {
                curY = g.asDouble();
                hasY = true;
            } else if (g.code == 42) {
                curBulge = g.asDouble();
            }
        }
        if (hasX && hasY) {
            poly->addVertex(curX, curY, curBulge);
        }
        result = poly;
    }

    if (!result) return nullptr;

    // Apply Common Object Model Properties
    result->handle = raw.handle;
    result->layer = raw.layer.empty() ? "0" : raw.layer;
    result->color = raw.color;
    result->trueColor = raw.trueColor;
    result->linetype = raw.linetype.empty() ? "BYLAYER" : raw.linetype;

    // Extract XData GUID and revision
    std::string guid = raw.getXDataString("MYCAD", 1000);
    int rev = raw.getXDataInt("MYCAD", 1071, 1);
    result->guid = guid;
    result->revision = static_cast<uint32_t>(rev > 0 ? rev : 1);

    return result;
}

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
