// -*- coding: utf-8 -*-
#include "entities/AcDbLine.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AABB AcDbLine::boundingBox() const {
    AABB bb;
    Vec3 p0 = start + position;
    Vec3 p1 = end + position;
    bb.min_pt.x = std::min(p0.x, p1.x);
    bb.min_pt.y = std::min(p0.y, p1.y);
    bb.min_pt.z = std::min(p0.z, p1.z);
    bb.max_pt.x = std::max(p0.x, p1.x);
    bb.max_pt.y = std::max(p0.y, p1.y);
    bb.max_pt.z = std::max(p0.z, p1.z);
    bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
    bb.size = bb.max_pt - bb.min_pt;
    bb.radius = bb.size.length() * 0.5f;
    return bb;
}

CppMeshData AcDbLine::tessellate() const {
    CppMeshData m;
    push_vertex(m, start);
    push_vertex(m, end);
    push_edge(m, start, end);
    return m;
}

void AcDbLine::translate(float dx, float dy, float dz) {
    AcDbEntity::translate(dx, dy, dz);
    Vec3 d(dx, dy, dz);
    start += d;
    end += d;
    recordGraphicsModified();
}

std::vector<std::pair<int, std::string>> AcDbLine::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(10, std::to_string(start.x));
    codes.emplace_back(20, std::to_string(start.y));
    codes.emplace_back(30, std::to_string(start.z));
    codes.emplace_back(11, std::to_string(end.x));
    codes.emplace_back(21, std::to_string(end.y));
    codes.emplace_back(31, std::to_string(end.z));
    return codes;
}

Vec3 AcDbLine::getClosestPointTo(const Vec3& pt, bool extendLine) const {
    Vec3 p0 = start + position;
    Vec3 p1 = end + position;
    Vec3 ab = p1 - p0;
    float len2 = ab.dot(ab);
    if (len2 < 1e-6f) return p0;
    float t = (pt - p0).dot(ab) / len2;
    if (!extendLine) t = std::clamp(t, 0.0f, 1.0f);
    return p0 + ab * t;
}

std::pair<Vec3, float> AcDbLine::projectPoint(const Vec3& pt) const {
    Vec3 proj = getClosestPointTo(pt, false);
    return {proj, (pt - proj).length()};
}

std::vector<std::shared_ptr<AcDbCurve>> AcDbLine::getOffsetCurves(float dist) const {
    Vec3 dir = direction();
    Vec3 perp(-dir.y * dist, dir.x * dist, 0.0f);
    auto l = std::make_shared<AcDbLine>(start + perp, end + perp);
    l->position = position;
    return {l};
}

std::vector<std::shared_ptr<AcDbCurve>> AcDbLine::getSplitCurves(const std::vector<float>& params) const {
    std::vector<float> sorted_p = params;
    std::sort(sorted_p.begin(), sorted_p.end());
    std::vector<std::shared_ptr<AcDbCurve>> result;
    float prev_t = 0.0f;
    for (float t : sorted_p) {
        if (t > prev_t && t < 1.0f) {
            auto segment = std::make_shared<AcDbLine>(getPointAtParam(prev_t) - position, getPointAtParam(t) - position);
            segment->position = position;
            result.push_back(segment);
            prev_t = t;
        }
    }
    if (prev_t < 1.0f) {
        auto last = std::make_shared<AcDbLine>(getPointAtParam(prev_t) - position, getPointAtParam(1.0f) - position);
        last->position = position;
        result.push_back(last);
    }
    return result;
}

void AcDbLine::extend(float dist) {
    Vec3 dir = direction();
    end += dir * dist;
    recordGraphicsModified();
}

std::vector<Vec3> AcDbLine::intersect(const AcDbEntity& other) const {
    std::vector<Vec3> res;
    if (other.entityType() == "LINE") {
        const auto* line2 = dynamic_cast<const AcDbLine*>(&other);
        if (!line2) return res;
        Vec3 p1 = start + position;
        Vec3 p2 = end + position;
        Vec3 p3 = line2->start + line2->position;
        Vec3 p4 = line2->end + line2->position;

        float denom = (p1.x - p2.x) * (p3.y - p4.y) - (p1.y - p2.y) * (p3.x - p4.x);
        if (std::abs(denom) > 1e-6f) {
            float t = ((p1.x - p3.x) * (p3.y - p4.y) - (p1.y - p3.y) * (p3.x - p4.x)) / denom;
            float u = -((p1.x - p2.x) * (p1.y - p3.y) - (p1.y - p2.y) * (p1.x - p3.x)) / denom;
            if (t >= 0.0f && t <= 1.0f && u >= 0.0f && u <= 1.0f) {
                res.emplace_back(p1.x + t * (p2.x - p1.x), p1.y + t * (p2.y - p1.y), p1.z + t * (p2.z - p1.z));
            }
        }
    }
    return res;
}

std::shared_ptr<AcDbEntity> AcDbLine::offset2d(float distance) const {
    auto curves = getOffsetCurves(distance);
    if (!curves.empty()) return curves[0];
    return nullptr;
}

} // namespace MyCAD
