// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbHatch : public AcDbEntity {
public:
    std::vector<std::vector<Vec3>> boundaryLoops;
    std::vector<int> loopTypes; // 1 = external, 16 = outermost, 0 = default
    std::string patternName = "SOLID";
    int patternType = 1; // 0 = UserDefined, 1 = Predefined, 2 = Custom
    float patternScale = 1.0f;
    float patternAngleDeg = 0.0f;
    bool associative = false;

    // Gradient properties
    bool isGradient = false;
    std::string gradientName = "LINEAR";
    Vec4 gradientColor1 = Vec4(0, 0, 1, 1);
    Vec4 gradientColor2 = Vec4(1, 1, 1, 1);
    float gradientAngle = 0.0f;
    bool gradientCentered = true;

    AcDbHatch() = default;
    AcDbHatch(const std::vector<Vec3>& boundary, const std::string& pattern = "SOLID", float scale = 1.0f);

    std::string entityType() const override { return "HATCH"; }
    std::string dxfType() const override { return "HATCH"; }

    // Pattern API
    void setPattern(int type, const std::string& name) {
        patternType = type;
        patternName = name;
        recordGraphicsModified();
    }

    // Boundary Loop APIs
    size_t numLoops() const { return boundaryLoops.size(); }
    void appendLoop(int loopType, const std::vector<Vec3>& loop) {
        boundaryLoops.push_back(loop);
        loopTypes.push_back(loopType);
        recordGraphicsModified();
    }
    std::vector<Vec3> getLoopAt(size_t index) const {
        if (index < boundaryLoops.size()) return boundaryLoops[index];
        return {};
    }
    void removeLoopAt(size_t index) {
        if (index < boundaryLoops.size()) {
            boundaryLoops.erase(boundaryLoops.begin() + index);
            if (index < loopTypes.size()) loopTypes.erase(loopTypes.begin() + index);
            recordGraphicsModified();
        }
    }
    int loopTypeAt(size_t index) const {
        if (index < loopTypes.size()) return loopTypes[index];
        return 1;
    }

    // Evaluation
    void evaluateHatch() { recordGraphicsModified(); }
    void setAssociative(bool assoc) { associative = assoc; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbHatch>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
