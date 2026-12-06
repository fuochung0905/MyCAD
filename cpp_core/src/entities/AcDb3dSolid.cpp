// -*- coding: utf-8 -*-
#include "entities/AcDb3dSolid.h"
#include "entities/occt_bridge.h"
#include "entities/entity_helpers.h"
#include "geometry_core.h"

namespace MyCAD {

AcDb3dSolid::AcDb3dSolid(const std::string& type, float param1, float param2, float param3)
    : solidType(type) {
    if (type == "Box" || type == "Wedge") {
        dx = param1;
        dy = param2 > 0 ? param2 : param1;
        dz = param3 > 0 ? param3 : param1;
    } else if (type == "Cylinder" || type == "Cone" || type == "Pyramid") {
        radius = param1;
        height = param2 > 0 ? param2 : param1 * 2.0f;
    } else if (type == "Sphere") {
        radius = param1;
    } else if (type == "Torus") {
        radius = param1;
    } else if (type == "Extrude" || type == "ExtrudedSolid") {
        dx = param1; dy = param2; dz = param3;
    } else if (type == "Sweep" || type == "SweptSolid" || type == "Loft" || type == "LoftedSolid" || type == "Revolve" || type == "RevolvedSolid") {
        dx = param1; dy = param2; dz = param3;
    }
}

// =========================================================================
// OpenCASCADE Technology (OCCT) Physical & Geometric Evaluations
// =========================================================================

float AcDb3dSolid::volume() const {
    if (OcctBridge::volumeHandler) {
        return OcctBridge::volumeHandler(*this);
    }
    return analyticalVolume();
}

float AcDb3dSolid::area() const {
    if (OcctBridge::areaHandler) {
        return OcctBridge::areaHandler(*this);
    }
    return analyticalArea();
}

Vec3 AcDb3dSolid::centerOfMass() const {
    if (OcctBridge::centerOfMassHandler) {
        return OcctBridge::centerOfMassHandler(*this);
    }
    return analyticalCenterOfMass();
}

AABB AcDb3dSolid::boundingBox() const {
    if (OcctBridge::boundingBoxHandler) {
        return OcctBridge::boundingBoxHandler(*this);
    }
    return analyticalBoundingBox();
}

CppMeshData AcDb3dSolid::tessellate() const {
    if (!cachedMesh.vertices.empty()) return cachedMesh;
    if (OcctBridge::tessellateHandler) {
        cachedMesh = OcctBridge::tessellateHandler(*this, 0.1f);
        if (!cachedMesh.vertices.empty()) return cachedMesh;
    }
    return analyticalTessellate();
}

std::map<std::string, int> AcDb3dSolid::subshapes() const {
    if (OcctBridge::subshapesHandler) {
        return OcctBridge::subshapesHandler(*this);
    }
    return analyticalSubshapes();
}

std::vector<Vec3> AcDb3dSolid::faceCentroids() const {
    if (OcctBridge::faceCentroidsHandler) {
        return OcctBridge::faceCentroidsHandler(*this);
    }
    return analyticalFaceCentroids();
}

// =========================================================================
// OpenCASCADE Technology (OCCT) Advanced Solid Modeling & Feature APIs
// =========================================================================

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::booleanOper(BoolOperType op, const AcDb3dSolid& other) const {
    if (op == BoolOperType::kBoolUnite) return booleanFuse(other);
    if (op == BoolOperType::kBoolSubtract) return booleanCut(other);
    return booleanCommon(other);
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::booleanFuse(const AcDb3dSolid& other) const {
    if (OcctBridge::booleanHandler) {
        return OcctBridge::booleanHandler(*this, other, "fuse");
    }
    auto res = std::make_shared<AcDb3dSolid>("Custom", 0.0f);
    res->position = position;
    return res;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::booleanCut(const AcDb3dSolid& other) const {
    if (OcctBridge::booleanHandler) {
        return OcctBridge::booleanHandler(*this, other, "cut");
    }
    auto res = std::make_shared<AcDb3dSolid>("Custom", 0.0f);
    res->position = position;
    return res;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::booleanCommon(const AcDb3dSolid& other) const {
    if (OcctBridge::booleanHandler) {
        return OcctBridge::booleanHandler(*this, other, "common");
    }
    auto res = std::make_shared<AcDb3dSolid>("Custom", 0.0f);
    res->position = position;
    return res;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::fillet(float r, const std::vector<int>& edgeIndices) const {
    if (OcctBridge::filletHandler) {
        return OcctBridge::filletHandler(*this, r, edgeIndices);
    }
    return std::make_shared<AcDb3dSolid>(*this);
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::chamfer(float d, const std::vector<int>& edgeIndices) const {
    if (OcctBridge::chamferHandler) {
        return OcctBridge::chamferHandler(*this, d, edgeIndices);
    }
    return std::make_shared<AcDb3dSolid>(*this);
}

std::vector<std::shared_ptr<AcDb3dSolid>> AcDb3dSolid::slice(const Vec3& planePt, const Vec3& planeNormal) const {
    if (OcctBridge::sliceHandler) {
        return OcctBridge::sliceHandler(*this, planePt, planeNormal);
    }
    auto s1 = std::make_shared<AcDb3dSolid>(solidType, dx * 0.5f, dy, dz);
    s1->position = position;
    auto s2 = std::make_shared<AcDb3dSolid>(solidType, dx * 0.5f, dy, dz);
    s2->position = position + Vec3(dx * 0.5f, 0, 0);
    return {s1, s2};
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::shell(float thickness, const std::vector<int>& openFaceIndices) const {
    if (OcctBridge::shellHandler) {
        return OcctBridge::shellHandler(*this, thickness, openFaceIndices);
    }
    return std::make_shared<AcDb3dSolid>(*this);
}

bool AcDb3dSolid::exportStep(const std::string& filepath) const {
    if (OcctBridge::exportHandler) {
        return OcctBridge::exportHandler(*this, filepath, "step");
    }
    return false;
}

bool AcDb3dSolid::exportIges(const std::string& filepath) const {
    if (OcctBridge::exportHandler) {
        return OcctBridge::exportHandler(*this, filepath, "iges");
    }
    return false;
}

bool AcDb3dSolid::exportStl(const std::string& filepath, float deflection) const {
    if (OcctBridge::exportHandler) {
        return OcctBridge::exportHandler(*this, filepath, "stl");
    }
    return false;
}

bool AcDb3dSolid::exportBrep(const std::string& filepath) const {
    if (OcctBridge::exportHandler) {
        return OcctBridge::exportHandler(*this, filepath, "brep");
    }
    return false;
}

// =========================================================================
// OpenCASCADE (OCCT) Generative Solid Factory Methods (Sweep, Loft, Extrude, Revolve)
// =========================================================================

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createSweep(const AcDbEntity& profile, const AcDbEntity& path) {
    if (OcctBridge::sweepHandler) {
        return OcctBridge::sweepHandler(profile, path);
    }
    auto s = std::make_shared<AcDb3dSolid>("SweptSolid", 10.0f, 10.0f, 10.0f);
    s->position = profile.position;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createLoft(const std::vector<std::shared_ptr<AcDbEntity>>& profiles, bool isSolid, bool ruled) {
    if (OcctBridge::loftHandler) {
        return OcctBridge::loftHandler(profiles, isSolid, ruled);
    }
    auto s = std::make_shared<AcDb3dSolid>("LoftedSolid", 10.0f, 10.0f, 10.0f);
    if (!profiles.empty() && profiles[0]) s->position = profiles[0]->position;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createExtrude(const AcDbEntity& profile, const Vec3& direction) {
    if (OcctBridge::extrudeHandler) {
        return OcctBridge::extrudeHandler(profile, direction);
    }
    auto s = std::make_shared<AcDb3dSolid>("ExtrudedSolid", 10.0f, 10.0f, direction.length());
    s->position = profile.position;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createRevolve(const AcDbEntity& profile, const Vec3& axisPt, const Vec3& axisDir, float angleDeg) {
    if (OcctBridge::revolveHandler) {
        return OcctBridge::revolveHandler(profile, axisPt, axisDir, angleDeg);
    }
    auto s = std::make_shared<AcDb3dSolid>("RevolvedSolid", 10.0f, 10.0f, 10.0f);
    s->position = profile.position;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createBox(float dx, float dy, float dz, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Box", dx, dy, dz);
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createCylinder(float radius, float height, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Cylinder", radius, height);
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createSphere(float radius, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Sphere", radius);
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createCone(float radius, float height, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Cone", radius, height);
    s->position = pos;
    return s;
}

MassProps3D AcDb3dSolid::getMassProp() const {
    MassProps3D mp;
    mp.volume = volume();
    mp.area = area();
    mp.centroid = centerOfMass();
    return mp;
}

std::vector<CppMeshData> AcDb3dSolid::getSection(const Vec3& planePt, const Vec3& planeNormal) const {
    std::vector<CppMeshData> sections;
    return sections;
}

bool AcDb3dSolid::checkInterference(const AcDb3dSolid& other) const {
    auto commonSolid = booleanCommon(other);
    if (commonSolid && commonSolid->volume() > 1e-4f) return true;
    return false;
}

bool AcDb3dSolid::exportUsdBrep(const std::string& filepath) const {
    // UsdBrep schema export using OCCT / usd_brep bridge
    return exportBrep(filepath);
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createFrustum(float r1, float r2, float height, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Cone", r1, height);
    s->topRadius = r2;
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createTorus(float radius, float tubeRadius, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Torus", radius, tubeRadius > 0 ? tubeRadius : radius * 0.3f);
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createWedge(float dx, float dy, float dz, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Wedge", dx, dy, dz);
    s->position = pos;
    return s;
}

std::shared_ptr<AcDb3dSolid> AcDb3dSolid::createPyramid(float radius, float height, int sides, const Vec3& pos) {
    auto s = std::make_shared<AcDb3dSolid>("Pyramid", radius, height, static_cast<float>(sides));
    s->position = pos;
    return s;
}

// =========================================================================
// Analytical Fallback Implementations
// =========================================================================

float AcDb3dSolid::analyticalVolume() const {
    if (solidType == "Box") return dx * dy * dz;
    if (solidType == "Cylinder") return static_cast<float>(M_PI * radius * radius * height);
    if (solidType == "Sphere") return static_cast<float>(4.0 / 3.0 * M_PI * radius * radius * radius);
    if (solidType == "Cone") return static_cast<float>(1.0 / 3.0 * M_PI * radius * radius * height);
    if (solidType == "Wedge") return 0.5f * dx * dy * dz;
    if (solidType == "Pyramid") return 1.0f / 3.0f * (float)M_PI * radius * radius * height;
    return 0.0f;
}

float AcDb3dSolid::analyticalArea() const {
    if (solidType == "Box") return 2.0f * (dx * dy + dy * dz + dz * dx);
    if (solidType == "Cylinder") return static_cast<float>(2.0 * M_PI * radius * (radius + height));
    if (solidType == "Sphere") return static_cast<float>(4.0 * M_PI * radius * radius);
    return 0.0f;
}

Vec3 AcDb3dSolid::analyticalCenterOfMass() const {
    if (solidType == "Box") return position + Vec3(dx * 0.5f, dy * 0.5f, dz * 0.5f);
    if (solidType == "Cylinder") return position + Vec3(0, 0, height * 0.5f);
    if (solidType == "Sphere") return position;
    return position;
}

AABB AcDb3dSolid::analyticalBoundingBox() const {
    AABB bb;
    if (solidType == "Box" || solidType == "Wedge") {
        bb.min_pt = position;
        bb.max_pt = position + Vec3(dx, dy, dz);
        bb.center = (bb.min_pt + bb.max_pt) * 0.5f;
        bb.size = Vec3(dx, dy, dz);
        bb.radius = bb.size.length() * 0.5f;
        return bb;
    }
    return compute_mesh_aabb(tessellate(), position);
}

CppMeshData AcDb3dSolid::analyticalTessellate() const {
    std::vector<Vec3> verts, norms;
    std::vector<TriIndices> tris;
    std::vector<EdgeIndices> eds;
    AABB bb;

    if (solidType == "Box") {
        GeometryCore::GenerateBox(dx, dy, dz, verts, norms, tris, eds, bb);
    } else if (solidType == "Cylinder") {
        GeometryCore::GenerateCylinder(radius, height, 32, verts, norms, tris, eds, bb);
    } else if (solidType == "Sphere") {
        GeometryCore::GenerateSphere(radius, 24, 32, verts, norms, tris, eds, bb);
    } else {
        GeometryCore::GenerateBox(10.0f, 10.0f, 10.0f, verts, norms, tris, eds, bb);
    }

    cachedMesh.vertices.reserve(verts.size() * 3);
    cachedMesh.normals.reserve(norms.size() * 3);
    for (size_t i = 0; i < verts.size(); ++i) {
        cachedMesh.vertices.push_back(verts[i].x);
        cachedMesh.vertices.push_back(verts[i].y);
        cachedMesh.vertices.push_back(verts[i].z);
        cachedMesh.normals.push_back(norms[i].x);
        cachedMesh.normals.push_back(norms[i].y);
        cachedMesh.normals.push_back(norms[i].z);
    }
    cachedMesh.triangles.reserve(tris.size() * 3);
    for (const auto& tri : tris) {
        cachedMesh.triangles.push_back(tri.v0);
        cachedMesh.triangles.push_back(tri.v1);
        cachedMesh.triangles.push_back(tri.v2);
    }
    cachedMesh.edges.reserve(eds.size() * 6);
    for (const auto& ed : eds) {
        Vec3 p0 = verts[ed.v0];
        Vec3 p1 = verts[ed.v1];
        cachedMesh.edges.push_back(p0.x); cachedMesh.edges.push_back(p0.y); cachedMesh.edges.push_back(p0.z);
        cachedMesh.edges.push_back(p1.x); cachedMesh.edges.push_back(p1.y); cachedMesh.edges.push_back(p1.z);
    }

    return cachedMesh;
}

std::map<std::string, int> AcDb3dSolid::analyticalSubshapes() const {
    if (solidType == "Box") {
        return {{"solids", 1}, {"shells", 1}, {"faces", 6}, {"wires", 6}, {"edges", 12}, {"vertices", 8}};
    }
    return {{"solids", 1}, {"shells", 1}, {"faces", 3}, {"wires", 3}, {"edges", 2}, {"vertices", 2}};
}

std::vector<Vec3> AcDb3dSolid::analyticalFaceCentroids() const {
    std::vector<Vec3> centroids;
    if (solidType == "Box") {
        Vec3 p = position;
        centroids.push_back(p + Vec3(dx * 0.5f, dy * 0.5f, 0.0f));     // Bottom
        centroids.push_back(p + Vec3(dx * 0.5f, dy * 0.5f, dz));       // Top
        centroids.push_back(p + Vec3(dx * 0.5f, 0.0f, dz * 0.5f));     // Front
        centroids.push_back(p + Vec3(dx * 0.5f, dy, dz * 0.5f));       // Back
        centroids.push_back(p + Vec3(0.0f, dy * 0.5f, dz * 0.5f));     // Left
        centroids.push_back(p + Vec3(dx, dy * 0.5f, dz * 0.5f));       // Right
    }
    return centroids;
}

} // namespace MyCAD
