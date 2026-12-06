// -*- coding: utf-8 -*-
#include "entities/AcDbCurve.h"

namespace MyCAD {

float AcDbCurve::getDistAtParam(float param) const {
    float p0 = getStartParam();
    if (param <= p0) return 0.0f;
    float p1 = std::min(param, getEndParam());
    
    // Numerical integration (Simpson's / trapezoidal rule)
    const int steps = 32;
    float dt = (p1 - p0) / steps;
    float dist = 0.0f;
    Vec3 prev = getPointAtParam(p0);
    for (int i = 1; i <= steps; ++i) {
        Vec3 curr = getPointAtParam(p0 + i * dt);
        dist += (curr - prev).length();
        prev = curr;
    }
    return dist;
}

float AcDbCurve::getParamAtDist(float dist) const {
    if (dist <= 0.0f) return getStartParam();
    float totalLen = length();
    if (dist >= totalLen && totalLen > 1e-6f) return getEndParam();

    // Binary search for param corresponding to accumulated distance
    float low = getStartParam(), high = getEndParam();
    for (int iter = 0; iter < 24; ++iter) {
        float mid = (low + high) * 0.5f;
        float d = getDistAtParam(mid);
        if (std::abs(d - dist) < 1e-4f) return mid;
        if (d < dist) low = mid;
        else high = mid;
    }
    return (low + high) * 0.5f;
}

Vec3 AcDbCurve::getPointAtDist(float dist) const {
    return getPointAtParam(getParamAtDist(dist));
}

float AcDbCurve::getParamAtPoint(const Vec3& pt) const {
    // Golden-section or sampled search for closest param
    float p0 = getStartParam(), p1 = getEndParam();
    const int samples = 32;
    float best_t = p0;
    float min_dist_sq = (getPointAtParam(p0) - pt).length_sq();

    for (int i = 1; i <= samples; ++i) {
        float t = p0 + (p1 - p0) * (float)i / samples;
        float d2 = (getPointAtParam(t) - pt).length_sq();
        if (d2 < min_dist_sq) {
            min_dist_sq = d2;
            best_t = t;
        }
    }
    return best_t;
}

float AcDbCurve::getDistAtPoint(const Vec3& pt) const {
    return getDistAtParam(getParamAtPoint(pt));
}

Vec3 AcDbCurve::getClosestPointTo(const Vec3& pt, bool extend) const {
    return getPointAtParam(getParamAtPoint(pt));
}

Vec3 AcDbCurve::getFirstDeriv(float param) const {
    float eps = 1e-4f;
    Vec3 pPlus = getPointAtParam(param + eps);
    Vec3 pMinus = getPointAtParam(param - eps);
    return (pPlus - pMinus) / (2.0f * eps);
}

Vec3 AcDbCurve::getSecondDeriv(float param) const {
    float eps = 1e-4f;
    Vec3 p = getPointAtParam(param);
    Vec3 pPlus = getPointAtParam(param + eps);
    Vec3 pMinus = getPointAtParam(param - eps);
    return (pPlus - p * 2.0f + pMinus) / (eps * eps);
}

std::vector<std::shared_ptr<AcDbCurve>> AcDbCurve::getOffsetCurves(float dist) const {
    return {};
}

std::vector<std::shared_ptr<AcDbCurve>> AcDbCurve::getSplitCurves(const std::vector<float>& params) const {
    return {};
}

std::shared_ptr<AcDbCurve> AcDbCurve::getOrthoProjectedCurve(const Vec3& planeNormal) const {
    return nullptr;
}

std::shared_ptr<AcDbCurve> AcDbCurve::getProjectedCurve(const Vec3& planeNormal, const Vec3& projDir) const {
    return nullptr;
}

} // namespace MyCAD
