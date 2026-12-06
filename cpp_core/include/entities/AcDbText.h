// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbText : public AcDbEntity {
public:
    std::string text;
    float height = 2.5f;
    float rotationDeg = 0.0f;
    int halign = 0;
    int valign = 0;

    AcDbText() : text(""), height(2.5f), rotationDeg(0.0f) {}
    AcDbText(const std::string& txt, const Vec3& pos = Vec3(0, 0, 0), float h = 2.5f, float rot = 0.0f)
        : text(txt), height(h), rotationDeg(rot) {
        position = pos;
    }

    std::string entityType() const override { return "TEXT"; }
    std::string dxfType() const override { return "TEXT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbText>(*this); }
};

} // namespace MyCAD
