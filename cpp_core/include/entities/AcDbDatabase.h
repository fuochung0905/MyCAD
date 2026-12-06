// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbDatabase {
public:
    std::vector<std::shared_ptr<AcDbEntity>> entities;
    uint64_t nextId = 1;

    AcDbDatabase() = default;

    uint64_t addEntity(std::shared_ptr<AcDbEntity> entity);
    size_t count() const { return entities.size(); }
    std::shared_ptr<AcDbEntity> getEntity(uint64_t id) const;
    AABB computeExtents() const;
};

} // namespace MyCAD
