#include "DXFWriter.h"
#include "../../Core/Geometry/Line.h"
#include "../../Core/Geometry/Circle.h"
#include "../../Core/Geometry/Arc.h"
#include "../../Core/Geometry/Polyline.h"
#include <fstream>
#include <iomanip>
#include <sstream>

namespace MyCAD {
namespace Exchange {
namespace DXF {

std::string DXFWriter::toHex(uint32_t val) {
    std::ostringstream ss;
    ss << std::uppercase << std::hex << val;
    return ss.str();
}

bool DXFWriter::writeDatabase(
    const std::string& filepath,
    const Core::CadDatabase& database,
    const std::string& acadVer
) {
    std::ofstream ofs(filepath);
    if (!ofs.is_open()) return false;

    // Compute bounding box
    Core::Point3D extMin, extMax;
    database.computeExtents(extMin, extMax);

    uint32_t handleCounter = 0x30;

    auto writeGroup = [&](int code, const std::string& val) {
        ofs << std::setw(3) << code << "\n" << val << "\n";
    };
    auto writeInt = [&](int code, int val) {
        ofs << std::setw(3) << code << "\n" << val << "\n";
    };
    auto writeDouble = [&](int code, double val) {
        ofs << std::setw(3) << code << "\n" << std::fixed << std::setprecision(6) << val << "\n";
    };

    // ==========================================
    // 1. SECTION HEADER
    // ==========================================
    writeGroup(0, "SECTION");
    writeGroup(2, "HEADER");

    writeGroup(9, "$ACADVER");
    writeGroup(1, acadVer);

    writeGroup(9, "$HANDSEED");
    writeGroup(5, "FFFF");

    writeGroup(9, "$MEASUREMENT");
    writeInt(70, 1); // 1 = Metric (mm)

    writeGroup(9, "$EXTMIN");
    writeDouble(10, extMin.x);
    writeDouble(20, extMin.y);
    writeDouble(30, extMin.z);

    writeGroup(9, "$EXTMAX");
    writeDouble(10, extMax.x);
    writeDouble(20, extMax.y);
    writeDouble(30, extMax.z);

    writeGroup(0, "ENDSEC");

    // ==========================================
    // 2. SECTION TABLES
    // ==========================================
    writeGroup(0, "SECTION");
    writeGroup(2, "TABLES");

    // --- VPORT Table ---
    writeGroup(0, "TABLE");
    writeGroup(2, "VPORT");
    writeInt(70, 1);
    writeGroup(0, "VPORT");
    writeGroup(2, "*ACTIVE");
    writeInt(70, 0);
    writeDouble(10, (extMin.x + extMax.x) * 0.5);
    writeDouble(20, (extMin.y + extMax.y) * 0.5);
    writeDouble(40, std::max(10.0, (extMax.y - extMin.y) * 1.2));
    writeDouble(41, 1.6);
    writeGroup(0, "ENDTAB");

    // --- LTYPE Table ---
    writeGroup(0, "TABLE");
    writeGroup(2, "LTYPE");
    writeInt(70, 1);
    writeGroup(0, "LTYPE");
    writeGroup(2, "Continuous");
    writeInt(70, 0);
    writeGroup(3, "Solid line");
    writeInt(72, 65);
    writeInt(73, 0);
    writeDouble(40, 0.0);
    writeGroup(0, "ENDTAB");

    // --- LAYER Table ---
    auto layers = database.getAllLayers();
    writeGroup(0, "TABLE");
    writeGroup(2, "LAYER");
    writeInt(70, static_cast<int>(layers.size()));

    for (const auto& lay : layers) {
        writeGroup(0, "LAYER");
        writeGroup(5, toHex(++handleCounter));
        writeGroup(100, "AcDbSymbolTableRecord");
        writeGroup(100, "AcDbLayerTableRecord");
        writeGroup(2, lay->name);
        writeInt(70, lay->isFrozen ? 1 : 0);
        
        // Negative ACI means layer is turned OFF in AutoCAD
        int aciColor = lay->color;
        if (lay->isOff && aciColor > 0) aciColor = -aciColor;
        writeInt(62, aciColor);

        // Group 420: TrueColor (24-bit 0x00RRGGBB)
        if (lay->trueColor >= 0) {
            writeInt(420, lay->trueColor);
        }

        writeGroup(6, lay->linetype.empty() ? "Continuous" : lay->linetype);
    }
    writeGroup(0, "ENDTAB");

    // --- STYLE Table ---
    writeGroup(0, "TABLE");
    writeGroup(2, "STYLE");
    writeInt(70, 1);
    writeGroup(0, "STYLE");
    writeGroup(2, "STANDARD");
    writeInt(70, 0);
    writeDouble(40, 0.0);
    writeDouble(41, 1.0);
    writeDouble(50, 0.0);
    writeInt(71, 0);
    writeDouble(42, 2.5);
    writeGroup(3, "txt");
    writeGroup(4, "");
    writeGroup(0, "ENDTAB");

    // --- APPID Table (Crucial for AutoCAD XData!) ---
    writeGroup(0, "TABLE");
    writeGroup(2, "APPID");
    writeInt(70, 2);

    writeGroup(0, "APPID");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbSymbolTableRecord");
    writeGroup(100, "AcDbRegAppTableRecord");
    writeGroup(2, "ACAD");
    writeInt(70, 0);

    writeGroup(0, "APPID");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbSymbolTableRecord");
    writeGroup(100, "AcDbRegAppTableRecord");
    writeGroup(2, "MYCAD");
    writeInt(70, 0);

    writeGroup(0, "ENDTAB");
    writeGroup(0, "ENDSEC");

    // ==========================================
    // 3. SECTION BLOCKS
    // ==========================================
    writeGroup(0, "SECTION");
    writeGroup(2, "BLOCKS");

    // *MODEL_SPACE
    writeGroup(0, "BLOCK");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbEntity");
    writeGroup(8, "0");
    writeGroup(100, "AcDbBlockBegin");
    writeGroup(2, "*MODEL_SPACE");
    writeInt(70, 0);
    writeDouble(10, 0.0);
    writeDouble(20, 0.0);
    writeDouble(30, 0.0);
    writeGroup(3, "*MODEL_SPACE");
    writeGroup(1, "");
    writeGroup(0, "ENDBLK");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbEntity");
    writeGroup(8, "0");
    writeGroup(100, "AcDbBlockEnd");

    // *PAPER_SPACE
    writeGroup(0, "BLOCK");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbEntity");
    writeGroup(8, "0");
    writeGroup(100, "AcDbBlockBegin");
    writeGroup(2, "*PAPER_SPACE");
    writeInt(70, 0);
    writeDouble(10, 0.0);
    writeDouble(20, 0.0);
    writeDouble(30, 0.0);
    writeGroup(3, "*PAPER_SPACE");
    writeGroup(1, "");
    writeGroup(0, "ENDBLK");
    writeGroup(5, toHex(++handleCounter));
    writeGroup(100, "AcDbEntity");
    writeGroup(8, "0");
    writeGroup(100, "AcDbBlockEnd");

    writeGroup(0, "ENDSEC");

    // ==========================================
    // 4. SECTION ENTITIES
    // ==========================================
    writeGroup(0, "SECTION");
    writeGroup(2, "ENTITIES");

    auto objects = database.getAllObjects();
    for (const auto& obj : objects) {
        if (!obj) continue;

        std::string entityHandle = obj->handle.empty() ? toHex(++handleCounter) : obj->handle;
        obj->handle = entityHandle;

        // --- Case 1: LINE ---
        if (obj->getType() == Core::CadObjectType::Line) {
            const auto* line = static_cast<const Core::CadLine*>(obj.get());
            writeGroup(0, "LINE");
            writeGroup(5, entityHandle);
            writeGroup(100, "AcDbEntity");
            writeGroup(8, obj->layer.empty() ? "0" : obj->layer);
            if (obj->color != 256) writeInt(62, obj->color);
            if (obj->trueColor >= 0) writeInt(420, obj->trueColor);
            if (!obj->linetype.empty() && obj->linetype != "BYLAYER") writeGroup(6, obj->linetype);

            writeGroup(100, "AcDbLine");
            writeDouble(10, line->start.x);
            writeDouble(20, line->start.y);
            writeDouble(30, line->start.z);
            writeDouble(11, line->end.x);
            writeDouble(21, line->end.y);
            writeDouble(31, line->end.z);
        }
        // --- Case 2: CIRCLE ---
        else if (obj->getType() == Core::CadObjectType::Circle) {
            const auto* circle = static_cast<const Core::CadCircle*>(obj.get());
            writeGroup(0, "CIRCLE");
            writeGroup(5, entityHandle);
            writeGroup(100, "AcDbEntity");
            writeGroup(8, obj->layer.empty() ? "0" : obj->layer);
            if (obj->color != 256) writeInt(62, obj->color);
            if (obj->trueColor >= 0) writeInt(420, obj->trueColor);
            if (!obj->linetype.empty() && obj->linetype != "BYLAYER") writeGroup(6, obj->linetype);

            writeGroup(100, "AcDbCircle");
            writeDouble(10, circle->center.x);
            writeDouble(20, circle->center.y);
            writeDouble(30, circle->center.z);
            writeDouble(40, circle->radius);
        }
        // --- Case 3: ARC ---
        else if (obj->getType() == Core::CadObjectType::Arc) {
            const auto* arc = static_cast<const Core::CadArc*>(obj.get());
            writeGroup(0, "ARC");
            writeGroup(5, entityHandle);
            writeGroup(100, "AcDbEntity");
            writeGroup(8, obj->layer.empty() ? "0" : obj->layer);
            if (obj->color != 256) writeInt(62, obj->color);
            if (obj->trueColor >= 0) writeInt(420, obj->trueColor);
            if (!obj->linetype.empty() && obj->linetype != "BYLAYER") writeGroup(6, obj->linetype);

            writeGroup(100, "AcDbCircle");
            writeDouble(10, arc->center.x);
            writeDouble(20, arc->center.y);
            writeDouble(30, arc->center.z);
            writeDouble(40, arc->radius);

            writeGroup(100, "AcDbArc");
            writeDouble(50, arc->startAngleDeg);
            writeDouble(51, arc->endAngleDeg);
        }
        // --- Case 4: LWPOLYLINE ---
        else if (obj->getType() == Core::CadObjectType::Polyline) {
            const auto* poly = static_cast<const Core::CadPolyline*>(obj.get());
            writeGroup(0, "LWPOLYLINE");
            writeGroup(5, entityHandle);
            writeGroup(100, "AcDbEntity");
            writeGroup(8, obj->layer.empty() ? "0" : obj->layer);
            if (obj->color != 256) writeInt(62, obj->color);
            if (obj->trueColor >= 0) writeInt(420, obj->trueColor);
            if (!obj->linetype.empty() && obj->linetype != "BYLAYER") writeGroup(6, obj->linetype);

            writeGroup(100, "AcDbPolyline");
            writeInt(90, static_cast<int>(poly->vertices.size()));
            writeInt(70, poly->isClosed ? 1 : 0);
            writeDouble(38, poly->elevation);

            for (const auto& v : poly->vertices) {
                writeDouble(10, v.x);
                writeDouble(20, v.y);
                if (std::abs(v.bulge) > 1e-6) {
                    writeDouble(42, v.bulge);
                }
            }
        }

        // --- Embed AutoCAD Extended Entity Data (XData) ---
        if (obj->embedXData && !obj->guid.empty()) {
            writeGroup(1001, "MYCAD");
            writeGroup(1000, obj->guid);
            writeInt(1071, static_cast<int>(obj->revision));
        }
    }

    writeGroup(0, "ENDSEC");

    // ==========================================
    // 5. SECTION OBJECTS & EOF
    // ==========================================
    writeGroup(0, "SECTION");
    writeGroup(2, "OBJECTS");
    writeGroup(0, "ENDSEC");

    writeGroup(0, "EOF");
    return true;
}

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
