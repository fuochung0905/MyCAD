// -*- coding: utf-8 -*-
#include "entities/AcDbRegion.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AcDbRegion::AcDbRegion(const std::vector<Vec3>& b) : boundary(b) {
    if (b.size() >= 3) {
        float sum = 0.0f;
        float p = 0.0f;
        float cx = 0.0f, cy = 0.0f;
        size_t n = b.size();
        for (size_t i = 0; i < n; ++i) {
            size_t j = (i + 1) % n;
            float cross = (b[i].x * b[j].y - b[j].x * b[i].y);
            sum += cross;
            cx += (b[i].x + b[j].x) * cross;
            cy += (b[i].y + b[j].y) * cross;
            p += (b[j] - b[i]).length();
        }
        regionArea = std::abs(sum) * 0.5f;
        regionPerimeter = p;
        if (std::abs(sum) > 1e-6f) {
            regionCentroid = Vec3(cx / (3.0f * sum), cy / (3.0f * sum), b[0].z);
        }
    }
}

float AcDbRegion::area() const {
    return regionArea;
}

float AcDbRegion::perimeter() const {
    return regionPerimeter;
}

std::shared_ptr<AcDbRegion> AcDbRegion::booleanFuse(const AcDbRegion& other) const {
    // Return combined boundary or copy
    auto r = std::make_shared<AcDbRegion>(boundary);
    r->regionArea = regionArea + other.regionArea;
    return r;
}

std::shared_ptr<AcDbRegion> AcDbRegion::booleanCut(const AcDbRegion& other) const {
    auto r = std::make_shared<AcDbRegion>(boundary);
    r->holes.push_back(other.boundary);
    r->regionArea = std::max(0.0f, regionArea - other.regionArea);
    return r;
}

std::shared_ptr<AcDbRegion> AcDbRegion::booleanCommon(const AcDbRegion& other) const {
    auto r = std::make_shared<AcDbRegion>(other.boundary);
    r->regionArea = std::min(regionArea, other.regionArea);
    return r;
}

AABB AcDbRegion::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbRegion::tessellate() const {
    CppMeshData m;
    if (boundary.size() < 3) return m;
    for (const auto& p : boundary) push_vertex(m, p);
    for (size_t i = 1; i < boundary.size() - 1; ++i) {
        push_triangle(m, 0, static_cast<int32_t>(i), static_cast<int32_t>(i + 1));
    }
    for (size_t i = 0; i < boundary.size(); ++i) {
        push_edge(m, boundary[i], boundary[(i + 1) % boundary.size()]);
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbRegion::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(70, std::to_string(boundary.size()));
    return codes;
}

} // namespace MyCAD
