// -*- coding: utf-8 -*-
#include "entities/AcDbXline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbXline::boundingBox() const {
    AABB bb;
    Vec3 p0 = basePoint + position - direction * (length * 0.5f);
    Vec3 p1 = basePoint + position + direction * (length * 0.5f);
    bb.min_pt.x = std::min(p0.x, p1.x);
    bb.min_pt.y = std::min(p0.y, p1.y);
    bb.min_pt.z = std::min(p0.z, p1.z);
    bb.max_pt.x = std::max(p0.x, p1.x);
    bb.max_pt.y = std::max(p0.y, p1.y);
    bb.max_pt.z = std::max(p0.z, p1.z);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbXline::tessellate() const {
    CppMeshData m;
    Vec3 p0 = basePoint - direction * (length * 0.5f);
    Vec3 p1 = basePoint + direction * (length * 0.5f);
    push_vertex(m, p0);
    push_vertex(m, p1);
    push_edge(m, p0, p1);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbXline::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(basePoint.x));
    codes.emplace_back(20, std::to_string(basePoint.y));
    codes.emplace_back(30, std::to_string(basePoint.z));
    codes.emplace_back(11, std::to_string(direction.x));
    codes.emplace_back(21, std::to_string(direction.y));
    codes.emplace_back(31, std::to_string(direction.z));
    return codes;
}

} // namespace MyCAD
