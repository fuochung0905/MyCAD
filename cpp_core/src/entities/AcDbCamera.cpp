// -*- coding: utf-8 -*-
#include "entities/AcDbCamera.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbCamera::boundingBox() const {
    AABB bb;
    bb.min_pt = position - Vec3(5, 5, 5);
    bb.max_pt = position + Vec3(5, 5, 5);
    bb.center = position;
    bb.size = Vec3(10, 10, 10);
    bb.radius = 5.0f;
    return bb;
}

CppMeshData AcDbCamera::tessellate() const {
    CppMeshData m;
    Vec3 dir = (target - position).normalized() * 10.0f;
    push_vertex(m, Vec3(0, 0, 0));
    push_vertex(m, dir);
    push_edge(m, Vec3(0, 0, 0), dir);
    return m;
}

} // namespace MyCAD
