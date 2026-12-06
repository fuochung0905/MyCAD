// -*- coding: utf-8 -*-
#include "entities/AcDbLeader.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbLeader::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbLeader::tessellate() const {
    CppMeshData m;
    if (vertices.size() < 2) return m;
    for (const auto& v : vertices) push_vertex(m, v);
    for (size_t i = 0; i < vertices.size() - 1; ++i) {
        push_edge(m, vertices[i], vertices[i + 1]);
    }
    Vec3 dir = (vertices[1] - vertices[0]).normalized();
    Vec3 perp(-dir.y * arrowSize * 0.4f, dir.x * arrowSize * 0.4f, 0.0f);
    Vec3 arrowBase = vertices[0] + dir * arrowSize;
    push_edge(m, vertices[0], arrowBase + perp);
    push_edge(m, vertices[0], arrowBase - perp);
    push_edge(m, arrowBase + perp, arrowBase - perp);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbLeader::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(76, std::to_string(vertices.size()));
    for (const auto& v : vertices) {
        codes.emplace_back(10, std::to_string(v.x));
        codes.emplace_back(20, std::to_string(v.y));
        codes.emplace_back(30, std::to_string(v.z));
    }
    if (!text.empty()) codes.emplace_back(3, text);
    return codes;
}

} // namespace MyCAD
