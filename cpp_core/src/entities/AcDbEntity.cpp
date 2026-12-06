// -*- coding: utf-8 -*-
#include "entities/AcDbEntity.h"

namespace MyCAD {

void AcDbEntity::translate(float dx, float dy, float dz) {
    position.x += dx;
    position.y += dy;
    position.z += dz;
    recordGraphicsModified();
}

void AcDbEntity::scale(float sx, float sy, float sz, const Vec3& origin) {
    position.x = origin.x + (position.x - origin.x) * sx;
    position.y = origin.y + (position.y - origin.y) * sy;
    position.z = origin.z + (position.z - origin.z) * sz;
    recordGraphicsModified();
}

void AcDbEntity::rotateZ(float angle_rad, const Vec3& origin) {
    float c = std::cos(angle_rad);
    float s = std::sin(angle_rad);
    float dx = position.x - origin.x;
    float dy = position.y - origin.y;
    position.x = origin.x + dx * c - dy * s;
    position.y = origin.y + dx * s + dy * c;
    recordGraphicsModified();
}

void AcDbEntity::transformBy(const float m[16]) {
    // 4x4 column-major affine transform
    float x = position.x, y = position.y, z = position.z;
    position.x = m[0] * x + m[4] * y + m[8]  * z + m[12];
    position.y = m[1] * x + m[5] * y + m[9]  * z + m[13];
    position.z = m[2] * x + m[6] * y + m[10] * z + m[14];
    recordGraphicsModified();
}

std::vector<std::shared_ptr<AcDbEntity>> AcDbEntity::explode() const {
    // Default explode creates a single clone
    auto c = clone();
    if (c) return {std::shared_ptr<AcDbEntity>(std::move(c))};
    return {};
}

std::vector<Vec3> AcDbEntity::getGripPoints() const {
    AABB bb = boundingBox();
    return {bb.min_pt, bb.center, bb.max_pt};
}

void AcDbEntity::moveGripPointsAt(const std::vector<int>& indices, const Vec3& offset) {
    translate(offset.x, offset.y, offset.z);
}

std::vector<std::string> AcDbEntity::getSubentPathsAtGsMarker(int gsMarker) const {
    return {"subent_" + std::to_string(gsMarker)};
}

std::vector<std::pair<int, std::string>> AcDbEntity::toDxfGroupCodes() const {
    std::vector<std::pair<int, std::string>> codes;
    codes.emplace_back(0, dxfType());
    if (!handle.empty()) codes.emplace_back(5, handle);
    codes.emplace_back(8, layer);
    codes.emplace_back(6, lineType);
    codes.emplace_back(10, std::to_string(position.x));
    codes.emplace_back(20, std::to_string(position.y));
    codes.emplace_back(30, std::to_string(position.z));
    return codes;
}

std::pair<Vec3, float> AcDbEntity::projectPoint(const Vec3& pt) const {
    Vec3 p = pointAt(0.5f);
    return {p, (pt - p).length()};
}

float AcDbEntity::distanceTo(const AcDbEntity& other) const {
    Vec3 p1 = pointAt(0.5f);
    Vec3 p2 = other.pointAt(0.5f);
    return (p2 - p1).length();
}

std::vector<Vec3> AcDbEntity::intersect(const AcDbEntity& other) const {
    return {};
}

std::shared_ptr<AcDbEntity> AcDbEntity::offset2d(float distance) const {
    return nullptr;
}

std::map<std::string, int> AcDbEntity::subshapes() const {
    return {{"solids", 0}, {"shells", 0}, {"faces", 0}, {"wires", 1}, {"edges", 1}, {"vertices", 2}};
}

} // namespace MyCAD
