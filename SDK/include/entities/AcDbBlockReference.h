// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbBlockReference : public AcDbEntity {
public:
    std::string blockName;
    Vec3 scale = Vec3(1.0f, 1.0f, 1.0f);
    float rotationDeg = 0.0f;

    AcDbBlockReference() = default;
    AcDbBlockReference(const std::string& name, const Vec3& pos = Vec3(0, 0, 0),
                       const Vec3& s = Vec3(1, 1, 1), float rot = 0.0f)
        : blockName(name), scale(s), rotationDeg(rot) {
        position = pos;
    }

    std::string entityType() const override { return "INSERT"; }
    std::string dxfType() const override { return "INSERT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbBlockReference>(*this); }
};

} // namespace MyCAD
