// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class AcDb3dSolid;

class CAD_API AcDbSubDMesh : public AcDbEntity {
public:
    std::vector<Vec3> vertices;
    std::vector<std::vector<int32_t>> faces;
    mutable CppMeshData cachedMesh;

    AcDbSubDMesh() = default;
    AcDbSubDMesh(const std::vector<Vec3>& verts, const std::vector<std::vector<int32_t>>& f)
        : vertices(verts), faces(f) {}
    AcDbSubDMesh(const CppMeshData& mesh) : cachedMesh(mesh) {}

    std::string entityType() const override { return "MESH"; }
    std::string dxfType() const override { return "MESH"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbSubDMesh>(*this); }

    // Reverse Engineering: Scan Mesh to CAD B-Rep Solid & STEP
    std::shared_ptr<AcDb3dSolid> toBrepSolid(float tolerance = 1e-2f) const;
    bool meshToStep(const std::string& filepath, float tolerance = 1e-2f) const;
};

} // namespace MyCAD
