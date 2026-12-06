// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbMLeader : public AcDbEntity {
public:
    std::vector<std::vector<Vec3>> leaderLines;
    std::string text;
    float arrowSize = 3.0f;
    int contentType = 1; // 1 = MText, 2 = Block
    Vec3 textPosition;

    AcDbMLeader() = default;
    AcDbMLeader(const std::vector<Vec3>& mainLeader, const std::string& txt, float arrSize = 3.0f);

    std::string entityType() const override { return "MULTILEADER"; }
    std::string dxfType() const override { return "MULTILEADER"; }

    size_t leaderLineCount() const { return leaderLines.size(); }
    void addLeaderLine(const std::vector<Vec3>& verts) {
        leaderLines.push_back(verts);
        recordGraphicsModified();
    }
    void setLeaderLineVertices(size_t leaderIdx, const std::vector<Vec3>& verts) {
        if (leaderIdx < leaderLines.size()) {
            leaderLines[leaderIdx] = verts;
            recordGraphicsModified();
        }
    }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbMLeader>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
