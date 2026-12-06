// -*- coding: utf-8 -*-
#include "entities/AcDbViewport.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbViewport::boundingBox() const {
    AABB bb;
    bb.min_pt = center - Vec3(width * 0.5f, height * 0.5f, 0.0f);
    bb.max_pt = center + Vec3(width * 0.5f, height * 0.5f, 0.0f);
    bb.center = center;
    bb.size = Vec3(width, height, 0.0f);
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbViewport::tessellate() const {
    CppMeshData m;
    float hw = width * 0.5f;
    float hh = height * 0.5f;
    Vec3 p0(-hw, -hh, 0), p1(hw, -hh, 0), p2(hw, hh, 0), p3(-hw, hh, 0);
    push_vertex(m, p0); push_vertex(m, p1); push_vertex(m, p2); push_vertex(m, p3);
    push_edge(m, p0, p1); push_edge(m, p1, p2); push_edge(m, p2, p3); push_edge(m, p3, p0);
    push_edge(m, p0, p2); push_edge(m, p1, p3);
    return m;
}

} // namespace MyCAD
