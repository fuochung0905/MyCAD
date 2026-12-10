// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDb3dPolyline : public AcDbCurve {
public:
    std::vector<Vec3> vertices;
    bool closed = false;

    AcDb3dPolyline() = default;
    AcDb3dPolyline(const std::vector<Vec3>& verts, bool is_closed = false)
        : vertices(verts), closed(is_closed) {}

    std::string entityType() const override { return "3DPOLYLINE"; }
    std::string dxfType() const override { return "3DPOLY"; }

    size_t numVerts() const { return vertices.size(); }
    size_t numVertices() const { return vertices.size(); }

    Vec3 getPointAt(size_t index) const {
        if (index < vertices.size()) return vertices[index] + position;
        return position;
    }

    // --- AcDbCurve Implementation ---
    Vec3 getStartPoint() const override {
        if (!vertices.empty()) return vertices.front() + position;
        return position;
    }
    Vec3 getEndPoint() const override {
        if (closed && !vertices.empty()) return vertices.front() + position;
        if (!vertices.empty()) return vertices.back() + position;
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
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDb3dPolyline>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
