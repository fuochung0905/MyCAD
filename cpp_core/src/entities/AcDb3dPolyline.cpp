// -*- coding: utf-8 -*-
#include "entities/AcDb3dPolyline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

Vec3 AcDb3dPolyline::getPointAtParam(float param) const {
    if (vertices.empty()) return position;
    if (vertices.size() == 1) return vertices[0] + position;

    float t = std::max(0.0f, param);
    size_t maxSeg = closed ? vertices.size() : vertices.size() - 1;
    if (maxSeg == 0) return vertices[0] + position;

    size_t i = std::min(static_cast<size_t>(t), maxSeg - 1);
    float localT = t - static_cast<float>(i);
    size_t nextI = (i + 1) % vertices.size();

    Vec3 p0 = vertices[i];
    Vec3 p1 = vertices[nextI];
    return (p0 + (p1 - p0) * localT) + position;
}

AABB AcDb3dPolyline::boundingBox() const {
    AABB bb;
    if (vertices.empty()) return bb;
    bb.min_pt = Vec3(1e9f, 1e9f, 1e9f);
    bb.max_pt = Vec3(-1e9f, -1e9f, -1e9f);
    for (const auto& v : vertices) {
        Vec3 wp = v + position;
        bb.min_pt.x = std::min(bb.min_pt.x, wp.x);
        bb.min_pt.y = std::min(bb.min_pt.y, wp.y);
        bb.min_pt.z = std::min(bb.min_pt.z, wp.z);
        bb.max_pt.x = std::max(bb.max_pt.x, wp.x);
        bb.max_pt.y = std::max(bb.max_pt.y, wp.y);
        bb.max_pt.z = std::max(bb.max_pt.z, wp.z);
    }
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDb3dPolyline::tessellate() const {
    CppMeshData m;
    for (const auto& v : vertices) push_vertex(m, v);
    if (vertices.size() >= 2) {
        for (size_t i = 0; i < vertices.size() - 1; ++i) {
            push_edge(m, vertices[i], vertices[i + 1]);
        }
        if (closed && vertices.size() > 2) {
            push_edge(m, vertices.back(), vertices.front());
        }
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDb3dPolyline::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(70, std::to_string(closed ? 1 : 0));
    codes.emplace_back(76, "1"); // 3D polyline flag
    return codes;
}

} // namespace MyCAD
