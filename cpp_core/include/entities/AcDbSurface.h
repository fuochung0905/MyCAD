// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbSurface : public AcDbEntity {
public:
    std::string surfaceType = "Plane";
    mutable CppMeshData surfaceMesh;
    int uDegree = 3;
    int vDegree = 3;
    float areaVal = 0.0f;

    AcDbSurface() = default;
    AcDbSurface(const std::string& type, const CppMeshData& mesh)
        : surfaceType(type), surfaceMesh(mesh) {}

    std::string entityType() const override { return "SURFACE"; }
    std::string dxfType() const override { return "SURFACE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbSurface>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;

    float area() const override { return areaVal; }
};

// 1. AcDbPlaneSurface
class CAD_API AcDbPlaneSurface : public AcDbSurface {
public:
    Vec3 origin;
    Vec3 uVector;
    Vec3 vVector;

    AcDbPlaneSurface() : AcDbSurface("Plane", CppMeshData()) {
        origin = Vec3(0, 0, 0);
        uVector = Vec3(100, 0, 0);
        vVector = Vec3(0, 100, 0);
    }
    AcDbPlaneSurface(const Vec3& o, const Vec3& u, const Vec3& v)
        : AcDbSurface("Plane", CppMeshData()), origin(o), uVector(u), vVector(v) {}

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbPlaneSurface>(*this); }
};

// 2. AcDbExtrudedSurface
class CAD_API AcDbExtrudedSurface : public AcDbSurface {
public:
    Vec3 direction;
    float height;

    AcDbExtrudedSurface() : AcDbSurface("Extrude", CppMeshData()), direction(0,0,1), height(10.0f) {}
    AcDbExtrudedSurface(const Vec3& dir, float h)
        : AcDbSurface("Extrude", CppMeshData()), direction(dir), height(h) {}

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbExtrudedSurface>(*this); }
};

// 3. AcDbRevolvedSurface
class CAD_API AcDbRevolvedSurface : public AcDbSurface {
public:
    Vec3 axisPoint;
    Vec3 axisDirection;
    float revolveAngleDeg = 360.0f;

    AcDbRevolvedSurface() : AcDbSurface("Revolve", CppMeshData()), axisPoint(0,0,0), axisDirection(0,0,1), revolveAngleDeg(360.0f) {}
    AcDbRevolvedSurface(const Vec3& pt, const Vec3& dir, float ang)
        : AcDbSurface("Revolve", CppMeshData()), axisPoint(pt), axisDirection(dir), revolveAngleDeg(ang) {}

    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRevolvedSurface>(*this); }
};

// 4. AcDbLoftedSurface
class CAD_API AcDbLoftedSurface : public AcDbSurface {
public:
    bool ruled = false;
    AcDbLoftedSurface() : AcDbSurface("Loft", CppMeshData()) {}
    AcDbLoftedSurface(bool isRuled) : AcDbSurface("Loft", CppMeshData()), ruled(isRuled) {}
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbLoftedSurface>(*this); }
};

// 5. AcDbSweptSurface
class CAD_API AcDbSweptSurface : public AcDbSurface {
public:
    AcDbSweptSurface() : AcDbSurface("Sweep", CppMeshData()) {}
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbSweptSurface>(*this); }
};

} // namespace MyCAD
