// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbBody : public AcDbEntity {
public:
    std::string bodyType = "GenericBody";
    CppMeshData cachedMesh;
    void* brepHandle = nullptr;

    AcDbBody() = default;
    AcDbBody(const CppMeshData& m, const std::string& type = "GenericBody")
        : cachedMesh(m), bodyType(type) {}

    std::string entityType() const override { return "BODY"; }
    std::string dxfType() const override { return "BODY"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbBody>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;

    float volume() const override;
    float area() const override;
};

} // namespace MyCAD
