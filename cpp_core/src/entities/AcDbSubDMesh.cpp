// -*- coding: utf-8 -*-
#include "entities/AcDbSubDMesh.h"
#include "entities/AcDb3dSolid.h"
#include "entities/occt_bridge.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbSubDMesh::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbSubDMesh::tessellate() const {
    if (!cachedMesh.vertices.empty()) return cachedMesh;
    for (const auto& v : vertices) push_vertex(cachedMesh, v);
    for (const auto& face : faces) {
        if (face.size() == 3) {
            push_triangle(cachedMesh, face[0], face[1], face[2]);
            push_edge(cachedMesh, vertices[face[0]], vertices[face[1]]);
            push_edge(cachedMesh, vertices[face[1]], vertices[face[2]]);
            push_edge(cachedMesh, vertices[face[2]], vertices[face[0]]);
        } else if (face.size() == 4) {
            push_triangle(cachedMesh, face[0], face[1], face[2]);
            push_triangle(cachedMesh, face[0], face[2], face[3]);
            push_edge(cachedMesh, vertices[face[0]], vertices[face[1]]);
            push_edge(cachedMesh, vertices[face[1]], vertices[face[2]]);
            push_edge(cachedMesh, vertices[face[2]], vertices[face[3]]);
            push_edge(cachedMesh, vertices[face[3]], vertices[face[0]]);
        }
    }
    return cachedMesh;
}

std::shared_ptr<AcDb3dSolid> AcDbSubDMesh::toBrepSolid(float tolerance) const {
    if (OcctBridge::meshToSolidHandler) {
        return OcctBridge::meshToSolidHandler(*this, tolerance);
    }
    auto solid = std::make_shared<AcDb3dSolid>(tessellate(), "ReconstructedMesh");
    solid->position = position;
    return solid;
}

bool AcDbSubDMesh::meshToStep(const std::string& filepath, float tolerance) const {
    auto solid = toBrepSolid(tolerance);
    if (solid) {
        return solid->exportStep(filepath);
    }
    return false;
}

} // namespace MyCAD
