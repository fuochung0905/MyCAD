// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbLeader : public AcDbCurve {
public:
    std::vector<Vec3> vertices;
    float arrowSize = 3.0f;
    std::string text = "";

    AcDbLeader() = default;
    AcDbLeader(const std::vector<Vec3>& verts, float arrow = 3.0f, const std::string& txt = "")
        : vertices(verts), arrowSize(arrow), text(txt) {}

    std::string entityType() const override { return "LEADER"; }
    std::string dxfType() const override { return "LEADER"; }

    size_t numVertices() const { return vertices.size(); }
    Vec3 vertexAt(size_t index) const {
        if (index < vertices.size()) return vertices[index] + position;
        return position;
    }
    void setVertexAt(size_t index, const Vec3& pt) {
        if (index < vertices.size()) {
            vertices[index] = pt - position;
            recordGraphicsModified();
        }
    }

    // AcDbCurve Implementation
    Vec3 getStartPoint() const override {
        if (!vertices.empty()) return vertices.front() + position;
        return position;
    }
    Vec3 getEndPoint() const override {
        if (!vertices.empty()) return vertices.back() + position;
        return position;
    }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override {
        return vertices.empty() ? 0.0f : static_cast<float>(vertices.size() - 1);
    }
    Vec3 getPointAtParam(float param) const override {
        if (vertices.empty()) return position;
        if (vertices.size() == 1) return vertices[0] + position;
        float t = std::clamp(param, 0.0f, static_cast<float>(vertices.size() - 1));
        size_t i = std::min(static_cast<size_t>(t), vertices.size() - 2);
        float localT = t - static_cast<float>(i);
        return (vertices[i] + (vertices[i + 1] - vertices[i]) * localT) + position;
    }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbLeader>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
