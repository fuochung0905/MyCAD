#pragma once
#include <vector>
#include <string>
#include "ChangeDetector.h"

namespace MyCAD {
namespace Synchronization {

enum class ConflictPolicy {
    AcceptAutoCAD,
    KeepLocal,
    StrictError
};

struct ConflictRecord {
    std::string guid;
    uint32_t localRevision;
    uint32_t incomingRevision;
    std::string details;
};

/**
 * @brief Resolves concurrent modifications between CAD riêng and AutoCAD.
 */
class ConflictResolver {
public:
    static std::vector<ConflictRecord> resolveConflicts(
        std::vector<ChangeRecord>& changes,
        uint32_t lastSyncedRevision,
        ConflictPolicy policy
    ) {
        std::vector<ConflictRecord> conflicts;

        for (auto& chg : changes) {
            if (chg.type == ChangeType::Modified && chg.existingObject && chg.incomingObject) {
                // If local object was modified locally since last sync
                if (chg.existingObject->revision > lastSyncedRevision) {
                    ConflictRecord conf;
                    conf.guid = chg.guid;
                    conf.localRevision = chg.existingObject->revision;
                    conf.incomingRevision = chg.incomingObject->revision;
                    conf.details = "Concurrent modification: both CAD Core and AutoCAD modified " + chg.guid;
                    conflicts.push_back(conf);

                    if (policy == ConflictPolicy::KeepLocal) {
                        chg.type = ChangeType::Unchanged;
                        chg.description = "Conflict resolved: KeepLocal chosen";
                    }
                }
            }
        }
        return conflicts;
    }
};

} // namespace Synchronization
} // namespace MyCAD
