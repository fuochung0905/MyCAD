// -*- coding: utf-8 -*-
#include "entities/AcDbPolyline.h"
#include "entities/entity_helpers.h"

namespace MyCAD {

AcDbPolyline::AcDbPolyline(const std::vector<Vec3>& verts, bool is_closed)
    : vertices(verts), closed(is_closed) {
    bulges.resize(verts.size(), 0.0f);
    startWidths.resize(verts.size(), 0.0f);
    endWidths.resize(verts.size(), 0.0f);
}

void AcDbPolyline::addVertexAt(size_t index, const Vec3& pt, float bulge, float sw, float ew) {
    if (index >= vertices.size()) {
        vertices.push_back(pt - position);
        bulges.push_back(bulge);
        startWidths.push_back(sw);
        endWidths.push_back(ew);
    } else {
        vertices.insert(vertices.begin() + index, pt - position);
        bulges.insert(bulges.begin() + index, bulge);
        startWidths.insert(startWidths.begin() + index, sw);
        endWidths.insert(endWidths.begin() + index, ew);
    }
    recordGraphicsModified();
}

void AcDbPolyline::removeVertexAt(size_t index) {
    if (index < vertices.size()) {
        vertices.erase(vertices.begin() + index);
        if (index < bulges.size()) bulges.erase(bulges.begin() + index);
        if (index < startWidths.size()) startWidths.erase(startWidths.begin() + index);
        if (index < endWidths.size()) endWidths.erase(endWidths.begin() + index);
        recordGraphicsModified();
    }
}

void AcDbPolyline::setBulgeAt(size_t index, float b) {
    if (index >= bulges.size()) bulges.resize(vertices.size(), 0.0f);
    if (index < bulges.size()) {
        bulges[index] = b;
        recordGraphicsModified();
    }
}

void AcDbPolyline::setStartWidthAt(size_t index, float w) {
    if (index >= startWidths.size()) startWidths.resize(vertices.size(), 0.0f);
    if (index < startWidths.size()) {
        startWidths[index] = w;
        recordGraphicsModified();
    }
}

void AcDbPolyline::setEndWidthAt(size_t index, float w) {
    if (index >= endWidths.size()) endWidths.resize(vertices.size(), 0.0f);
    if (index < endWidths.size()) {
        endWidths[index] = w;
        recordGraphicsModified();
    }
}

float AcDbPolyline::length() const {
    if (vertices.size() < 2) return 0.0f;
    float l = 0.0f;
    for (size_t i = 0; i < vertices.size() - 1; ++i) {
        float b = getBulgeAt(i);
        Vec3 p0 = vertices[i];
        Vec3 p1 = vertices[i + 1];
        float chord = (p1 - p0).length();
        if (std::abs(b) < 1e-5f) {
            l += chord;
        } else {
            float alpha = 4.0f * std::atan(std::abs(b));
            float r = chord / (2.0f * std::sin(alpha * 0.5f));
            l += r * alpha;
        }
    }
    if (closed && vertices.size() > 2) {
        float b = getBulgeAt(vertices.size() - 1);
        Vec3 p0 = vertices.back();
        Vec3 p1 = vertices.front();
        float chord = (p1 - p0).length();
        if (std::abs(b) < 1e-5f) {
            l += chord;
        } else {
            float alpha = 4.0f * std::atan(std::abs(b));
            float r = chord / (2.0f * std::sin(alpha * 0.5f));
            l += r * alpha;
        }
    }
    return l;
}

float AcDbPolyline::getArea() const {
    if (vertices.size() < 3) return 0.0f;
    float sum = 0.0f;
    size_t n = vertices.size();
    for (size_t i = 0; i < n; ++i) {
        size_t j = (i + 1) % n;
        sum += (vertices[i].x * vertices[j].y - vertices[j].x * vertices[i].y);
    }
    return std::abs(sum) * 0.5f;
}

Vec3 AcDbPolyline::getPointAtParam(float param) const {
    if (vertices.empty()) return position;
    if (vertices.size() == 1) return vertices[0] + position;

    float t = std::max(0.0f, param);
    size_t maxSeg = closed ? vertices.size() : vertices.size() - 1;
    if (maxSeg == 0) return vertices[0] + position;

    size_t i = std::min(static_cast<size_t>(t), maxSeg - 1);
    float localT = t - static_cast<float>(i);
    size_t nextI = (i + 1) % vertices.size();

    Vec3 p0 = vertices[i];
    Vec3 p1 = vertices[nextI];
    float b = getBulgeAt(i);

    if (std::abs(b) < 1e-5f) {
        return (p0 + (p1 - p0) * localT) + position;
    }

    // Bulge interpolation
    float alpha = 4.0f * std::atan(b);
    Vec3 chord = p1 - p0;
    float d = chord.length();
    float r = d / (2.0f * std::sin(alpha * 0.5f));
    Vec3 mid = (p0 + p1) * 0.5f;
    Vec3 perp(-chord.y, chord.x, 0.0f);
    if (perp.length_sq() > 1e-7f) perp = perp.normalized();
    float h = r * std::cos(alpha * 0.5f);
    Vec3 center = mid + perp * h;

    float startAng = std::atan2(p0.y - center.y, p0.x - center.x);
    float curAng = startAng + alpha * localT;
    return Vec3(center.x + std::abs(r) * std::cos(curAng),
                center.y + std::abs(r) * std::sin(curAng),
                p0.z) + position;
}

Vec3 AcDbPolyline::getFirstDeriv(float param) const {
    float eps = 1e-4f;
    return (getPointAtParam(param + eps) - getPointAtParam(param - eps)) / (2.0f * eps);
}

AABB AcDbPolyline::boundingBox() const {
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDbPolyline::tessellate() const {
    CppMeshData m;
    if (vertices.empty()) return m;

    std::vector<Vec3> all_pts;
    size_t count = closed ? vertices.size() : vertices.size() - 1;
    for (size_t i = 0; i < count; ++i) {
        size_t next = (i + 1) % vertices.size();
        float b = getBulgeAt(i);
        if (std::abs(b) < 1e-5f) {
            all_pts.push_back(vertices[i]);
        } else {
            const int arc_segs = 12;
            for (int k = 0; k < arc_segs; ++k) {
                float segT = static_cast<float>(k) / arc_segs;
                all_pts.push_back(getPointAtParam(static_cast<float>(i) + segT) - position);
            }
        }
    }
    if (!closed) all_pts.push_back(vertices.back());

    for (const auto& pt : all_pts) push_vertex(m, pt);
    for (size_t i = 0; i < all_pts.size() - 1; ++i) {
        push_edge(m, all_pts[i], all_pts[i + 1]);
    }
    if (closed && all_pts.size() > 2) {
        push_edge(m, all_pts.back(), all_pts.front());
    }
    return m;
}

std::vector<std::pair<int, std::string>> AcDbPolyline::toDxfGroupCodes() const {
    auto codes = AcDbEntity::toDxfGroupCodes();
    codes.emplace_back(90, std::to_string(vertices.size()));
    codes.emplace_back(70, std::to_string(closed ? 1 : 0));
    codes.emplace_back(38, std::to_string(elevation));
    for (size_t i = 0; i < vertices.size(); ++i) {
        codes.emplace_back(10, std::to_string(vertices[i].x));
        codes.emplace_back(20, std::to_string(vertices[i].y));
        if (i < bulges.size() && std::abs(bulges[i]) > 1e-6f) {
            codes.emplace_back(42, std::to_string(bulges[i]));
        }
    }
    return codes;
}

} // namespace MyCAD
