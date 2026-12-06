// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbText.h"

namespace MyCAD {

class CAD_API AcDbAttribute : public AcDbText {
public:
    std::string tag;
    bool invisible = false;
    bool constant = false;
    bool verify = false;
    bool preset = false;

    AcDbAttribute() : AcDbText() {}
    AcDbAttribute(const std::string& t, const std::string& val, const Vec3& pos = Vec3(0,0,0), float h = 2.5f)
        : AcDbText(val, pos, h), tag(t) {}

    std::string entityType() const override { return "ATTRIB"; }
    std::string dxfType() const override { return "ATTRIB"; }

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbAttribute>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
