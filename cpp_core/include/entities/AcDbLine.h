// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbLine : public AcDbCurve {
public:
    Vec3 start;
    Vec3 end;
    Vec3 normal = Vec3(0, 0, 1);
    float thickness = 0.0f;

    AcDbLine() : start(0, 0, 0), end(100, 0, 0) {}
    AcDbLine(const Vec3& s, const Vec3& e) : start(s), end(e) {}

    std::string entityType() const override { return "LINE"; }
    std::string dxfType() const override { return "LINE"; }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override { return start + position; }
    Vec3 getEndPoint() const override { return end + position; }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override { return 1.0f; }

    Vec3 getPointAtParam(float param) const override {
        return (start + position) + (end - start) * param;
    }
    float getDistAtParam(float param) const override {
        return length() * std::max(0.0f, std::min(1.0f, param));
    }
    float getParamAtDist(float dist) const override {
        float l = length();
        return l > 1e-6f ? dist / l : 0.0f;
    }
    Vec3 getClosestPointTo(const Vec3& pt, bool extendLine = false) const override;
    Vec3 getFirstDeriv(float param) const override { return end - start; }
    Vec3 getSecondDeriv(float param) const override { return Vec3(0, 0, 0); }

    std::vector<std::shared_ptr<AcDbCurve>> getOffsetCurves(float dist) const override;
    std::vector<std::shared_ptr<AcDbCurve>> getSplitCurves(const std::vector<float>& params) const override;
    void reverseCurve() override { std::swap(start, end); recordGraphicsModified(); }
    void extend(float dist) override;

    // --- Line Properties ---
    float length() const override { return (end - start).length(); }
    Vec3 direction() const { return (end - start).normalized(); }
    Vec3 midPoint() const { return (start + end) * 0.5f + position; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbLine>(*this); }

    void translate(float dx, float dy, float dz) override;
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;

    // Entity API overrides
    Vec3 pointAt(float t) const override { return getPointAtParam(t); }
    Vec3 tangentAt(float t) const override { return direction(); }
    std::pair<Vec3, float> projectPoint(const Vec3& pt) const override;
    std::vector<Vec3> intersect(const AcDbEntity& other) const override;
    std::shared_ptr<AcDbEntity> offset2d(float distance) const override;
    std::map<std::string, int> subshapes() const override {
        return {{"solids", 0}, {"shells", 0}, {"faces", 0}, {"wires", 1}, {"edges", 1}, {"vertices", 2}};
    }
};

} // namespace MyCAD
