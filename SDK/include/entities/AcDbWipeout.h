// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbWipeout : public AcDbEntity {
public:
    std::vector<Vec3> boundary;

    AcDbWipeout() = default;
    AcDbWipeout(const std::vector<Vec3>& b) : boundary(b) {}

    std::string entityType() const override { return "WIPEOUT"; }
    std::string dxfType() const override { return "WIPEOUT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbWipeout>(*this); }
};

} // namespace MyCAD
