// -*- coding: utf-8 -*-
#include "entities/AcDbHelix.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbHelix::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbHelix::tessellate() const {
    CppMeshData m;
    int total_samples = static_cast<int>(turns * 48);
    if (total_samples < 24) total_samples = 24;
    std::vector<Vec3> pts;
    pts.reserve(total_samples + 1);

    for (int i = 0; i <= total_samples; ++i) {
        float f = static_cast<float>(i) / total_samples;
        float theta = static_cast<float>(turns * 2.0 * M_PI * f);
        float r = radiusBase + (radiusTop - radiusBase) * f;
        float z = height * f;
        Vec3 p(axisBase.x + r * std::cos(theta),
               axisBase.y + r * std::sin(theta),
               axisBase.z + z);
        pts.push_back(p);
        push_vertex(m, p);
    }
    for (size_t i = 0; i < pts.size() - 1; ++i) {
        push_edge(m, pts[i], pts[i + 1]);
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbHelix::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(axisBase.x));
    codes.emplace_back(20, std::to_string(axisBase.y));
    codes.emplace_back(30, std::to_string(axisBase.z));
    codes.emplace_back(40, std::to_string(radiusBase));
    codes.emplace_back(41, std::to_string(radiusTop));
    codes.emplace_back(42, std::to_string(height));
    codes.emplace_back(43, std::to_string(turns));
    return codes;
}

} // namespace MyCAD
