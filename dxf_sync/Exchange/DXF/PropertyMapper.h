#pragma once
#include <memory>
#include "DXFReader.h"
#include "../../Core/Layer/CadLayer.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief Maps layers, colors, and linetypes between DXF and CAD Core.
 */
class PropertyMapper {
public:
    static std::shared_ptr<Core::CadLayer> fromRawLayer(const RawLayer& raw) {
        auto layer = std::make_shared<Core::CadLayer>(raw.name, std::abs(raw.color), raw.linetype);
        layer->trueColor = raw.trueColor;
        layer->isOff = (raw.color < 0);
        layer->isFrozen = (raw.flags & 1) != 0;
        layer->isLocked = (raw.flags & 4) != 0;
        return layer;
    }

    static int rgbToTrueColor(int r, int g, int b) {
        return ((r & 0xFF) << 16) | ((g & 0xFF) << 8) | (b & 0xFF);
    }

    static void trueColorToRgb(int tc, int& r, int& g, int& b) {
        r = (tc >> 16) & 0xFF;
        g = (tc >> 8) & 0xFF;
        b = tc & 0xFF;
    }
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
