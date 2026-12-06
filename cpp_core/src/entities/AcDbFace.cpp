// -*- coding: utf-8 -*-
#include "entities/AcDbFace.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbFace::boundingBox() const {
    AABB bb;
    std::vector<Vec3> pts = {pt0 + position, pt1 + position, pt2 + position, pt3 + position};
    bb.min_pt = Vec3(1e9f, 1e9f, 1e9f);
    bb.max_pt = Vec3(-1e9f, -1e9f, -1e9f);
    for (const auto& p : pts) {
        bb.min_pt.x = std::min(bb.min_pt.x, p.x);
        bb.min_pt.y = std::min(bb.min_pt.y, p.y);
        bb.min_pt.z = std::min(bb.min_pt.z, p.z);
        bb.max_pt.x = std::max(bb.max_pt.x, p.x);
        bb.max_pt.y = std::max(bb.max_pt.y, p.y);
        bb.max_pt.z = std::max(bb.max_pt.z, p.z);
    }
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbFace::tessellate() const {
    CppMeshData m;
    push_vertex(m, pt0);
    push_vertex(m, pt1);
    push_vertex(m, pt2);
    push_vertex(m, pt3);

    push_triangle(m, 0, 1, 2);
    push_triangle(m, 0, 2, 3);

    if (edge1Visible) push_edge(m, pt0, pt1);
    if (edge2Visible) push_edge(m, pt1, pt2);
    if (edge3Visible) push_edge(m, pt2, pt3);
    if (edge4Visible) push_edge(m, pt3, pt0);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbFace::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(pt0.x));
    codes.emplace_back(20, std::to_string(pt0.y));
    codes.emplace_back(30, std::to_string(pt0.z));
    codes.emplace_back(11, std::to_string(pt1.x));
    codes.emplace_back(21, std::to_string(pt1.y));
    codes.emplace_back(31, std::to_string(pt1.z));
    codes.emplace_back(12, std::to_string(pt2.x));
    codes.emplace_back(22, std::to_string(pt2.y));
    codes.emplace_back(32, std::to_string(pt2.z));
    codes.emplace_back(13, std::to_string(pt3.x));
    codes.emplace_back(23, std::to_string(pt3.y));
    codes.emplace_back(33, std::to_string(pt3.z));

    int invisFlags = 0;
    if (!edge1Visible) invisFlags |= 1;
    if (!edge2Visible) invisFlags |= 2;
    if (!edge3Visible) invisFlags |= 4;
    if (!edge4Visible) invisFlags |= 8;
    codes.emplace_back(70, std::to_string(invisFlags));
    return codes;
}

} // namespace MyCAD
