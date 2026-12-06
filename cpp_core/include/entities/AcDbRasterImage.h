// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbRasterImage : public AcDbEntity {
public:
    std::string filePath;
    Vec3 uVector = Vec3(100, 0, 0);
    Vec3 vVector = Vec3(0, 100, 0);
    float brightness = 50.0f;
    float contrast = 50.0f;

    AcDbRasterImage() = default;
    AcDbRasterImage(const std::string& path, const Vec3& pos = Vec3(0, 0, 0),
                    const Vec3& u = Vec3(100, 0, 0), const Vec3& v = Vec3(0, 100, 0))
        : filePath(path), uVector(u), vVector(v) {
        position = pos;
    }

    std::string entityType() const override { return "IMAGE"; }
    std::string dxfType() const override { return "IMAGE"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRasterImage>(*this); }
};

} // namespace MyCAD
