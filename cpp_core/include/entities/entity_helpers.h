// -*- coding: utf-8 -*-
#pragma once

#include "entities/entity_types.h"

namespace MyCAD {

static inline void push_edge(CppMeshData& m, const Vec3& p0, const Vec3& p1) {
    m.edges.push_back(p0.x); m.edges.push_back(p0.y); m.edges.push_back(p0.z);
    m.edges.push_back(p1.x); m.edges.push_back(p1.y); m.edges.push_back(p1.z);
}

static inline void push_vertex(CppMeshData& m, const Vec3& p, const Vec3& n = Vec3(0, 0, 1)) {
    m.vertices.push_back(p.x); m.vertices.push_back(p.y); m.vertices.push_back(p.z);
    m.normals.push_back(n.x); m.normals.push_back(n.y); m.normals.push_back(n.z);
}

static inline void push_triangle(CppMeshData& m, int32_t i0, int32_t i1, int32_t i2) {
    m.triangles.push_back(i0);
    m.triangles.push_back(i1);
    m.triangles.push_back(i2);
}

static inline AABB compute_mesh_aabb(const CppMeshData& m, const Vec3& pos) {
    AABB bb;
    if (m.vertices.empty()) {
        bb.min_pt = bb.max_pt = bb.center = pos;
        bb.size = Vec3(0, 0, 0);
        bb.radius = 0.0f;
        return bb;
    }
    bb.min_pt = Vec3(1e9f, 1e9f, 1e9f);
    bb.max_pt = Vec3(-1e9f, -1e9f, -1e9f);
    for (size_t i = 0; i < m.vertices.size(); i += 3) {
        Vec3 v(m.vertices[i] + pos.x, m.vertices[i + 1] + pos.y, m.vertices[i + 2] + pos.z);
        bb.min_pt.x = std::min(bb.min_pt.x, v.x);
        bb.min_pt.y = std::min(bb.min_pt.y, v.y);
        bb.min_pt.z = std::min(bb.min_pt.z, v.z);
        bb.max_pt.x = std::max(bb.max_pt.x, v.x);
        bb.max_pt.y = std::max(bb.max_pt.y, v.y);
        bb.max_pt.z = std::max(bb.max_pt.z, v.z);
    }
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

} // namespace MyCAD
