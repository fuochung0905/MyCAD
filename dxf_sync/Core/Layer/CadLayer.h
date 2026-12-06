#pragma once
#include <string>

namespace MyCAD {
namespace Core {

/**
 * @brief Represents an AutoCAD-compatible Layer table definition.
 */
class CadLayer {
public:
    std::string name = "0";
    int color = 7;           // ACI Color Index (1-255, 7=White/Black)
    int trueColor = -1;      // 24-bit RGB (0x00RRGGBB) or -1 if using ACI
    bool isOff = false;      // Layer visibility state
    bool isFrozen = false;   // Frozen state (suppresses rendering & selection)
    bool isLocked = false;   // Locked against edits
    std::string linetype = "Continuous";
    double lineweight = 0.0; // mm (e.g. 0.25)

    CadLayer() = default;
    CadLayer(const std::string& inName, int inColor = 7, const std::string& inLinetype = "Continuous")
        : name(inName), color(inColor), linetype(inLinetype) {}

    bool isVisible() const {
        return !isOff && !isFrozen;
    }
};

} // namespace Core
} // namespace MyCAD
