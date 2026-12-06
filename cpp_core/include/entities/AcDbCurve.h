// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbCurve : public AcDbEntity {
public:
    AcDbCurve() = default;
    virtual ~AcDbCurve() = default;

    // --- Core Parameterization & Points (AutoCAD AcDbCurve Standard) ---
    virtual Vec3 getStartPoint() const = 0;
    virtual Vec3 getEndPoint() const = 0;
    virtual float getStartParam() const = 0;
    virtual float getEndParam() const = 0;

    virtual Vec3 getPointAtParam(float param) const = 0;
    virtual float getParamAtPoint(const Vec3& pt) const;
    virtual float getDistAtParam(float param) const;
    virtual float getParamAtDist(float dist) const;
    virtual Vec3 getPointAtDist(float dist) const;
    virtual float getDistAtPoint(const Vec3& pt) const;

    virtual Vec3 getClosestPointTo(const Vec3& pt, bool extend = false) const;
    virtual Vec3 getFirstDeriv(float param) const;
    virtual Vec3 getSecondDeriv(float param) const;

    // --- Curve Operations ---
    virtual std::vector<std::shared_ptr<AcDbCurve>> getOffsetCurves(float dist) const;
    virtual std::vector<std::shared_ptr<AcDbCurve>> getSplitCurves(const std::vector<float>& params) const;
    virtual std::shared_ptr<AcDbCurve> getOrthoProjectedCurve(const Vec3& planeNormal) const;
    virtual std::shared_ptr<AcDbCurve> getProjectedCurve(const Vec3& planeNormal, const Vec3& projDir) const;

    virtual float getArea() const { return 0.0f; }
    virtual bool isClosed() const { return false; }
    virtual bool isPeriodic() const { return false; }
    virtual void reverseCurve() {}
    virtual void extend(float dist) {}

    // Overrides from AcDbEntity
    float length() const override { return getDistAtParam(getEndParam()); }
    Vec3 pointAt(float t) const override {
        float p0 = getStartParam();
        float p1 = getEndParam();
        return getPointAtParam(p0 + (p1 - p0) * t);
    }
    Vec3 tangentAt(float t) const override {
        float p0 = getStartParam();
        float p1 = getEndParam();
        return getFirstDeriv(p0 + (p1 - p0) * t).normalized();
    }
    std::pair<Vec3, float> projectPoint(const Vec3& pt) const override {
        Vec3 cp = getClosestPointTo(pt);
        return {cp, (pt - cp).length()};
    }
    std::shared_ptr<AcDbEntity> offset2d(float distance) const override {
        auto offsets = getOffsetCurves(distance);
        if (!offsets.empty()) return offsets[0];
        return nullptr;
    }
};

} // namespace MyCAD
