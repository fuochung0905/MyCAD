// -*- coding: utf-8 -*-
#include "entities/AcDbSolid2d.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbSolid2d::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbSolid2d::tessellate() const {
    CppMeshData m;
    if (points.size() < 3) return m;
    for (const auto& p : points) push_vertex(m, p);
    push_triangle(m, 0, 1, 2);
    if (points.size() >= 4) {
        push_triangle(m, 0, 2, 3);
    }
    return m;
}

} // namespace MyCAD
