// -*- coding: utf-8 -*-
#include "entities/AcDbText.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbText::boundingBox() const {
    float w = text.length() * height * 0.7f;
    AABB bb;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(w, height, 0.0f);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbText::tessellate() const {
    CppMeshData m;
    float w = text.length() * height * 0.7f;
    Vec3 p0(0, 0, 0);
    Vec3 p1(w, 0, 0);
    Vec3 p2(w, height, 0);
    Vec3 p3(0, height, 0);
    push_vertex(m, p0); push_vertex(m, p1); push_vertex(m, p2); push_vertex(m, p3);
    push_edge(m, p0, p1); push_edge(m, p1, p2); push_edge(m, p2, p3); push_edge(m, p3, p0);
    return m;
}

} // namespace MyCAD
