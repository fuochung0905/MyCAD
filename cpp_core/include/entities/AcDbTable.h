// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbTable : public AcDbEntity {
public:
    int numRows = 4;
    int numCols = 3;
    float rowHeight = 8.0f;
    float colWidth = 25.0f;
    std::vector<std::string> cells;

    AcDbTable() = default;
    AcDbTable(const Vec3& pos, int rows, int cols, float rH = 8.0f, float cW = 25.0f)
        : numRows(rows), numCols(cols), rowHeight(rH), colWidth(cW) {
        position = pos;
        cells.resize(rows * cols);
    }

    std::string entityType() const override { return "TABLE"; }
    std::string dxfType() const override { return "TABLE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbTable>(*this); }
};

} // namespace MyCAD
