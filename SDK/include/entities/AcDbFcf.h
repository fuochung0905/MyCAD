// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbFcf : public AcDbEntity {
public:
    std::string toleranceString;
    Vec3 direction = Vec3(1, 0, 0);
    float height = 3.5f;

    AcDbFcf() : toleranceString("{\\Fgdt;j}%%v0.05{\\Fgdt;m}%%vA%%vB%%vC") {}
    AcDbFcf(const std::string& tolStr, const Vec3& pos, const Vec3& dir = Vec3(1, 0, 0), float h = 3.5f)
        : toleranceString(tolStr), direction(dir), height(h) { position = pos; }

    std::string entityType() const override { return "TOLERANCE"; }
    std::string dxfType() const override { return "TOLERANCE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbFcf>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
