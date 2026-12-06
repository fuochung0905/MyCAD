// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbRegion : public AcDbEntity {
public:
    std::vector<Vec3> boundary;
    std::vector<std::vector<Vec3>> holes;
    float regionArea = 0.0f;
    float regionPerimeter = 0.0f;
    Vec3 regionCentroid = Vec3(0, 0, 0);

    AcDbRegion() = default;
    AcDbRegion(const std::vector<Vec3>& b);

    std::string entityType() const override { return "REGION"; }
    std::string dxfType() const override { return "REGION"; }

    // Physical & Geometric properties
    float area() const override;
    float perimeter() const;
    Vec3 centerOfMass() const override { return regionCentroid + position; }

    // Region Booleans (Unite, Subtract, Intersect)
    std::shared_ptr<AcDbRegion> booleanFuse(const AcDbRegion& other) const;
    std::shared_ptr<AcDbRegion> booleanCut(const AcDbRegion& other) const;
    std::shared_ptr<AcDbRegion> booleanCommon(const AcDbRegion& other) const;

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRegion>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

} // namespace MyCAD
