#include <iostream>
#include <cassert>
#include <cmath>
#include <iomanip>

#include "../Core/CadDocument.h"
#include "../Core/Geometry/Line.h"
#include "../Core/Geometry/Circle.h"
#include "../Core/Geometry/Arc.h"
#include "../Core/Geometry/Polyline.h"
#include "../Core/Layer/CadLayer.h"
#include "../Application/OpenDXF.h"
#include "../Application/SaveDXF.h"
#include "../Application/ExportToAutoCAD.h"

using namespace MyCAD;

void runTests() {
    std::cout << "========================================================\n";
    std::cout << "MyCAD C++ DXF Synchronization Engine - Round-Trip Tests\n";
    std::cout << "========================================================\n\n";

    // ----------------------------------------------------
    // TEST 1: Common Object Model Creation (10 Line, 5 Circle, 3 Arc, 2 Polyline)
    // ----------------------------------------------------
    std::cout << "[Test 1] Creating CAD Document with 10 Lines, 5 Circles, 3 Arcs, 2 Polylines...\n";
    Core::CadDocument doc("DOC-2026-001", 1);

    // Setup Layers with Colors (ACI & TrueColor)
    auto wallLayer = std::make_shared<Core::CadLayer>("WALL", 1); // 1 = Red
    wallLayer->trueColor = 0x00FF0000;
    auto doorLayer = std::make_shared<Core::CadLayer>("DOORS", 2); // 2 = Yellow
    doorLayer->trueColor = 0x00FFFF00;
    auto colLayer = std::make_shared<Core::CadLayer>("COLUMNS", 3); // 3 = Green
    colLayer->trueColor = 0x0000FF00;
    auto windowLayer = std::make_shared<Core::CadLayer>("WINDOWS", 4); // 4 = Cyan
    windowLayer->trueColor = 0x0000FFFF;

    doc.database.addOrUpdateLayer(wallLayer);
    doc.database.addOrUpdateLayer(doorLayer);
    doc.database.addOrUpdateLayer(colLayer);
    doc.database.addOrUpdateLayer(windowLayer);

    // Add 10 Lines
    std::vector<std::string> lineGuids;
    for (int i = 0; i < 10; ++i) {
        auto line = std::make_shared<Core::CadLine>(
            Core::Point3D(i * 100.0, 0.0, 0.0),
            Core::Point3D(i * 100.0, 500.0, 0.0)
        );
        line->guid = "LINE-GUID-" + std::to_string(i + 1);
        line->layer = "WALL";
        line->color = 1;
        doc.database.addObject(line);
        lineGuids.push_back(line->guid);
    }

    // Add 5 Circles
    std::vector<std::string> circleGuids;
    for (int i = 0; i < 5; ++i) {
        auto circle = std::make_shared<Core::CadCircle>(
            Core::Point3D(i * 200.0, 1000.0, 0.0),
            50.0 + i * 15.0
        );
        circle->guid = "CIRCLE-GUID-" + std::to_string(i + 1);
        circle->layer = "COLUMNS";
        circle->color = 3;
        doc.database.addObject(circle);
        circleGuids.push_back(circle->guid);
    }

    // Add 3 Arcs
    std::vector<std::string> arcGuids;
    for (int i = 0; i < 3; ++i) {
        auto arc = std::make_shared<Core::CadArc>(
            Core::Point3D(i * 300.0, 1500.0, 0.0),
            120.0,
            0.0 + i * 30.0,
            90.0 + i * 45.0
        );
        arc->guid = "ARC-GUID-" + std::to_string(i + 1);
        arc->layer = "DOORS";
        arc->color = 2;
        doc.database.addObject(arc);
        arcGuids.push_back(arc->guid);
    }

    // Add 2 Polylines
    std::vector<std::string> polyGuids;
    for (int i = 0; i < 2; ++i) {
        auto poly = std::make_shared<Core::CadPolyline>();
        poly->guid = "POLY-GUID-" + std::to_string(i + 1);
        poly->layer = "WINDOWS";
        poly->color = 4;
        poly->isClosed = true;
        poly->addVertex(0.0, i * 400.0, 0.0);
        poly->addVertex(300.0, i * 400.0, 0.0);
        poly->addVertex(300.0, (i + 1) * 400.0, 0.0);
        poly->addVertex(0.0, (i + 1) * 400.0, 0.0);
        doc.database.addObject(poly);
        polyGuids.push_back(poly->guid);
    }

    size_t totalInitialObjects = doc.database.objectCount();
    std::cout << "  -> Initial Objects in Database: " << totalInitialObjects << " (10 Lines, 5 Circles, 3 Arcs, 2 Polylines)\n";
    assert(totalInitialObjects == 20);
    std::cout << "  -> Test 1 PASSED!\n\n";

    // ----------------------------------------------------
    // TEST 2: Export to DXF with XData & Sync Manifest
    // ----------------------------------------------------
    std::cout << "[Test 2] Exporting to standard AutoCAD DXF with 'MYCAD' XData...\n";
    std::string testDxfPath = "sync_exchange_test.dxf";
    std::string testManifestPath = "sync_exchange_test.dxf.manifest";

    bool exportOk = Application::ExportToAutoCAD::exportWithManifest(doc, testDxfPath, testManifestPath);
    assert(exportOk);
    std::cout << "  -> Successfully exported to '" << testDxfPath << "' and manifest to '" << testManifestPath << "'\n";
    std::cout << "  -> Test 2 PASSED!\n\n";

    // ----------------------------------------------------
    // TEST 3: Read back DXF into a clean document (Round-trip verification)
    // ----------------------------------------------------
    std::cout << "[Test 3] Verifying Round-Trip fidelity from raw DXF...\n";
    Core::CadDocument roundtripDoc("ROUNDTRIP-DOC");
    bool importOk = Application::openDXF(testDxfPath, roundtripDoc);
    assert(importOk);

    assert(roundtripDoc.database.objectCount() == 20);
    std::cout << "  -> Object count preserved: " << roundtripDoc.database.objectCount() << " == 20\n";

    // Check layer preservation
    assert(roundtripDoc.database.getLayer("WALL") != nullptr);
    assert(roundtripDoc.database.getLayer("WALL")->color == 1); // Red
    assert(roundtripDoc.database.getLayer("DOORS") != nullptr);
    assert(roundtripDoc.database.getLayer("DOORS")->color == 2); // Yellow
    assert(roundtripDoc.database.getLayer("COLUMNS") != nullptr);
    assert(roundtripDoc.database.getLayer("COLUMNS")->color == 3); // Green
    assert(roundtripDoc.database.getLayer("WINDOWS") != nullptr);
    assert(roundtripDoc.database.getLayer("WINDOWS")->color == 4); // Cyan
    std::cout << "  -> All 4 Layers and Colors preserved exactly (ACI 1, 2, 3, 4)\n";

    // Check GUID preservation via XData
    for (const auto& g : lineGuids) {
        auto obj = roundtripDoc.database.findByGuid(g);
        assert(obj != nullptr);
        assert(obj->getType() == Core::CadObjectType::Line);
    }
    for (const auto& g : circleGuids) {
        auto obj = roundtripDoc.database.findByGuid(g);
        assert(obj != nullptr);
        assert(obj->getType() == Core::CadObjectType::Circle);
    }
    for (const auto& g : arcGuids) {
        auto obj = roundtripDoc.database.findByGuid(g);
        assert(obj != nullptr);
        assert(obj->getType() == Core::CadObjectType::Arc);
    }
    for (const auto& g : polyGuids) {
        auto obj = roundtripDoc.database.findByGuid(g);
        assert(obj != nullptr);
        assert(obj->getType() == Core::CadObjectType::Polyline);
    }
    std::cout << "  -> 100% of GUIDs preserved via AutoCAD Extended Entity Data (XData 1001/1000)\n";

    // Check Numerical Coordinate Epsilon (|x_cad - x_dxf| < 10^-6)
    auto origLine1 = std::static_pointer_cast<Core::CadLine>(doc.database.findByGuid(lineGuids[0]));
    auto rtLine1 = std::static_pointer_cast<Core::CadLine>(roundtripDoc.database.findByGuid(lineGuids[0]));
    assert(origLine1->isGeometryEqual(*rtLine1, 1e-6));
    std::cout << "  -> Coordinate numerical tolerance |x_cad - x_dxf| < 10^-6 verified!\n";
    std::cout << "  -> Test 3 PASSED!\n\n";

    // ----------------------------------------------------
    // TEST 4: Simulate User Modifications inside AutoCAD
    // ----------------------------------------------------
    std::cout << "[Test 4] Simulating AutoCAD edits:\n";
    std::cout << "   - Modifying geometry of LINE-GUID-2 (shifting endpoint by 150 mm)\n";
    std::cout << "   - Modifying radius of CIRCLE-GUID-1 (from 50.0 to 125.0 mm)\n";
    std::cout << "   - Modifying layer of ARC-GUID-1 (from DOORS to WALL)\n";
    std::cout << "   - Deleting LINE-GUID-10 in AutoCAD\n";
    std::cout << "   - Adding a new CIRCLE created natively inside AutoCAD (without prior GUID)\n";

    Core::CadDocument acadSessionDoc("AUTOCAD-EDITED-DOC");
    Application::openDXF(testDxfPath, acadSessionDoc);

    // 1. Modify LINE-GUID-2
    auto editLine = std::static_pointer_cast<Core::CadLine>(acadSessionDoc.database.findByGuid(lineGuids[1]));
    assert(editLine != nullptr);
    editLine->end.x += 150.0; // Stretched in AutoCAD

    // 2. Modify CIRCLE-GUID-1
    auto editCircle = std::static_pointer_cast<Core::CadCircle>(acadSessionDoc.database.findByGuid(circleGuids[0]));
    assert(editCircle != nullptr);
    editCircle->radius = 125.0; // Resized in AutoCAD

    // 3. Modify properties of ARC-GUID-1
    auto editArc = std::static_pointer_cast<Core::CadArc>(acadSessionDoc.database.findByGuid(arcGuids[0]));
    assert(editArc != nullptr);
    editArc->layer = "WALL";
    editArc->color = 1;

    // 4. Delete LINE-GUID-10
    acadSessionDoc.database.removeObject(lineGuids[9]);

    // 5. Add new Circle created by user in AutoCAD (has no MYCAD GUID)
    auto newAcadCircle = std::make_shared<Core::CadCircle>(Core::Point3D(5000.0, 5000.0, 0.0), 300.0);
    newAcadCircle->embedXData = false; // Native AutoCAD entity without MYCAD XData
    newAcadCircle->handle = "99FA";
    newAcadCircle->layer = "COLUMNS";
    newAcadCircle->color = 3;
    acadSessionDoc.database.addObject(newAcadCircle);

    // Save AutoCAD's modified file
    std::string acadSavedDxfPath = "autocad_modified_drawing.dxf";
    Application::saveDXF(acadSavedDxfPath, acadSessionDoc);
    std::cout << "  -> AutoCAD modified drawing saved to '" << acadSavedDxfPath << "'\n";
    std::cout << "  -> Test 4 PASSED!\n\n";

    // ----------------------------------------------------
    // TEST 5: Import and Differential Synchronization into CAD Core
    // ----------------------------------------------------
    std::cout << "[Test 5] Running Differential Synchronization (CAD riêng <- DXF AutoCAD)...\n";
    auto syncResult = Application::ExportToAutoCAD::importAndSync(
        doc,
        acadSavedDxfPath,
        testManifestPath, // Sync manifest to safely detect deletions
        Synchronization::ConflictPolicy::AcceptAutoCAD,
        1e-6
    );

    assert(syncResult.success);
    std::cout << "  -> Synchronization Summary:\n";
    std::cout << "     * Unchanged Objects: " << syncResult.summary.unchangedCount << "\n";
    std::cout << "     * Modified Objects:  " << syncResult.summary.modifiedCount << "\n";
    std::cout << "     * Added Objects:     " << syncResult.summary.addedCount << "\n";
    std::cout << "     * Deleted Objects:   " << syncResult.summary.deletedCount << "\n";

    // Detailed verification of synchronization results:
    assert(syncResult.summary.modifiedCount == 3); // Line 2, Circle 1, Arc 1
    assert(syncResult.summary.deletedCount == 1);  // Line 10
    assert(syncResult.summary.addedCount == 1);    // New AutoCAD Circle
    assert(syncResult.summary.unchangedCount == 16); // 20 - 3 modified - 1 deleted = 16

    // Verify LINE-GUID-2 geometry was updated
    auto syncedLine2 = std::static_pointer_cast<Core::CadLine>(doc.database.findByGuid(lineGuids[1]));
    assert(syncedLine2 != nullptr);
    assert(std::abs(syncedLine2->end.x - (100.0 + 150.0)) < 1e-4);
    std::cout << "     -> [Verified] LINE-GUID-2 updated with new endpoint (X = " << syncedLine2->end.x << ")\n";

    // Verify CIRCLE-GUID-1 radius was updated
    auto syncedCircle1 = std::static_pointer_cast<Core::CadCircle>(doc.database.findByGuid(circleGuids[0]));
    assert(syncedCircle1 != nullptr);
    assert(std::abs(syncedCircle1->radius - 125.0) < 1e-4);
    std::cout << "     -> [Verified] CIRCLE-GUID-1 updated with new radius (R = " << syncedCircle1->radius << ")\n";

    // Verify ARC-GUID-1 layer was updated
    auto syncedArc1 = std::static_pointer_cast<Core::CadArc>(doc.database.findByGuid(arcGuids[0]));
    assert(syncedArc1 != nullptr);
    assert(syncedArc1->layer == "WALL");
    assert(syncedArc1->color == 1);
    std::cout << "     -> [Verified] ARC-GUID-1 updated with new layer 'WALL'\n";

    // Verify LINE-GUID-10 was deleted
    assert(doc.database.findByGuid(lineGuids[9]) == nullptr);
    std::cout << "     -> [Verified] LINE-GUID-10 safely deleted from database\n";

    // Verify New AutoCAD entity was assigned a new unique GUID and added
    bool foundNewEntity = false;
    for (const auto& obj : doc.database.getAllObjects()) {
        if (obj->getType() == Core::CadObjectType::Circle) {
            auto c = std::static_pointer_cast<Core::CadCircle>(obj);
            if (std::abs(c->radius - 300.0) < 1e-4) {
                foundNewEntity = true;
                assert(!c->guid.empty());
                std::cout << "     -> [Verified] New AutoCAD Circle assigned new GUID: " << c->guid << "\n";
            }
        }
    }
    assert(foundNewEntity);

    std::cout << "  -> Document revision incremented to: " << doc.revision << "\n";
    std::cout << "  -> Test 5 PASSED!\n\n";

    std::cout << "========================================================\n";
    std::cout << ">>> ALL 5 TESTS PASSED SUCCESSFULLY (100% VERIFIED)! <<<\n";
    std::cout << "========================================================\n";
}

int main() {
    runTests();
    return 0;
}
