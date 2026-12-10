// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbCurve.h"

namespace MyCAD {

class CAD_API AcDbPolyline : public AcDbCurve {
public:
    std::vector<Vec3> vertices;
    std::vector<float> bulges;
    std::vector<float> startWidths;
    std::vector<float> endWidths;
    bool closed = false;
    float elevation = 0.0f;
    Vec3 normal = Vec3(0, 0, 1);
    float thickness = 0.0f;
    float constantWidth = 0.0f;

    AcDbPolyline() = default;
    AcDbPolyline(const std::vector<Vec3>& verts, bool is_closed = false);

    std::string entityType() const override { return "LWPOLYLINE"; }
    std::string dxfType() const override { return "LWPOLYLINE"; }

    // --- Vertex APIs ---
    size_t numVerts() const { return vertices.size(); }
    size_t numVertices() const { return vertices.size(); }

    Vec3 getPointAt(size_t index) const {
        if (index < vertices.size()) return vertices[index] + position;
        return position;
    }
    void setPointAt(size_t index, const Vec3& pt) {
        if (index < vertices.size()) {
            vertices[index] = pt - position;
            recordGraphicsModified();
        }
    }
    void addVertexAt(size_t index, const Vec3& pt, float bulge = 0.0f, float sw = 0.0f, float ew = 0.0f);
    void removeVertexAt(size_t index);

    // --- Bulge & Width APIs ---
    float getBulgeAt(size_t index) const {
        if (index < bulges.size()) return bulges[index];
        return 0.0f;
    }
    void setBulgeAt(size_t index, float b);

    float getStartWidthAt(size_t index) const {
        if (index < startWidths.size()) return startWidths[index];
        return constantWidth;
    }
    void setStartWidthAt(size_t index, float w);

    float getEndWidthAt(size_t index) const {
        if (index < endWidths.size()) return endWidths[index];
        return constantWidth;
    }
    void setEndWidthAt(size_t index, float w);

    // --- State APIs ---
    bool isClosed() const override { return closed; }
    void setClosed(bool c) { closed = c; recordGraphicsModified(); }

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
        if (vertices.empty()) return 0.0f;
        return static_cast<float>(closed ? vertices.size() : vertices.size() - 1);
    }

    Vec3 getPointAtParam(float param) const override;
    Vec3 getFirstDeriv(float param) const override;
    float length() const override;
    float getArea() const override;
    float area() const override { return getArea(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbPolyline>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
