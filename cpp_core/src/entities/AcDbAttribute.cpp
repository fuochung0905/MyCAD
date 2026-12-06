// -*- coding: utf-8 -*-
#include "entities/AcDbAttribute.h"

namespace MyCAD {

std::vector<std::pair<int, std::string>> AcDbAttribute::toDxfGroupCodes() const {
    auto codes = AcDbText::toDxfGroupCodes();
    codes.emplace_back(2, tag);
    int flags = 0;
    if (invisible) flags |= 1;
    if (constant) flags |= 2;
    if (verify) flags |= 4;
    if (preset) flags |= 8;
    codes.emplace_back(70, std::to_string(flags));
    return codes;
}

} // namespace MyCAD
