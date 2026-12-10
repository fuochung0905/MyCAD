// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbEllipse : public AcDbCurve {
public:
    Vec3 center;
    Vec3 majorAxis;
    float radiusRatio = 0.5f;
    float startParam = 0.0f;
    float endParam = static_cast<float>(2.0 * M_PI);

    AcDbEllipse() : center(0, 0, 0), majorAxis(10, 0, 0), radiusRatio(0.5f) {}
    AcDbEllipse(const Vec3& c, const Vec3& maj, float ratio, float s = 0.0f, float e = static_cast<float>(2.0 * M_PI))
        : center(c), majorAxis(maj), radiusRatio(ratio), startParam(s), endParam(e) {}

    std::string entityType() const override { return "ELLIPSE"; }
    std::string dxfType() const override { return "ELLIPSE"; }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override { return getPointAtParam(startParam); }
    Vec3 getEndPoint() const override { return getPointAtParam(endParam); }
    float getStartParam() const override { return startParam; }
    float getEndParam() const override { return endParam; }

    Vec3 getPointAtParam(float param) const override;
    Vec3 getFirstDeriv(float param) const override;
    Vec3 getSecondDeriv(float param) const override;
    bool isClosed() const override { return std::abs((endParam - startParam) - 2.0f * (float)M_PI) < 1e-4f; }
    float getArea() const override {
        float a = majorAxis.length();
        float b = a * radiusRatio;
        return static_cast<float>(M_PI * a * b);
    }
    float area() const override { return getArea(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbEllipse>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
