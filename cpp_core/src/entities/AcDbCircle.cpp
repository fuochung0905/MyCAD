// -*- coding: utf-8 -*-
#include "entities/AcDbCircle.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbCircle::boundingBox() const {
    AABB bb;
    Vec3 c = center + position;
    bb.min_pt = Vec3(c.x - radius, c.y - radius, c.z);
    bb.max_pt = Vec3(c.x + radius, c.y + radius, c.z);
    bb.center = c;
    bb.size = Vec3(radius * 2.0f, radius * 2.0f, 0.0f);
    bb.radius = radius;
    return bb;
}

CppMeshData AcDbCircle::tessellate() const {
    CppMeshData m;
    const int segments = 64;
    std::vector<Vec3> pts;
    pts.reserve(segments);
    for (int i = 0; i < segments; ++i) {
        float theta = static_cast<float>(2.0 * M_PI * i / segments);
        Vec3 p(radius * std::cos(theta),
               radius * std::sin(theta),
               0.0f);
        pts.push_back(p);
        push_vertex(m, p, normal);
    }
    for (int i = 0; i < segments; ++i) {
        int next = (i + 1) % segments;
        push_edge(m, pts[i], pts[next]);
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbCircle::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(center.x));
    codes.emplace_back(20, std::to_string(center.y));
    codes.emplace_back(30, std::to_string(center.z));
    codes.emplace_back(40, std::to_string(radius));
    return codes;
}

Vec3 AcDbCircle::getPointAtParam(float param) const {
    Vec3 c = center + position;
    return Vec3(c.x + radius * std::cos(param), c.y + radius * std::sin(param), c.z);
}

Vec3 AcDbCircle::getFirstDeriv(float param) const {
    return Vec3(-radius * std::sin(param), radius * std::cos(param), 0.0f);
}

Vec3 AcDbCircle::getSecondDeriv(float param) const {
    return Vec3(-radius * std::cos(param), -radius * std::sin(param), 0.0f);
}

Vec3 AcDbCircle::getClosestPointTo(const Vec3& pt, bool extend) const {
    Vec3 c = center + position;
    Vec3 d = pt - c;
    d.z = 0.0f;
    float len = d.length();
    if (len < 1e-6f) return c + Vec3(radius, 0, 0);
    return c + d.normalized() * radius;
}

std::vector<std::shared_ptr<AcDbCurve>> AcDbCircle::getOffsetCurves(float dist) const {
    float new_r = radius + dist;
    if (new_r <= 0.0f) return {};
    auto circ = std::make_shared<AcDbCircle>(center, new_r, normal);
    circ->position = position;
    return {circ};
}

std::pair<Vec3, float> AcDbCircle::projectPoint(const Vec3& pt) const {
    Vec3 proj = getClosestPointTo(pt);
    return {proj, (pt - proj).length()};
}

std::shared_ptr<AcDbEntity> AcDbCircle::offset2d(float distance) const {
    auto curves = getOffsetCurves(distance);
    if (!curves.empty()) return curves[0];
    return nullptr;
}

} // namespace MyCAD
