// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbViewport : public AcDbEntity {
public:
    Vec3 center;
    float width = 120.0f;
    float height = 80.0f;
    Vec3 viewCenter;
    float viewHeight = 100.0f;

    AcDbViewport() = default;
    AcDbViewport(const Vec3& c, float w, float h) : center(c), width(w), height(h) {
        position = c;
    }

    std::string entityType() const override { return "VIEWPORT"; }
    std::string dxfType() const override { return "VIEWPORT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbViewport>(*this); }
};

} // namespace MyCAD
