// -*- coding: utf-8 -*-
#include "entities/AcDbHatch.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AcDbHatch::AcDbHatch(const std::vector<Vec3>& boundary, const std::string& pattern, float scale)
    : patternName(pattern), patternScale(scale) {
    if (!boundary.empty()) {
        boundaryLoops.push_back(boundary);
        loopTypes.push_back(1); // external
    }
}

AABB AcDbHatch::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbHatch::tessellate() const {
    CppMeshData m;
    for (const auto& loop : boundaryLoops) {
        if (loop.size() < 2) continue;
        for (const auto& p : loop) push_vertex(m, p);
        for (size_t i = 0; i < loop.size(); ++i) {
            push_edge(m, loop[i], loop[(i + 1) % loop.size()]);
        }
        AABB bb;
        bb.min_pt = bb.max_pt = loop[0];
        for (const auto& p : loop) {
            bb.min_pt.x = std::min(bb.min_pt.x, p.x);
            bb.min_pt.y = std::min(bb.min_pt.y, p.y);
            bb.max_pt.x = std::max(bb.max_pt.x, p.x);
            bb.max_pt.y = std::max(bb.max_pt.y, p.y);
        }
        float spacing = 2.0f * patternScale;
        if (spacing < 0.1f) spacing = 0.1f;
        for (float y = bb.min_pt.y; y <= bb.max_pt.y; y += spacing) {
            push_edge(m, Vec3(bb.min_pt.x, y, 0), Vec3(bb.max_pt.x, y, 0));
        }
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbHatch::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(2, patternName);
    codes.emplace_back(70, std::to_string(patternName == "SOLID" ? 1 : 0));
    codes.emplace_back(71, std::to_string(associative ? 1 : 0));
    codes.emplace_back(91, std::to_string(boundaryLoops.size()));
    codes.emplace_back(41, std::to_string(patternScale));
    codes.emplace_back(52, std::to_string(patternAngleDeg));
    return codes;
}

} // namespace MyCAD
