// -*- coding: utf-8 -*-
#include "entities/AcDbBlockReference.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbBlockReference::boundingBox() const {
    AABB bb;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(10.0f * scale.x, 10.0f * scale.y, 10.0f * scale.z);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbBlockReference::tessellate() const {
    CppMeshData m;
    float sx = 10.0f * scale.x;
    float sy = 10.0f * scale.y;
    float sz = 10.0f * scale.z;
    Vec3 p0(0, 0, 0), p1(sx, 0, 0), p2(sx, sy, 0), p3(0, sy, 0);
    push_vertex(m, p0); push_vertex(m, p1); push_vertex(m, p2); push_vertex(m, p3);
    push_edge(m, p0, p1); push_edge(m, p1, p2); push_edge(m, p2, p3); push_edge(m, p3, p0);
    return m;
}

} // namespace MyCAD
