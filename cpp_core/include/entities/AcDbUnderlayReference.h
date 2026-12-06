// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbUnderlayReference : public AcDbEntity {
public:
    std::string filePath;
    std::string itemKey;
    Vec3 scale = Vec3(1, 1, 1);
    float rotationDeg = 0.0f;
    float contrast = 100.0f;
    float fade = 0.0f;
    bool isOn = true;

    AcDbUnderlayReference() = default;
    AcDbUnderlayReference(const std::string& path, const Vec3& pos = Vec3(0,0,0), const Vec3& s = Vec3(1,1,1), float rot = 0.0f)
        : filePath(path), scale(s), rotationDeg(rot) { position = pos; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

// 1. AcDbPdfReference
class CAD_API AcDbPdfReference : public AcDbUnderlayReference {
public:
    AcDbPdfReference() : AcDbUnderlayReference() {}
    AcDbPdfReference(const std::string& path, const Vec3& pos = Vec3(0,0,0)) : AcDbUnderlayReference(path, pos) {}
    std::string entityType() const override { return "PDFUNDERLAY"; }
    std::string dxfType() const override { return "PDFUNDERLAY"; }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbPdfReference>(*this); }
};

// 2. AcDbDwfReference
class CAD_API AcDbDwfReference : public AcDbUnderlayReference {
public:
    AcDbDwfReference() : AcDbUnderlayReference() {}
    AcDbDwfReference(const std::string& path, const Vec3& pos = Vec3(0,0,0)) : AcDbUnderlayReference(path, pos) {}
    std::string entityType() const override { return "DWFUNDERLAY"; }
    std::string dxfType() const override { return "DWFUNDERLAY"; }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbDwfReference>(*this); }
};

// 3. AcDbDgnReference
class CAD_API AcDbDgnReference : public AcDbUnderlayReference {
public:
    AcDbDgnReference() : AcDbUnderlayReference() {}
    AcDbDgnReference(const std::string& path, const Vec3& pos = Vec3(0,0,0)) : AcDbUnderlayReference(path, pos) {}
    std::string entityType() const override { return "DGNUNDERLAY"; }
    std::string dxfType() const override { return "DGNUNDERLAY"; }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbDgnReference>(*this); }
};

} // namespace MyCAD
