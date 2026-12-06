// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbBlockTableRecord : public AcDbEntity {
public:
    std::string name;
    Vec3 origin;
    std::vector<std::shared_ptr<AcDbEntity>> entities;

    AcDbBlockTableRecord() = default;
    AcDbBlockTableRecord(const std::string& n, const Vec3& orig = Vec3(0, 0, 0))
        : name(n), origin(orig) {}

    std::string entityType() const override { return "BLOCK"; }
    std::string dxfType() const override { return "BLOCK"; }

    void addEntity(std::shared_ptr<AcDbEntity> ent) { entities.push_back(std::move(ent)); }
    size_t numEntities() const { return entities.size(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbBlockTableRecord>(*this); }
};

} // namespace MyCAD
