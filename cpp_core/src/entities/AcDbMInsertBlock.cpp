// -*- coding: utf-8 -*-
#include "entities/AcDbMInsertBlock.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbMInsertBlock::boundingBox() const {
    AABB baseBB = AcDbBlockReference::boundingBox();
    AABB bb = baseBB;
    float max_x = baseBB.max_pt.x + (numCols > 1 ? (numCols - 1) * colSpacing : 0.0f);
    float max_y = baseBB.max_pt.y + (numRows > 1 ? (numRows - 1) * rowSpacing : 0.0f);
    bb.max_pt.x = std::max(bb.max_pt.x, max_x);
    bb.max_pt.y = std::max(bb.max_pt.y, max_y);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbMInsertBlock::tessellate() const {
    CppMeshData totalMesh;
    CppMeshData singleMesh = AcDbBlockReference::tessellate();
    for (int r = 0; r < numRows; ++r) {
        for (int c = 0; c < numCols; ++c) {
            Vec3 offset(c * colSpacing, r * rowSpacing, 0.0f);
            size_t vertStart = totalMesh.num_vertices();
            for (size_t i = 0; i < singleMesh.num_vertices(); ++i) {
                totalMesh.vertices.push_back(singleMesh.vertices[i*3] + offset.x);
                totalMesh.vertices.push_back(singleMesh.vertices[i*3+1] + offset.y);
                totalMesh.vertices.push_back(singleMesh.vertices[i*3+2] + offset.z);
                totalMesh.normals.push_back(singleMesh.normals[i*3]);
                totalMesh.normals.push_back(singleMesh.normals[i*3+1]);
                totalMesh.normals.push_back(singleMesh.normals[i*3+2]);
            }
            for (size_t i = 0; i < singleMesh.num_triangles(); ++i) {
                totalMesh.triangles.push_back(singleMesh.triangles[i*3] + static_cast<int32_t>(vertStart));
                totalMesh.triangles.push_back(singleMesh.triangles[i*3+1] + static_cast<int32_t>(vertStart));
                totalMesh.triangles.push_back(singleMesh.triangles[i*3+2] + static_cast<int32_t>(vertStart));
            }
            for (size_t i = 0; i < singleMesh.num_edges(); ++i) {
                totalMesh.edges.push_back(singleMesh.edges[i*6] + offset.x);
                totalMesh.edges.push_back(singleMesh.edges[i*6+1] + offset.y);
                totalMesh.edges.push_back(singleMesh.edges[i*6+2] + offset.z);
                totalMesh.edges.push_back(singleMesh.edges[i*6+3] + offset.x);
                totalMesh.edges.push_back(singleMesh.edges[i*6+4] + offset.y);
                totalMesh.edges.push_back(singleMesh.edges[i*6+5] + offset.z);
            }
        }
    }
    return totalMesh;
}

std::vector<std::pair<int, std::string>> AcDbMInsertBlock::toDxfGroupCodes() const {
    auto codes = AcDbBlockReference::toDxfGroupCodes();
    codes.emplace_back(70, std::to_string(numCols));
    codes.emplace_back(71, std::to_string(numRows));
    codes.emplace_back(44, std::to_string(colSpacing));
    codes.emplace_back(45, std::to_string(rowSpacing));
    return codes;
}

} // namespace MyCAD
