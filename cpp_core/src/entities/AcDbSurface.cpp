// -*- coding: utf-8 -*-
#include "entities/AcDbSurface.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbSurface::boundingBox() const {
    if (!surfaceMesh.vertices.empty()) {
        return compute_mesh_aabb(surfaceMesh, position);
    }
    AABB bb;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(100, 100, 0);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = Vec3(100, 100, 0);
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbSurface::tessellate() const {
    if (!surfaceMesh.vertices.empty()) return surfaceMesh;
    CppMeshData m;
    Vec3 p0(0, 0, 0);
    Vec3 p1(100, 0, 0);
    Vec3 p2(100, 100, 0);
    Vec3 p3(0, 100, 0);
    push_vertex(m, p0);
    push_vertex(m, p1);
    push_vertex(m, p2);
    push_vertex(m, p3);
    push_triangle(m, 0, 1, 2);
    push_triangle(m, 0, 2, 3);
    push_edge(m, p0, p1);
    push_edge(m, p1, p2);
    push_edge(m, p2, p3);
    push_edge(m, p3, p0);
    return m;
}

std::vector<std::pair<int, std::string>> AcDbSurface::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(1, surfaceType);
    codes.emplace_back(71, std::to_string(uDegree));
    codes.emplace_back(72, std::to_string(vDegree));
    return codes;
}

} // namespace MyCAD
