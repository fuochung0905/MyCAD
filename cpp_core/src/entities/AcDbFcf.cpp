// -*- coding: utf-8 -*-
#include "entities/AcDbFcf.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbFcf::boundingBox() const {
    AABB bb;
    float len = static_cast<float>(toleranceString.length() * height * 0.8f);
    bb.min_pt = position;
    bb.max_pt = position + Vec3(len, height, 0.0f);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbFcf::tessellate() const {
    CppMeshData m;
    float len = static_cast<float>(toleranceString.length() * height * 0.8f);
    Vec3 p0(0, 0, 0);
    Vec3 p1(len, 0, 0);
    Vec3 p2(len, height, 0);
    Vec3 p3(0, height, 0);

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

std::vector<std::pair<int, std::string>> AcDbFcf::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(1, toleranceString);
    codes.emplace_back(11, std::to_string(direction.x));
    codes.emplace_back(21, std::to_string(direction.y));
    codes.emplace_back(31, std::to_string(direction.z));
    return codes;
}

} // namespace MyCAD
