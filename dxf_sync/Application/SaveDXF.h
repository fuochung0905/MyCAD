#pragma once
#include <string>
#include "../Core/CadDocument.h"
#include "../Exchange/DXF/DXFExporter.h"

namespace MyCAD {
namespace Application {

inline bool saveDXF(const std::string& path, Core::CadDocument& doc) {
    return Exchange::DXF::DXFExporter::exportDocument(path, doc);
}

} // namespace Application
} // namespace MyCAD
