#pragma once
#include <string>
#include <memory>
#include "Geometry/Point.h"

namespace MyCAD {
namespace Core {

enum class CadObjectType {
    Line,
    Circle,
    Arc,
    Polyline,
    Text,
    Unknown
};

/**
 * @brief Polymorphic base class for all CAD entities in the Common Object Model.
 */
class CadObject {
public:
    std::string guid;               // Primary ID in custom CAD (UUID / App GUID)
    std::string handle;             // Entity handle in AutoCAD (e.g. "6A")
    std::string layer = "0";        // Layer association
    int color = 256;                // 256=BYLAYER, 0=BYBLOCK, 1-255=ACI
    int trueColor = -1;             // 24-bit RGB or -1
    std::string linetype = "BYLAYER";
    double lineweight = -1.0;       // -1.0=BYLAYER
    bool visible = true;
    bool embedXData = true;         // True if XData should be written to DXF
    uint32_t revision = 1;          // Object revision counter for change & conflict detection

    virtual ~CadObject() = default;

    virtual CadObjectType getType() const = 0;
    virtual std::string getTypeName() const = 0;
    virtual std::shared_ptr<CadObject> clone() const = 0;
    virtual bool isGeometryEqual(const CadObject& other, double eps = 1e-6) const = 0;
    virtual void getBounds(Point3D& outMin, Point3D& outMax) const = 0;

    virtual bool isPropertiesEqual(const CadObject& other) const {
        return (layer == other.layer) &&
               (color == other.color) &&
               (trueColor == other.trueColor) &&
               (linetype == other.linetype) &&
               (visible == other.visible) &&
               (std::abs(lineweight - other.lineweight) < 1e-4);
    }
};

} // namespace Core
} // namespace MyCAD
