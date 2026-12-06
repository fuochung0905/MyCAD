// -*- coding: utf-8 -*-
#include "entities/AcDbBody.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbBody::boundingBox() const {
    if (!cachedMesh.vertices.empty()) {
        return compute_mesh_aabb(cachedMesh, position);
    }
    AABB bb;
    bb.min_pt = position;
    bb.max_pt = position + Vec3(10, 10, 10);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = Vec3(10, 10, 10);
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbBody::tessellate() const {
    return cachedMesh;
}

float AcDbBody::volume() const {
    return 0.0f;
}

float AcDbBody::area() const {
    return 0.0f;
}

std::vector<std::pair<int, std::string>> AcDbBody::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(1, bodyType);
    return codes;
}

} // namespace MyCAD
