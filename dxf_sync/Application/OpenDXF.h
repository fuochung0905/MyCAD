#pragma once
#include <string>
#include "../Core/CadDocument.h"
#include "../Exchange/DXF/DXFImporter.h"

namespace MyCAD {
namespace Application {

inline bool openDXF(const std::string& path, Core::CadDocument& doc) {
    return Exchange::DXF::DXFImporter::importToDocument(path, doc);
}

} // namespace Application
} // namespace MyCAD
