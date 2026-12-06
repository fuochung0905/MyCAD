// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

struct AcDb2dVertex {
    Vec3 position;
    float startWidth = 0.0f;
    float endWidth = 0.0f;
    float bulge = 0.0f;
    uint32_t flags = 0;
};

class CAD_API AcDb2dPolyline : public AcDbCurve {
public:
    std::vector<AcDb2dVertex> vertices;
    bool closed = false;
    float elevation = 0.0f;
    Vec3 normal = Vec3(0, 0, 1);
    float thickness = 0.0f;

    AcDb2dPolyline() = default;
    AcDb2dPolyline(const std::vector<Vec3>& pts, bool is_closed = false);

    std::string entityType() const override { return "POLYLINE2D"; }
    std::string dxfType() const override { return "POLYLINE"; }

    size_t numVerts() const { return vertices.size(); }
    Vec3 getPointAt(size_t index) const {
        if (index < vertices.size()) return vertices[index].position + position;
        return position;
    }
    float getBulgeAt(size_t index) const {
        if (index < vertices.size()) return vertices[index].bulge;
        return 0.0f;
    }

    // AcDbCurve overrides
    Vec3 getStartPoint() const override {
        if (!vertices.empty()) return vertices.front().position + position;
        return position;
    }
    Vec3 getEndPoint() const override {
        if (closed && !vertices.empty()) return vertices.front().position + position;
        if (!vertices.empty()) return vertices.back().position + position;
        return position;
    }
    float getStartParam() const override { return 0.0f; }
    float getEndParam() const override {
        return vertices.empty() ? 0.0f : static_cast<float>(closed ? vertices.size() : vertices.size() - 1);
    }
    Vec3 getPointAtParam(float param) const override;
    bool isClosed() const override { return closed; }
    void setClosed(bool c) { closed = c; recordGraphicsModified(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDb2dPolyline>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
