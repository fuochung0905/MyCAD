#define DXF_SYNC_EXPORTS
#include "dxf_sync_c_api.h"
#include "../Core/CadDocument.h"
#include "../Core/Geometry/Line.h"
#include "../Core/Geometry/Circle.h"
#include "../Core/Geometry/Arc.h"
#include "../Core/Geometry/Polyline.h"
#include "../Application/ExportToAutoCAD.h"

using namespace MyCAD;

extern "C" {

CadDocHandle cad_sync_create_document(const char* docId, unsigned int revision) {
    std::string id = (docId && *docId) ? docId : "DOC-MYCAD-001";
    auto* doc = new Core::CadDocument(id, revision);
    return static_cast<CadDocHandle>(doc);
}

void cad_sync_destroy_document(CadDocHandle handle) {
    if (handle) {
        auto* doc = static_cast<Core::CadDocument*>(handle);
        delete doc;
    }
}

int cad_sync_add_layer(CadDocHandle handle, const char* name, int color, int trueColor, const char* linetype) {
    if (!handle || !name) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    auto lay = std::make_shared<Core::CadLayer>(name, color, linetype ? linetype : "Continuous");
    lay->trueColor = trueColor;
    doc->database.addOrUpdateLayer(lay);
    return 1;
}

int cad_sync_add_line(CadDocHandle handle, const char* guid, const char* layer, int color,
                      double x1, double y1, double z1, double x2, double y2, double z2) {
    if (!handle) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    auto line = std::make_shared<Core::CadLine>(Core::Point3D(x1, y1, z1), Core::Point3D(x2, y2, z2));
    if (guid && *guid) line->guid = guid;
    if (layer && *layer) line->layer = layer;
    line->color = color;
    return doc->database.addObject(line) ? 1 : 0;
}

int cad_sync_add_circle(CadDocHandle handle, const char* guid, const char* layer, int color,
                        double cx, double cy, double cz, double radius) {
    if (!handle) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    auto circle = std::make_shared<Core::CadCircle>(Core::Point3D(cx, cy, cz), radius);
    if (guid && *guid) circle->guid = guid;
    if (layer && *layer) circle->layer = layer;
    circle->color = color;
    return doc->database.addObject(circle) ? 1 : 0;
}

int cad_sync_add_arc(CadDocHandle handle, const char* guid, const char* layer, int color,
                     double cx, double cy, double cz, double radius, double startAngle, double endAngle) {
    if (!handle) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    auto arc = std::make_shared<Core::CadArc>(Core::Point3D(cx, cy, cz), radius, startAngle, endAngle);
    if (guid && *guid) arc->guid = guid;
    if (layer && *layer) arc->layer = layer;
    arc->color = color;
    return doc->database.addObject(arc) ? 1 : 0;
}

int cad_sync_export_dxf(CadDocHandle handle, const char* dxfPath, const char* manifestPath) {
    if (!handle || !dxfPath) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    std::string mPath = manifestPath ? manifestPath : "";
    return Application::ExportToAutoCAD::exportWithManifest(*doc, dxfPath, mPath) ? 1 : 0;
}

CadSyncStats cad_sync_import_and_diff(CadDocHandle handle, const char* dxfPath, const char* manifestPath, int conflictPolicy) {
    CadSyncStats stats = {0, 0, 0, 0, 0};
    if (!handle || !dxfPath) return stats;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    std::string mPath = manifestPath ? manifestPath : "";

    auto policy = Synchronization::ConflictPolicy::AcceptAutoCAD;
    if (conflictPolicy == 1) policy = Synchronization::ConflictPolicy::KeepLocal;
    else if (conflictPolicy == 2) policy = Synchronization::ConflictPolicy::StrictError;

    auto res = Application::ExportToAutoCAD::importAndSync(*doc, dxfPath, mPath, policy);
    if (res.success) {
        stats.success = 1;
        stats.unchangedCount = static_cast<int>(res.summary.unchangedCount);
        stats.modifiedCount = static_cast<int>(res.summary.modifiedCount);
        stats.addedCount = static_cast<int>(res.summary.addedCount);
        stats.deletedCount = static_cast<int>(res.summary.deletedCount);
    }
    return stats;
}

int cad_sync_get_object_count(CadDocHandle handle) {
    if (!handle) return 0;
    auto* doc = static_cast<Core::CadDocument*>(handle);
    return static_cast<int>(doc->database.objectCount());
}

}
