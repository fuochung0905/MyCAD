#pragma once
#include <string>
#include <vector>
#include <memory>
#include <unordered_set>
#include "../Core/CadDatabase.h"
#include "../Core/CadObject.h"
#include "SyncManifest.h"

namespace MyCAD {
namespace Synchronization {

enum class ChangeType {
    Unchanged,
    Modified,
    Added,
    Deleted
};

struct ChangeRecord {
    ChangeType type = ChangeType::Unchanged;
    std::string guid;
    bool isGeometryChanged = false;
    bool isPropertiesChanged = false;
    std::shared_ptr<Core::CadObject> existingObject;
    std::shared_ptr<Core::CadObject> incomingObject;
    std::string description;
};

/**
 * @brief Evaluates geometric and property differences between local database and imported AutoCAD objects.
 */
class ChangeDetector {
public:
    static std::vector<ChangeRecord> detectChanges(
        const Core::CadDatabase& localDb,
        const std::vector<std::shared_ptr<Core::CadObject>>& incomingObjects,
        const SyncManifest* manifest = nullptr,
        double eps = 1e-6
    ) {
        std::vector<ChangeRecord> changes;
        std::unordered_set<std::string> seenGuids;

        // 1. Evaluate incoming objects against local database
        for (const auto& inObj : incomingObjects) {
            if (!inObj) continue;

            if (inObj->guid.empty() || !localDb.containsGuid(inObj->guid)) {
                // Brand new object created in AutoCAD
                ChangeRecord rec;
                rec.type = ChangeType::Added;
                rec.guid = inObj->guid;
                rec.incomingObject = inObj;
                rec.description = "New entity created in AutoCAD (" + inObj->getTypeName() + ")";
                changes.push_back(rec);
                if (!inObj->guid.empty()) seenGuids.insert(inObj->guid);
            } else {
                // Object exists in local database -> check for changes
                seenGuids.insert(inObj->guid);
                auto existing = localDb.findByGuid(inObj->guid);

                bool geomDiff = !existing->isGeometryEqual(*inObj, eps);
                bool propDiff = !existing->isPropertiesEqual(*inObj);

                ChangeRecord rec;
                rec.guid = inObj->guid;
                rec.existingObject = existing;
                rec.incomingObject = inObj;
                rec.isGeometryChanged = geomDiff;
                rec.isPropertiesChanged = propDiff;

                if (geomDiff || propDiff) {
                    rec.type = ChangeType::Modified;
                    std::string desc = "Modified in AutoCAD:";
                    if (geomDiff) desc += " [Geometry]";
                    if (propDiff) desc += " [Properties]";
                    rec.description = desc;
                } else {
                    rec.type = ChangeType::Unchanged;
                    rec.description = "Identical geometry and properties";
                }
                changes.push_back(rec);
            }
        }

        // 2. Evaluate deletions (only if manifest confirms this DXF was a complete sync of exported set)
        if (manifest != nullptr && !manifest->exportedGuids.empty()) {
            for (const auto& expGuid : manifest->exportedGuids) {
                if (seenGuids.find(expGuid) == seenGuids.end() && localDb.containsGuid(expGuid)) {
                    ChangeRecord rec;
                    rec.type = ChangeType::Deleted;
                    rec.guid = expGuid;
                    rec.existingObject = localDb.findByGuid(expGuid);
                    rec.description = "Entity was deleted in AutoCAD (" + rec.existingObject->getTypeName() + ")";
                    changes.push_back(rec);
                }
            }
        }

        return changes;
    }
};

} // namespace Synchronization
} // namespace MyCAD
