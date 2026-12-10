// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbArc : public AcDbCurve {
public:
    Vec3 center;
    float radius = 10.0f;
    float startAngleDeg = 0.0f;
    float endAngleDeg = 90.0f;
    Vec3 normal = Vec3(0, 0, 1);

    AcDbArc() : center(0, 0, 0), radius(10.0f), startAngleDeg(0.0f), endAngleDeg(90.0f) {}
    AcDbArc(const Vec3& c, float r, float sa, float ea, const Vec3& n = Vec3(0, 0, 1))
        : center(c), radius(r), startAngleDeg(sa), endAngleDeg(ea), normal(n.normalized()) {}

    std::string entityType() const override { return "ARC"; }
    std::string dxfType() const override { return "ARC"; }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override { return getPointAtParam(getStartParam()); }
    Vec3 getEndPoint() const override { return getPointAtParam(getEndParam()); }
    float getStartParam() const override { return static_cast<float>(startAngleDeg * M_PI / 180.0); }
    float getEndParam() const override {
        float sa = getStartParam();
        float sweep = static_cast<float>(totalAngleDeg() * M_PI / 180.0);
        return sa + sweep;
    }

    Vec3 getPointAtParam(float param) const override {
        Vec3 c = center + position;
        return Vec3(c.x + radius * std::cos(param), c.y + radius * std::sin(param), c.z);
    }
    Vec3 getFirstDeriv(float param) const override {
        return Vec3(-radius * std::sin(param), radius * std::cos(param), 0.0f);
    }
    Vec3 getSecondDeriv(float param) const override {
        return Vec3(-radius * std::cos(param), -radius * std::sin(param), 0.0f);
    }
    Vec3 getClosestPointTo(const Vec3& pt, bool extend = false) const override;
    void reverseCurve() override {
        std::swap(startAngleDeg, endAngleDeg);
        recordGraphicsModified();
    }

    // --- Arc Properties ---
    float totalAngleDeg() const {
        float diff = std::fmod(endAngleDeg - startAngleDeg, 360.0f);
        return diff <= 0.0f ? diff + 360.0f : diff;
    }
    float arcLength() const {
        return static_cast<float>((totalAngleDeg() * M_PI / 180.0) * radius);
    }
    float length() const override { return arcLength(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbArc>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
