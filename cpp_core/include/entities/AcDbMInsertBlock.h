// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbBlockReference.h"

namespace MyCAD {

class CAD_API AcDbMInsertBlock : public AcDbBlockReference {
public:
    int numRows = 1;
    int numCols = 1;
    float rowSpacing = 0.0f;
    float colSpacing = 0.0f;

    AcDbMInsertBlock() : AcDbBlockReference() {}
    AcDbMInsertBlock(const std::string& name, const Vec3& pos, int rows, int cols, float rSpace, float cSpace)
        : AcDbBlockReference(name, pos), numRows(rows), numCols(cols), rowSpacing(rSpace), colSpacing(cSpace) {}

    std::string entityType() const override { return "MINSERT"; }
    std::string dxfType() const override { return "INSERT"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbMInsertBlock>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
