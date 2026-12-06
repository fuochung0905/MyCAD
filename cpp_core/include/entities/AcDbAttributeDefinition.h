// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbText.h"

namespace MyCAD {

class CAD_API AcDbAttributeDefinition : public AcDbText {
public:
    std::string tag;
    std::string prompt;
    bool invisible = false;
    bool constant = false;
    bool verify = false;
    bool preset = false;

    AcDbAttributeDefinition() : AcDbText() {}
    AcDbAttributeDefinition(const std::string& t, const std::string& p, const std::string& defaultVal,
                            const Vec3& pos = Vec3(0,0,0), float h = 2.5f)
        : AcDbText(defaultVal, pos, h), tag(t), prompt(p) {}

    std::string entityType() const override { return "ATTDEF"; }
    std::string dxfType() const override { return "ATTDEF"; }

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbAttributeDefinition>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
