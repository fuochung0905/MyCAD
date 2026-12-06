// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbLight : public AcDbEntity {
public:
    std::string name = "Light";
    std::string lightType = "POINT";
    Vec3 target = Vec3(0, 0, 0);
    float intensity = 1000.0f;
    Vec4 lightColor = Vec4(1, 1, 1, 1);

    AcDbLight() = default;
    AcDbLight(const std::string& n, const Vec3& pos, float inten = 1000.0f, const std::string& type = "POINT")
        : name(n), lightType(type), intensity(inten) {
        position = pos;
    }

    std::string entityType() const override { return "LIGHT"; }
    std::string dxfType() const override { return "LIGHT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbLight>(*this); }
};

} // namespace MyCAD
