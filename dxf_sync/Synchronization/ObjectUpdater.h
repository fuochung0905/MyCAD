#pragma once
#include "ChangeDetector.h"
#include "ObjectIdentity.h"
#include "../Core/CadDatabase.h"

namespace MyCAD {
namespace Synchronization {

struct UpdateSummary {
    size_t addedCount = 0;
    size_t modifiedCount = 0;
    size_t deletedCount = 0;
    size_t unchangedCount = 0;
};

/**
 * @brief Applies change records to the target CadDatabase.
 */
class ObjectUpdater {
public:
    static UpdateSummary applyChanges(
        Core::CadDatabase& database,
        const std::vector<ChangeRecord>& changes
    ) {
        UpdateSummary summary;

        for (const auto& chg : changes) {
            switch (chg.type) {
            case ChangeType::Added: {
                if (chg.incomingObject) {
                    auto newObj = chg.incomingObject->clone();
                    if (newObj->guid.empty()) {
                        newObj->guid = ObjectIdentity::generateGuid();
                    }
                    newObj->revision = 1;
                    database.addObject(newObj);
                    summary.addedCount++;
                }
                break;
            }
            case ChangeType::Modified: {
                if (chg.incomingObject && chg.existingObject) {
                    auto updated = chg.incomingObject->clone();
                    updated->guid = chg.existingObject->guid;
                    updated->revision = chg.existingObject->revision + 1;
                    database.updateObject(updated);
                    summary.modifiedCount++;
                }
                break;
            }
            case ChangeType::Deleted: {
                database.removeObject(chg.guid);
                summary.deletedCount++;
                break;
            }
            case ChangeType::Unchanged: {
                if (chg.incomingObject && chg.existingObject) {
                    // Update AutoCAD handle if it was reassigned
                    if (!chg.incomingObject->handle.empty()) {
                        chg.existingObject->handle = chg.incomingObject->handle;
                    }
                }
                summary.unchangedCount++;
                break;
            }
            }
        }

        return summary;
    }
};

} // namespace Synchronization
} // namespace MyCAD
