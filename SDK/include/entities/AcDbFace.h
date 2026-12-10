// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbFace : public AcDbEntity {
public:
    Vec3 pt0;
    Vec3 pt1;
    Vec3 pt2;
    Vec3 pt3;
    bool edge1Visible = true;
    bool edge2Visible = true;
    bool edge3Visible = true;
    bool edge4Visible = true;

    AcDbFace() : pt0(0,0,0), pt1(10,0,0), pt2(10,10,0), pt3(0,10,0) {}
    AcDbFace(const Vec3& p0, const Vec3& p1, const Vec3& p2, const Vec3& p3)
        : pt0(p0), pt1(p1), pt2(p2), pt3(p3) {}

    std::string entityType() const override { return "3DFACE"; }
    std::string dxfType() const override { return "3DFACE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbFace>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
