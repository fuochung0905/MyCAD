// -*- coding: utf-8 -*-
#include "entities/AcDbPoint.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbPoint::boundingBox() const {
    AABB bb;
    Vec3 p = location + position;
    bb.min_pt = p - Vec3(0.5f, 0.5f, 0.5f);
    bb.max_pt = p + Vec3(0.5f, 0.5f, 0.5f);
    bb.center = p;
    bb.size = Vec3(1.0f, 1.0f, 1.0f);
    bb.radius = 0.5f;
    return bb;
}

CppMeshData AcDbPoint::tessellate() const {
    CppMeshData m;
    push_vertex(m, location);
    float s = 0.5f;
    push_edge(m, Vec3(location.x - s, location.y, location.z), Vec3(location.x + s, location.y, location.z));
    push_edge(m, Vec3(location.x, location.y - s, location.z), Vec3(location.x, location.y + s, location.z));
    push_edge(m, Vec3(location.x, location.y, location.z - s), Vec3(location.x, location.y, location.z + s));
    return m;
}

} // namespace MyCAD
