// -*- coding: utf-8 -*-
#include "entities/AcDb2dPolyline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AcDb2dPolyline::AcDb2dPolyline(const std::vector<Vec3>& pts, bool is_closed)
    : closed(is_closed) {
    vertices.reserve(pts.size());
    for (const auto& p : pts) {
        AcDb2dVertex v;
        v.position = p;
        vertices.push_back(v);
    }
}

Vec3 AcDb2dPolyline::getPointAtParam(float param) const {
    if (vertices.empty()) return position;
    if (vertices.size() == 1) return vertices[0].position + position;

    float t = std::max(0.0f, param);
    size_t maxSeg = closed ? vertices.size() : vertices.size() - 1;
    if (maxSeg == 0) return vertices[0].position + position;

    size_t i = std::min(static_cast<size_t>(t), maxSeg - 1);
    float localT = t - static_cast<float>(i);
    size_t nextI = (i + 1) % vertices.size();

    Vec3 p0 = vertices[i].position;
    Vec3 p1 = vertices[nextI].position;
    return (p0 + (p1 - p0) * localT) + position;
}

AABB AcDb2dPolyline::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDb2dPolyline::tessellate() const {
    CppMeshData m;
    if (vertices.empty()) return m;
    for (const auto& v : vertices) push_vertex(m, v.position);
    for (size_t i = 0; i < vertices.size() - 1; ++i) {
        push_edge(m, vertices[i].position, vertices[i + 1].position);
    }
    if (closed && vertices.size() > 2) {
        push_edge(m, vertices.back().position, vertices.front().position);
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDb2dPolyline::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(70, std::to_string(closed ? 1 : 0));
    codes.emplace_back(38, std::to_string(elevation));
    return codes;
}

} // namespace MyCAD
