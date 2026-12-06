// -*- coding: utf-8 -*-
#include "entities/AcDbLight.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbLight::boundingBox() const {
    AABB bb;
    bb.min_pt = position - Vec3(2, 2, 2);
    bb.max_pt = position + Vec3(2, 2, 2);
    bb.center = position;
    bb.size = Vec3(4, 4, 4);
    bb.radius = 2.0f;
    return bb;
}

CppMeshData AcDbLight::tessellate() const {
    CppMeshData m;
    float s = 2.0f;
    push_edge(m, Vec3(-s, 0, 0), Vec3(s, 0, 0));
    push_edge(m, Vec3(0, -s, 0), Vec3(0, s, 0));
    push_edge(m, Vec3(0, 0, -s), Vec3(0, 0, s));
    return m;
}

} // namespace MyCAD
