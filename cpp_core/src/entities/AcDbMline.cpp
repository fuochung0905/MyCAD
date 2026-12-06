// -*- coding: utf-8 -*-
#include "entities/AcDbMline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbMline::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbMline::tessellate() const {
    CppMeshData m;
    if (vertices.size() < 2) return m;
    for (float off : offsets) {
        std::vector<Vec3> line_pts;
        line_pts.reserve(vertices.size());
        for (size_t i = 0; i < vertices.size() - 1; ++i) {
            Vec3 dir = (vertices[i + 1] - vertices[i]).normalized();
            Vec3 perp(-dir.y * off, dir.x * off, 0.0f);
            line_pts.push_back(vertices[i] + perp);
            if (i == vertices.size() - 2) {
                line_pts.push_back(vertices[i + 1] + perp);
            }
        }
        for (const auto& p : line_pts) push_vertex(m, p);
        for (size_t i = 0; i < line_pts.size() - 1; ++i) {
            push_edge(m, line_pts[i], line_pts[i + 1]);
        }
    }
    return m;
}

} // namespace MyCAD
