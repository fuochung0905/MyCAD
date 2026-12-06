// -*- coding: utf-8 -*-
#include "entities/AcDbWipeout.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbWipeout::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbWipeout::tessellate() const {
    CppMeshData m;
    if (boundary.size() < 3) return m;
    for (const auto& p : boundary) push_vertex(m, p);
    for (size_t i = 1; i < boundary.size() - 1; ++i) {
        push_triangle(m, 0, static_cast<int32_t>(i), static_cast<int32_t>(i + 1));
    }
    for (size_t i = 0; i < boundary.size(); ++i) {
        push_edge(m, boundary[i], boundary[(i + 1) % boundary.size()]);
    }
    return m;
}

} // namespace MyCAD
