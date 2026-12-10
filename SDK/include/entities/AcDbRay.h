// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbRay : public AcDbCurve {
public:
    Vec3 basePoint;
    Vec3 direction;
    float length = 10000.0f;

    AcDbRay() : basePoint(0, 0, 0), direction(1, 0, 0) {}
    AcDbRay(const Vec3& bp, const Vec3& dir, float len = 10000.0f)
        : basePoint(bp), direction(dir.normalized()), length(len) {}

    std::string entityType() const override { return "RAY"; }
    std::string dxfType() const override { return "RAY"; }

    // AcDbCurve Implementation
    Vec3 getStartPoint() const override { return basePoint + position; }
    Vec3 getEndPoint() const override { return basePoint + position + direction * length; }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override { return length; }
    Vec3 getPointAtParam(float param) const override { return basePoint + position + direction * param; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRay>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
