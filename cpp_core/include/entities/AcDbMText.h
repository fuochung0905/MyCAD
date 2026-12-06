// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbText.h"

namespace MyCAD {

class CAD_API AcDbMText : public AcDbText {
public:
    float columnWidth = 0.0f;

    AcDbMText() = default;
    AcDbMText(const std::string& txt, const Vec3& pos = Vec3(0, 0, 0), float h = 2.5f, float rot = 0.0f)
        : AcDbText(txt, pos, h, rot) {}

    std::string entityType() const override { return "MTEXT"; }
    std::string dxfType() const override { return "MTEXT"; }

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbMText>(*this); }
};

} // namespace MyCAD
