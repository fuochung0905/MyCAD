// -*- coding: utf-8 -*-
#include "entities/AcDbSpline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbSpline::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbSpline::tessellate() const {
    CppMeshData m;
    if (controlPoints.size() < 2) return m;
    const int samples_per_seg = 16;
    size_t n = controlPoints.size();
    std::vector<Vec3> pts;

    for (size_t i = 0; i < n - 1; ++i) {
        Vec3 p0 = i > 0 ? controlPoints[i - 1] : controlPoints[i];
        Vec3 p1 = controlPoints[i];
        Vec3 p2 = controlPoints[i + 1];
        Vec3 p3 = (i + 2 < n) ? controlPoints[i + 2] : p2;

        for (int step = 0; step < samples_per_seg; ++step) {
            float t = static_cast<float>(step) / samples_per_seg;
            float t2 = t * t;
            float t3 = t2 * t;
            Vec3 pt = (p1 * 2.0f +
                      (-p0 + p2) * t +
                      (p0 * 2.0f - p1 * 5.0f + p2 * 4.0f - p3) * t2 +
                      (-p0 + p1 * 3.0f - p2 * 3.0f + p3) * t3) * 0.5f;
            pts.push_back(pt);
            push_vertex(m, pt);
        }
    }
    pts.push_back(controlPoints.back());
    push_vertex(m, controlPoints.back());

    for (size_t i = 0; i < pts.size() - 1; ++i) {
        push_edge(m, pts[i], pts[i + 1]);
    }
    if (closed && pts.size() > 2) {
        push_edge(m, pts.back(), pts.front());
    }
    return m;
}

Vec3 AcDbSpline::getPointAtParam(float param) const {
    if (controlPoints.empty()) return position;
    if (controlPoints.size() == 1) return controlPoints[0] + position;

    float t = std::clamp(param, 0.0f, 1.0f);
    size_t numSegs = controlPoints.size() - 1;
    float segT = t * numSegs;
    size_t i = std::min(static_cast<size_t>(segT), numSegs - 1);
    float localT = segT - static_cast<float>(i);

    Vec3 p0 = i > 0 ? controlPoints[i - 1] : controlPoints[i];
    Vec3 p1 = controlPoints[i];
    Vec3 p2 = controlPoints[i + 1];
    Vec3 p3 = (i + 2 < controlPoints.size()) ? controlPoints[i + 2] : p2;

    float t2 = localT * localT;
    float t3 = t2 * localT;
    Vec3 pt = (p1 * 2.0f +
              (-p0 + p2) * localT +
              (p0 * 2.0f - p1 * 5.0f + p2 * 4.0f - p3) * t2 +
              (-p0 + p1 * 3.0f - p2 * 3.0f + p3) * t3) * 0.5f;
    return pt + position;
}

Vec3 AcDbSpline::getFirstDeriv(float param) const {
    float eps = 1e-4f;
    float p0 = std::max(0.0f, param - eps);
    float p1 = std::min(1.0f, param + eps);
    if (p1 <= p0) return Vec3(1, 0, 0);
    return (getPointAtParam(p1) - getPointAtParam(p0)) / (p1 - p0);
}

std::vector<std::pair<int, std::string>> AcDbSpline::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(71, std::to_string(degree));
    codes.emplace_back(70, std::to_string(closed ? 1 : 0));
    codes.emplace_back(73, std::to_string(controlPoints.size()));
    for (const auto& pt : controlPoints) {
        codes.emplace_back(10, std::to_string(pt.x));
        codes.emplace_back(20, std::to_string(pt.y));
        codes.emplace_back(30, std::to_string(pt.z));
    }
    return codes;
}

} // namespace MyCAD
