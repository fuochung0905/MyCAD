#pragma once
#include <string>
#include <vector>
#include <memory>
#include "../../Core/CadDatabase.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief High-performance DXF Exporter generating standard AutoCAD R2010 (AC1024) compliant files.
 * Registers APPID "MYCAD" and embeds GUID identity in entity Extended Data (XData 1001 / 1000).
 */
class DXFWriter {
public:
    static bool writeDatabase(
        const std::string& filepath,
        const Core::CadDatabase& database,
        const std::string& acadVer = "AC1024"
    );

private:
    static std::string toHex(uint32_t val);
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
