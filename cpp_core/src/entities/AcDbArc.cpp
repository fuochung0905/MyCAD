// -*- coding: utf-8 -*-
#include "entities/AcDbArc.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbArc::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbArc::tessellate() const {
    CppMeshData m;
    const int segments = 48;
    float saRad = getStartParam();
    float eaRad = getEndParam();
    float span = eaRad - saRad;

    std::vector<Vec3> pts;
    pts.reserve(segments + 1);
    for (int i = 0; i <= segments; ++i) {
        float theta = saRad + span * (static_cast<float>(i) / segments);
        Vec3 p(radius * std::cos(theta),
               radius * std::sin(theta),
               0.0f);
        pts.push_back(p);
        push_vertex(m, p, normal);
    }
    for (size_t i = 0; i < pts.size() - 1; ++i) {
        push_edge(m, pts[i], pts[i + 1]);
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbArc::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(center.x));
    codes.emplace_back(20, std::to_string(center.y));
    codes.emplace_back(30, std::to_string(center.z));
    codes.emplace_back(40, std::to_string(radius));
    codes.emplace_back(50, std::to_string(startAngleDeg));
    codes.emplace_back(51, std::to_string(endAngleDeg));
    return codes;
}

Vec3 AcDbArc::getClosestPointTo(const Vec3& pt, bool extend) const {
    Vec3 c = center + position;
    Vec3 d = pt - c;
    d.z = 0.0f;
    float angle = std::atan2(d.y, d.x);
    if (angle < 0.0f) angle += static_cast<float>(2.0 * M_PI);

    float saRad = getStartParam();
    float eaRad = getEndParam();
    if (!extend) {
        // Clamp angle to [saRad, eaRad]
        float theta = angle;
        while (theta < saRad) theta += static_cast<float>(2.0 * M_PI);
        if (theta > eaRad) {
            float distToStart = std::abs(theta - saRad);
            float distToEnd = std::abs(theta - eaRad);
            angle = (distToStart < distToEnd) ? saRad : eaRad;
        } else {
            angle = theta;
        }
    }
    return getPointAtParam(angle);
}

} // namespace MyCAD
