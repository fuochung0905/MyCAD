// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbSpline : public AcDbCurve {
public:
    std::vector<Vec3> controlPoints;
    std::vector<Vec3> fitPoints;
    std::vector<float> knots;
    std::vector<float> weights;
    int degree = 3;
    bool closed = false;
    bool rational = false;

    AcDbSpline() : degree(3), closed(false) {}
    AcDbSpline(const std::vector<Vec3>& pts, int deg = 3, bool is_closed = false)
        : controlPoints(pts), degree(deg), closed(is_closed) {}

    std::string entityType() const override { return "SPLINE"; }
    std::string dxfType() const override { return "SPLINE"; }

    // --- AcDbSpline Properties ---
    int numControlPoints() const { return static_cast<int>(controlPoints.size()); }
    int numFitPoints() const { return static_cast<int>(fitPoints.size()); }
    bool isRational() const { return rational || !weights.empty(); }
    bool isPlanar() const { return true; }

    Vec3 getControlPointAt(int index) const {
        if (index >= 0 && index < numControlPoints()) return controlPoints[index];
        return Vec3(0, 0, 0);
    }
    void setControlPointAt(int index, const Vec3& pt) {
        if (index >= 0 && index < numControlPoints()) {
            controlPoints[index] = pt;
            recordGraphicsModified();
        }
    }
    void addControlPoint(const Vec3& pt) {
        controlPoints.push_back(pt);
        recordGraphicsModified();
    }
    void deleteControlPoint(int index) {
        if (index >= 0 && index < numControlPoints()) {
            controlPoints.erase(controlPoints.begin() + index);
            recordGraphicsModified();
        }
    }

    Vec3 getFitPointAt(int index) const {
        if (index >= 0 && index < numFitPoints()) return fitPoints[index];
        return Vec3(0, 0, 0);
    }
    void setFitPointAt(int index, const Vec3& pt) {
        if (index >= 0 && index < numFitPoints()) {
            fitPoints[index] = pt;
            recordGraphicsModified();
        }
    }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override {
        if (!controlPoints.empty()) return controlPoints.front() + position;
        return position;
    }
    Vec3 getEndPoint() const override {
        if (!controlPoints.empty()) return controlPoints.back() + position;
        return position;
    }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override { return 1.0f; }

    Vec3 getPointAtParam(float param) const override;
    Vec3 getFirstDeriv(float param) const override;
    bool isClosed() const override { return closed; }
    void setClosed(bool c) { closed = c; recordGraphicsModified(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbSpline>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
