#pragma once
#include <string>
#include <vector>
#include <memory>
#include "../../Core/CadDatabase.h"
#include "../../Core/CadDocument.h"
#include "DXFReader.h"
#include "EntityMapper.h"
#include "PropertyMapper.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief High-level importer reading DXF files and constructing CadDatabase entities.
 */
class DXFImporter {
public:
    static bool importToDatabase(
        const std::string& filepath,
        Core::CadDatabase& database,
        std::vector<std::shared_ptr<Core::CadObject>>* outObjectsList = nullptr
    ) {
        DXFReader reader;
        if (!reader.parseFile(filepath)) {
            return false;
        }

        // 1. Import Layers
        for (const auto& rawLay : reader.layers) {
            auto layer = PropertyMapper::fromRawLayer(rawLay);
            database.addOrUpdateLayer(layer);
        }

        // 2. Import Entities
        for (const auto& rawEnt : reader.entities) {
            auto obj = EntityMapper::fromRawEntity(rawEnt);
            if (obj) {
                database.addObject(obj);
                if (outObjectsList) {
                    outObjectsList->push_back(obj);
                }
            }
        }

        return true;
    }

    static bool importToDocument(
        const std::string& filepath,
        Core::CadDocument& document
    ) {
        document.database.clear();
        document.filepath = filepath;
        return importToDatabase(filepath, document.database);
    }
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
