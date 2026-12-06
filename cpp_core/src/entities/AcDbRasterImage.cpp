// -*- coding: utf-8 -*-
#include "entities/AcDbRasterImage.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbRasterImage::boundingBox() const {
    AABB bb;
    Vec3 p0 = position;
    Vec3 p1 = position + uVector;
    Vec3 p2 = position + uVector + vVector;
    Vec3 p3 = position + vVector;
    bb.min_pt.x = std::min({p0.x, p1.x, p2.x, p3.x});
    bb.min_pt.y = std::min({p0.y, p1.y, p2.y, p3.y});
    bb.min_pt.z = std::min({p0.z, p1.z, p2.z, p3.z});
    bb.max_pt.x = std::max({p0.x, p1.x, p2.x, p3.x});
    bb.max_pt.y = std::max({p0.y, p1.y, p2.y, p3.y});
    bb.max_pt.z = std::max({p0.z, p1.z, p2.z, p3.z});
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbRasterImage::tessellate() const {
    CppMeshData m;
    Vec3 p0(0, 0, 0);
    Vec3 p1 = uVector;
    Vec3 p2 = uVector + vVector;
    Vec3 p3 = vVector;
    push_vertex(m, p0); push_vertex(m, p1); push_vertex(m, p2); push_vertex(m, p3);
    push_edge(m, p0, p1); push_edge(m, p1, p2); push_edge(m, p2, p3); push_edge(m, p3, p0);
    return m;
}

} // namespace MyCAD
