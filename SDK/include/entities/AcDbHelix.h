// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbHelix : public AcDbCurve {
public:
    Vec3 axisBase;
    float radiusBase = 10.0f;
    float radiusTop = 10.0f;
    float height = 20.0f;
    float turns = 3.0f;

    AcDbHelix() = default;
    AcDbHelix(const Vec3& base, float rBase, float rTop, float h, float t)
        : axisBase(base), radiusBase(rBase), radiusTop(rTop), height(h), turns(t) {}

    std::string entityType() const override { return "HELIX"; }
    std::string dxfType() const override { return "HELIX"; }

    // AcDbCurve Implementation
    Vec3 getStartPoint() const override { return getPointAtParam(0.0f); }
    Vec3 getEndPoint() const override { return getPointAtParam(1.0f); }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override { return 1.0f; }
    Vec3 getPointAtParam(float param) const override {
        float t = std::clamp(param, 0.0f, 1.0f);
        float angle = t * turns * 2.0f * (float)M_PI;
        float r = radiusBase + (radiusTop - radiusBase) * t;
        float z = height * t;
        return (axisBase + position) + Vec3(r * std::cos(angle), r * std::sin(angle), z);
    }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbHelix>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
