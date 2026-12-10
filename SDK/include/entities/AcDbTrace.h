// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbTrace : public AcDbEntity {
public:
    Vec3 pt0, pt1, pt2, pt3;

    AcDbTrace() : pt0(0,0,0), pt1(10,0,0), pt2(0,2,0), pt3(10,2,0) {}
    AcDbTrace(const Vec3& p0, const Vec3& p1, const Vec3& p2, const Vec3& p3)
        : pt0(p0), pt1(p1), pt2(p2), pt3(p3) {}

    std::string entityType() const override { return "TRACE"; }
    std::string dxfType() const override { return "TRACE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbTrace>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
