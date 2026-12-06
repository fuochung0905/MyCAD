// -*- coding: utf-8 -*-
#include "entities/AcDbDimension.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbDimension::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbDimension::tessellate() const {
    CppMeshData m;
    push_vertex(m, p1);
    push_vertex(m, p2);
    push_vertex(m, dimPoint);
    push_edge(m, p1, dimPoint);
    push_edge(m, p2, dimPoint);
    push_edge(m, p1, p2);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbDimension::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(2, dimensionStyle);
    codes.emplace_back(10, std::to_string(dimPoint.x));
    codes.emplace_back(20, std::to_string(dimPoint.y));
    codes.emplace_back(30, std::to_string(dimPoint.z));
    codes.emplace_back(11, std::to_string(textPosition.x));
    codes.emplace_back(21, std::to_string(textPosition.y));
    codes.emplace_back(31, std::to_string(textPosition.z));
    codes.emplace_back(13, std::to_string(p1.x));
    codes.emplace_back(23, std::to_string(p1.y));
    codes.emplace_back(33, std::to_string(p1.z));
    codes.emplace_back(14, std::to_string(p2.x));
    codes.emplace_back(24, std::to_string(p2.y));
    codes.emplace_back(34, std::to_string(p2.z));
    codes.emplace_back(42, std::to_string(measurement));
    if (!text.empty()) codes.emplace_back(1, text);
    return codes;
}

} // namespace MyCAD
