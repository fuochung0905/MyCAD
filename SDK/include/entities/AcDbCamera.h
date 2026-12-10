// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbCamera : public AcDbEntity {
public:
    Vec3 target = Vec3(0, 0, 0);
    float fov = 45.0f;
    float roll = 0.0f;

    AcDbCamera() = default;
    AcDbCamera(const Vec3& pos, const Vec3& tgt, float fov_deg = 45.0f)
        : target(tgt), fov(fov_deg) {
        position = pos;
    }

    std::string entityType() const override { return "CAMERA"; }
    std::string dxfType() const override { return "CAMERA"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbCamera>(*this); }
};

} // namespace MyCAD
