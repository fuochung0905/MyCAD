// -*- coding: utf-8 -*-
#include "entities/AcDbTable.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbTable::boundingBox() const {
    AABB bb;
    float w = numCols * colWidth;
    float h = numRows * rowHeight;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(w, h, 0);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbTable::tessellate() const {
    CppMeshData m;
    float w = numCols * colWidth;
    float h = numRows * rowHeight;
    for (int r = 0; r <= numRows; ++r) {
        float y = r * rowHeight;
        push_edge(m, Vec3(0, y, 0), Vec3(w, y, 0));
    }
    for (int c = 0; c <= numCols; ++c) {
        float x = c * colWidth;
        push_edge(m, Vec3(x, 0, 0), Vec3(x, h, 0));
    }
    return m;
}

} // namespace MyCAD
