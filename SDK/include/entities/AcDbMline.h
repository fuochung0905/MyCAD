// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbMline : public AcDbEntity {
public:
    std::vector<Vec3> vertices;
    std::vector<float> offsets = {-5.0f, 5.0f};

    AcDbMline() = default;
    AcDbMline(const std::vector<Vec3>& verts, const std::vector<float>& offs = {-5.0f, 5.0f})
        : vertices(verts), offsets(offs) {}

    std::string entityType() const override { return "MLINE"; }
    std::string dxfType() const override { return "MLINE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbMline>(*this); }
};

} // namespace MyCAD
