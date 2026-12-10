// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbSolid2d : public AcDbEntity {
public:
    std::vector<Vec3> points; // 3 or 4 points

    AcDbSolid2d() = default;
    AcDbSolid2d(const std::vector<Vec3>& pts) : points(pts) {}
    AcDbSolid2d(const Vec3& p0, const Vec3& p1, const Vec3& p2, const Vec3& p3)
        : points{p0, p1, p2, p3} {}

    std::string entityType() const override { return "SOLID"; }
    std::string dxfType() const override { return "SOLID"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbSolid2d>(*this); }
};

} // namespace MyCAD
