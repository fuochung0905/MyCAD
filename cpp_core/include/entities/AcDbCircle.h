// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbCircle : public AcDbCurve {
public:
    Vec3 center;
    float radius = 10.0f;
    Vec3 normal = Vec3(0, 0, 1);
    float thickness = 0.0f;

    AcDbCircle() : center(0, 0, 0), radius(10.0f) {}
    AcDbCircle(const Vec3& c, float r, const Vec3& n = Vec3(0, 0, 1))
        : center(c), radius(r), normal(n.normalized()) {}

    std::string entityType() const override { return "CIRCLE"; }
    std::string dxfType() const override { return "CIRCLE"; }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override { return getPointAtParam(0.0f); }
    Vec3 getEndPoint() const override { return getPointAtParam(2.0f * (float)M_PI); }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override { return 2.0f * (float)M_PI; }

    Vec3 getPointAtParam(float param) const override;
    Vec3 getFirstDeriv(float param) const override;
    Vec3 getSecondDeriv(float param) const override;
    Vec3 getClosestPointTo(const Vec3& pt, bool extend = false) const override;

    std::vector<std::shared_ptr<AcDbCurve>> getOffsetCurves(float dist) const override;
    bool isClosed() const override { return true; }
    bool isPeriodic() const override { return true; }
    float getArea() const override { return static_cast<float>(M_PI * radius * radius); }

    // --- Circle Properties ---
    float area() const override { return getArea(); }
    float circumference() const { return static_cast<float>(2.0 * M_PI * radius); }
    float length() const override { return circumference(); }
    Vec3 centerOfMass() const override { return center + position; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbCircle>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;

    // Entity API overrides
    Vec3 pointAt(float t) const override { return getPointAtParam(t * 2.0f * (float)M_PI); }
    Vec3 tangentAt(float t) const override { return getFirstDeriv(t * 2.0f * (float)M_PI).normalized(); }
    std::pair<Vec3, float> projectPoint(const Vec3& pt) const override;
    std::shared_ptr<AcDbEntity> offset2d(float distance) const override;
    std::map<std::string, int> subshapes() const override {
        return {{"solids", 0}, {"shells", 0}, {"faces", 0}, {"wires", 1}, {"edges", 1}, {"vertices", 1}};
    }
};

} // namespace MyCAD
