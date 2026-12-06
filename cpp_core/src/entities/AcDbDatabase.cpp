// -*- coding: utf-8 -*-
#include "entities/AcDbDatabase.h"

namespace MyCAD {

uint64_t AcDbDatabase::addEntity(std::shared_ptr<AcDbEntity> entity) {
    if (!entity) return 0;
    entity->id = nextId++;
    if (entity->handle.empty()) {
        char buf[32];
        snprintf(buf, sizeof(buf), "%llX", static_cast<unsigned long long>(entity->id));
        entity->handle = buf;
    }
    entities.push_back(entity);
    return entity->id;
}

std::shared_ptr<AcDbEntity> AcDbDatabase::getEntity(uint64_t id) const {
    for (const auto& ent : entities) {
        if (ent && ent->id == id) return ent;
    }
    return nullptr;
}

AABB AcDbDatabase::computeExtents() const {
    AABB total;
    total.min_pt = Vec3(1e9f, 1e9f, 1e9f);
    total.max_pt = Vec3(-1e9f, -1e9f, -1e9f);
    for (const auto& ent : entities) {
        if (!ent || !ent->visible) continue;
        AABB bb = ent->boundingBox();
        total.min_pt.x = std::min(total.min_pt.x, bb.min_pt.x);
        total.min_pt.y = std::min(total.min_pt.y, bb.min_pt.y);
        total.min_pt.z = std::min(total.min_pt.z, bb.min_pt.z);
        total.max_pt.x = std::max(total.max_pt.x, bb.max_pt.x);
        total.max_pt.y = std::max(total.max_pt.y, bb.max_pt.y);
        total.max_pt.z = std::max(total.max_pt.z, bb.max_pt.z);
    }
    total.center = (total.min_pt + total.max_pt) * 0.5f;
    total.size = total.max_pt - total.min_pt;
    total.radius = total.size.length() * 0.5f;
    return total;
}

} // namespace MyCAD
