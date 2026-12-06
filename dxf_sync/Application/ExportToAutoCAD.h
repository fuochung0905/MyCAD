#pragma once
#include <string>
#include <vector>
#include <memory>
#include "../Core/CadDocument.h"
#include "../Exchange/DXF/DXFExporter.h"
#include "../Exchange/DXF/DXFReader.h"
#include "../Exchange/DXF/EntityMapper.h"
#include "../Exchange/DXF/PropertyMapper.h"
#include "../Synchronization/ObjectIdentity.h"
#include "../Synchronization/SyncManifest.h"
#include "../Synchronization/ChangeDetector.h"
#include "../Synchronization/ConflictResolver.h"
#include "../Synchronization/ObjectUpdater.h"

namespace MyCAD {
namespace Application {

struct SyncResult {
    bool success = false;
    std::string errorMessage;
    Synchronization::UpdateSummary summary;
    std::vector<Synchronization::ChangeRecord> changes;
    std::vector<Synchronization::ConflictRecord> conflicts;
};

/**
 * @brief Manages bidirectional round-trip data exchange and differential synchronization with AutoCAD via DXF.
 */
class ExportToAutoCAD {
public:
    /**
     * @brief Exports CAD document for AutoCAD editing, embedding XData GUIDs and creating a sync manifest.
     */
    static bool exportWithManifest(
        Core::CadDocument& doc,
        const std::string& dxfPath,
        const std::string& manifestPath = ""
    ) {
        // Ensure all entities have GUIDs
        for (auto& obj : doc.database.getAllObjects()) {
            if (obj->guid.empty()) {
                obj->guid = Synchronization::ObjectIdentity::generateGuid();
            }
        }

        // Write DXF
        if (!Exchange::DXF::DXFExporter::exportDocument(dxfPath, doc)) {
            return false;
        }

        // Save Manifest
        std::string mPath = manifestPath.empty() ? (dxfPath + ".manifest") : manifestPath;
        Synchronization::SyncManifest manifest;
        manifest.documentId = doc.documentId;
        manifest.revision = doc.revision;
        manifest.exportedGuids = doc.database.getAllGuids();
        manifest.saveToFile(mPath);

        return true;
    }

    /**
     * @brief Imports edited DXF from AutoCAD and synchronizes differences into the target CadDocument.
     */
    static SyncResult importAndSync(
        Core::CadDocument& doc,
        const std::string& dxfPath,
        const std::string& manifestPath = "",
        Synchronization::ConflictPolicy policy = Synchronization::ConflictPolicy::AcceptAutoCAD,
        double epsilon = 1e-6
    ) {
        SyncResult result;

        // 1. Parse DXF
        Exchange::DXF::DXFReader reader;
        if (!reader.parseFile(dxfPath)) {
            result.success = false;
            result.errorMessage = "Failed to parse DXF file: " + dxfPath;
            return result;
        }

        // 2. Synchronize Layers
        for (const auto& rawLay : reader.layers) {
            auto layer = Exchange::DXF::PropertyMapper::fromRawLayer(rawLay);
            doc.database.addOrUpdateLayer(layer);
        }

        // 3. Map Entities
        std::vector<std::shared_ptr<Core::CadObject>> incomingObjects;
        for (const auto& rawEnt : reader.entities) {
            auto obj = Exchange::DXF::EntityMapper::fromRawEntity(rawEnt);
            if (obj) {
                incomingObjects.push_back(obj);
            }
        }

        // 4. Load Manifest (if available)
        std::string mPath = manifestPath.empty() ? (dxfPath + ".manifest") : manifestPath;
        Synchronization::SyncManifest manifest;
        bool hasManifest = Synchronization::SyncManifest::loadFromFile(mPath, manifest);

        // 5. Detect Changes
        result.changes = Synchronization::ChangeDetector::detectChanges(
            doc.database,
            incomingObjects,
            hasManifest ? &manifest : nullptr,
            epsilon
        );

        // 6. Resolve Conflicts
        result.conflicts = Synchronization::ConflictResolver::resolveConflicts(
            result.changes,
            manifest.revision,
            policy
        );

        // 7. Apply Updates
        result.summary = Synchronization::ObjectUpdater::applyChanges(doc.database, result.changes);

        // Increment document revision
        doc.incrementRevision();
        result.success = true;
        return result;
    }
};

} // namespace Application
} // namespace MyCAD
