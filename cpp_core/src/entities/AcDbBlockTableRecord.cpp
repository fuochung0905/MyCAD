// -*- coding: utf-8 -*-
#include "entities/AcDbBlockTableRecord.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbBlockTableRecord::boundingBox() const {
    return compute_mesh_aabb(tessellate(), origin);
}

CppMeshData AcDbBlockTableRecord::tessellate() const {
    CppMeshData m;
    for (const auto& ent : entities) {
        if (!ent) continue;
        CppMeshData em = ent->tessellate();
        size_t v_offset = m.num_vertices();
        for (float v : em.vertices) m.vertices.push_back(v);
        for (float n : em.normals) m.normals.push_back(n);
        for (int32_t t : em.triangles) m.triangles.push_back(t + static_cast<int32_t>(v_offset));
        for (float e : em.edges) m.edges.push_back(e);
    }
    return m;
}

} // namespace MyCAD
