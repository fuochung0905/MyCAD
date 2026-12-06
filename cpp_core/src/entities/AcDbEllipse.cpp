// -*- coding: utf-8 -*-
#include "entities/AcDbEllipse.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbEllipse::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbEllipse::tessellate() const {
    CppMeshData m;
    const int segments = 64;
    Vec3 maj = majorAxis;
    float a = maj.length();
    Vec3 u = a > 1e-6f ? maj / a : Vec3(1, 0, 0);
    Vec3 v(-u.y, u.x, 0.0f);
    float b = a * radiusRatio;

    std::vector<Vec3> pts;
    pts.reserve(segments + 1);
    float step = (endParam - startParam) / segments;
    for (int i = 0; i <= segments; ++i) {
        float theta = startParam + step * i;
        Vec3 p = center + u * (a * std::cos(theta)) + v * (b * std::sin(theta));
        pts.push_back(p);
        push_vertex(m, p);
    }
    for (size_t i = 0; i < pts.size() - 1; ++i) {
        push_edge(m, pts[i], pts[i + 1]);
    }
    return m;
}

Vec3 AcDbEllipse::getPointAtParam(float param) const {
    float a = majorAxis.length();
    Vec3 u = a > 1e-6f ? majorAxis / a : Vec3(1, 0, 0);
    Vec3 v(-u.y, u.x, 0.0f);
    float b = a * radiusRatio;
    return (center + position) + u * (a * std::cos(param)) + v * (b * std::sin(param));
}

Vec3 AcDbEllipse::getFirstDeriv(float param) const {
    float a = majorAxis.length();
    Vec3 u = a > 1e-6f ? majorAxis / a : Vec3(1, 0, 0);
    Vec3 v(-u.y, u.x, 0.0f);
    float b = a * radiusRatio;
    return u * (-a * std::sin(param)) + v * (b * std::cos(param));
}

Vec3 AcDbEllipse::getSecondDeriv(float param) const {
    float a = majorAxis.length();
    Vec3 u = a > 1e-6f ? majorAxis / a : Vec3(1, 0, 0);
    Vec3 v(-u.y, u.x, 0.0f);
    float b = a * radiusRatio;
    return u * (-a * std::cos(param)) + v * (-b * std::sin(param));
}

std::vector<std::pair<int, std::string>> AcDbEllipse::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(center.x));
    codes.emplace_back(20, std::to_string(center.y));
    codes.emplace_back(30, std::to_string(center.z));
    codes.emplace_back(11, std::to_string(majorAxis.x));
    codes.emplace_back(21, std::to_string(majorAxis.y));
    codes.emplace_back(31, std::to_string(majorAxis.z));
    codes.emplace_back(40, std::to_string(radiusRatio));
    codes.emplace_back(41, std::to_string(startParam));
    codes.emplace_back(42, std::to_string(endParam));
    return codes;
}

} // namespace MyCAD
