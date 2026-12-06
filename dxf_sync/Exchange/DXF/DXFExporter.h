#pragma once
#include <string>
#include <vector>
#include "../../Core/CadDatabase.h"
#include "../../Core/CadDocument.h"
#include "DXFWriter.h"
#include "../../Synchronization/ObjectIdentity.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief High-level exporter exporting CadDatabase or CadDocument to DXF format with XData GUID identities.
 */
class DXFExporter {
public:
    static bool exportDatabase(
        const std::string& filepath,
        Core::CadDatabase& database,
        const std::string& acadVer = "AC1024"
    ) {
        // Ensure all objects have valid GUIDs before exporting to AutoCAD
        for (auto& obj : database.getAllObjects()) {
            if (obj->guid.empty()) {
                obj->guid = Synchronization::ObjectIdentity::generateGuid();
            }
        }
        return DXFWriter::writeDatabase(filepath, database, acadVer);
    }

    static bool exportDocument(
        const std::string& filepath,
        Core::CadDocument& document,
        const std::string& acadVer = "AC1024"
    ) {
        document.filepath = filepath;
        return exportDatabase(filepath, document.database, acadVer);
    }
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
