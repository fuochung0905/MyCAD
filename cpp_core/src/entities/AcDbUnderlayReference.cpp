// -*- coding: utf-8 -*-
#include "entities/AcDbUnderlayReference.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbUnderlayReference::boundingBox() const {
    AABB bb;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(100.0f * scale.x, 100.0f * scale.y, 0.0f);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbUnderlayReference::tessellate() const {
    CppMeshData m;
    Vec3 p0(0, 0, 0);
    Vec3 p1(100.0f * scale.x, 0, 0);
    Vec3 p2(100.0f * scale.x, 100.0f * scale.y, 0);
    Vec3 p3(0, 100.0f * scale.y, 0);
    push_vertex(m, p0);
    push_vertex(m, p1);
    push_vertex(m, p2);
    push_vertex(m, p3);
    push_edge(m, p0, p1);
    push_edge(m, p1, p2);
    push_edge(m, p2, p3);
    push_edge(m, p3, p0);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbUnderlayReference::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(1, filePath);
    codes.emplace_back(2, itemKey);
    codes.emplace_back(41, std::to_string(scale.x));
    codes.emplace_back(42, std::to_string(scale.y));
    codes.emplace_back(43, std::to_string(scale.z));
    codes.emplace_back(50, std::to_string(rotationDeg));
    return codes;
}

} // namespace MyCAD
