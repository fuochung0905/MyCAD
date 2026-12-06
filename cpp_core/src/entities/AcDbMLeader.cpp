// -*- coding: utf-8 -*-
#include "entities/AcDbMLeader.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AcDbMLeader::AcDbMLeader(const std::vector<Vec3>& mainLeader, const std::string& txt, float arrSize)
    : text(txt), arrowSize(arrSize) {
    if (!mainLeader.empty()) {
        leaderLines.push_back(mainLeader);
        textPosition = mainLeader.back();
    }
}

AABB AcDbMLeader::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbMLeader::tessellate() const {
    CppMeshData m;
    for (const auto& line : leaderLines) {
        if (line.empty()) continue;
        for (const auto& pt : line) push_vertex(m, pt);
        for (size_t i = 0; i < line.size() - 1; ++i) {
            push_edge(m, line[i], line[i + 1]);
        }
        // Arrow head at first segment
        if (line.size() >= 2) {
            Vec3 dir = (line[1] - line[0]).normalized();
            Vec3 perp(-dir.y, dir.x, 0.0f);
            Vec3 arrP1 = line[0] + dir * arrowSize + perp * (arrowSize * 0.35f);
            Vec3 arrP2 = line[0] + dir * arrowSize - perp * (arrowSize * 0.35f);
            push_vertex(m, arrP1);
            push_vertex(m, arrP2);
            push_edge(m, line[0], arrP1);
            push_edge(m, line[0], arrP2);
            push_edge(m, arrP1, arrP2);
        }
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbMLeader::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(300, text);
    codes.emplace_back(40, std::to_string(arrowSize));
    codes.emplace_back(10, std::to_string(textPosition.x));
    codes.emplace_back(20, std::to_string(textPosition.y));
    codes.emplace_back(30, std::to_string(textPosition.z));
    return codes;
}

} // namespace MyCAD
