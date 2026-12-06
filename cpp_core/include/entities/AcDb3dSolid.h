// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

enum class BoolOperType {
    kBoolUnite = 0,
    kBoolIntersect = 1,
    kBoolSubtract = 2
};

struct MassProps3D {
    float volume = 0.0f;
    float area = 0.0f;
    Vec3 centroid = Vec3(0, 0, 0);
    Vec3 principalMoments = Vec3(0, 0, 0);
    Vec3 radiusOfGyration = Vec3(0, 0, 0);
};

class CAD_API AcDb3dSolid : public AcDbEntity {
public:
    std::string solidType = "Box";
    float dx = 10.0f, dy = 10.0f, dz = 10.0f;
    float radius = 5.0f, height = 10.0f;
    float topRadius = 0.0f;
    mutable CppMeshData cachedMesh;
    void* brepHandle = nullptr;

    AcDb3dSolid() = default;
    AcDb3dSolid(const std::string& type, float param1 = 10.0f, float param2 = 0.0f, float param3 = 0.0f);
    AcDb3dSolid(const CppMeshData& mesh, const std::string& type = "Custom")
        : solidType(type), cachedMesh(mesh) {}

    std::string entityType() const override { return "3DSOLID"; }
    std::string dxfType() const override { return "3DSOLID"; }

    // --- C++ OpenCASCADE (OCCT) Physical & Geometric Evaluations ---
    float volume() const override;
    float area() const override;
    Vec3 centerOfMass() const override;
    MassProps3D getMassProp() const;
    float getArea() const { return area(); }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDb3dSolid>(*this); }

    // --- C++ OpenCASCADE (OCCT) Advanced Solid Modeling & Feature APIs ---
    std::map<std::string, int> subshapes() const override;
    std::vector<Vec3> faceCentroids() const;

    // Booleans
    std::shared_ptr<AcDb3dSolid> booleanOper(BoolOperType op, const AcDb3dSolid& other) const;
    std::shared_ptr<AcDb3dSolid> booleanFuse(const AcDb3dSolid& other) const;
    std::shared_ptr<AcDb3dSolid> booleanCut(const AcDb3dSolid& other) const;
    std::shared_ptr<AcDb3dSolid> booleanCommon(const AcDb3dSolid& other) const;

    // Feature operations
    std::shared_ptr<AcDb3dSolid> fillet(float r, const std::vector<int>& edgeIndices = {}) const;
    std::shared_ptr<AcDb3dSolid> filletEdges(float r, const std::vector<int>& edgeIndices = {}) const { return fillet(r, edgeIndices); }
    std::shared_ptr<AcDb3dSolid> chamfer(float d, const std::vector<int>& edgeIndices = {}) const;
    std::shared_ptr<AcDb3dSolid> chamferEdges(float d, const std::vector<int>& edgeIndices = {}) const { return chamfer(d, edgeIndices); }

    std::vector<std::shared_ptr<AcDb3dSolid>> slice(const Vec3& planePt, const Vec3& planeNormal) const;
    std::vector<std::shared_ptr<AcDb3dSolid>> getSlice(const Vec3& planePt, const Vec3& planeNormal) const { return slice(planePt, planeNormal); }
    std::shared_ptr<AcDb3dSolid> shell(float thickness, const std::vector<int>& openFaceIndices = {}) const;
    std::vector<CppMeshData> getSection(const Vec3& planePt, const Vec3& planeNormal) const;
    bool checkInterference(const AcDb3dSolid& other) const;
    void cleanBody() { cachedMesh = CppMeshData(); recordGraphicsModified(); }

    // Format exchange
    bool exportStep(const std::string& filepath) const override;
    bool exportIges(const std::string& filepath) const override;
    bool exportStl(const std::string& filepath, float deflection = 0.1f) const override;
    bool exportBrep(const std::string& filepath) const override;
    bool exportUsdBrep(const std::string& filepath) const;

    // --- C++ OpenCASCADE (OCCT) Generative Solid Factory Methods (Sweep, Loft, Extrude, Revolve) ---
    static std::shared_ptr<AcDb3dSolid> createSweep(const AcDbEntity& profile, const AcDbEntity& path);
    static std::shared_ptr<AcDb3dSolid> createLoft(const std::vector<std::shared_ptr<AcDbEntity>>& profiles, bool isSolid = true, bool ruled = false);
    static std::shared_ptr<AcDb3dSolid> createExtrude(const AcDbEntity& profile, const Vec3& direction);
    static std::shared_ptr<AcDb3dSolid> createRevolve(const AcDbEntity& profile, const Vec3& axisPt, const Vec3& axisDir, float angleDeg = 360.0f);

    // --- 3D Primitives Factory Methods ---
    static std::shared_ptr<AcDb3dSolid> createBox(float dx, float dy, float dz, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createCylinder(float radius, float height, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createSphere(float radius, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createCone(float radius, float height, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createFrustum(float r1, float r2, float height, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createTorus(float radius, float tubeRadius = 0.0f, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createWedge(float dx, float dy, float dz, const Vec3& pos = Vec3(0, 0, 0));
    static std::shared_ptr<AcDb3dSolid> createPyramid(float radius, float height, int sides = 4, const Vec3& pos = Vec3(0, 0, 0));

    // --- Analytical Fallbacks when Bridge is not active ---
    float analyticalVolume() const;
    float analyticalArea() const;
    Vec3 analyticalCenterOfMass() const;
    AABB analyticalBoundingBox() const;
    CppMeshData analyticalTessellate() const;
    std::map<std::string, int> analyticalSubshapes() const;
    std::vector<Vec3> analyticalFaceCentroids() const;
};

} // namespace MyCAD
