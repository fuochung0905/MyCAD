// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbPoint : public AcDbEntity {
public:
    Vec3 location;

    AcDbPoint() : location(0, 0, 0) {}
    AcDbPoint(const Vec3& loc) : location(loc) {}

    std::string entityType() const override { return "POINT"; }
    std::string dxfType() const override { return "POINT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbPoint>(*this); }
};

} // namespace MyCAD
