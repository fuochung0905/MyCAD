// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbEntity.h"

namespace MyCAD {

class CAD_API AcDbDimension : public AcDbEntity {
public:
    Vec3 p1;
    Vec3 p2;
    Vec3 dimPoint;
    std::string dimType = "ALIGNED";
    std::string text = "";
    float measurement = 0.0f;
    std::string dimensionStyle = "STANDARD";
    Vec3 textPosition;
    float textRotation = 0.0f;

    AcDbDimension() = default;
    AcDbDimension(const Vec3& _p1, const Vec3& _p2, const Vec3& _dimPt, const std::string& type = "ALIGNED")
        : p1(_p1), p2(_p2), dimPoint(_dimPt), dimType(type) {
        measurement = (_p2 - _p1).length();
        textPosition = (_p1 + _p2) * 0.5f;
    }

    std::string entityType() const override { return "DIMENSION"; }
    std::string dxfType() const override { return "DIMENSION"; }

    AABB boundingBox() const override;
    CppMeshData tessellate() const override;
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbDimension>(*this); }
    std::vector<std::pair<int, std::string>> toDxfGroupCodes() const override;
};

// 1. AcDbAlignedDimension
class CAD_API AcDbAlignedDimension : public AcDbDimension {
public:
    AcDbAlignedDimension() : AcDbDimension() { dimType = "ALIGNED"; }
    AcDbAlignedDimension(const Vec3& p1, const Vec3& p2, const Vec3& dimPt, const std::string& txt = "")
        : AcDbDimension(p1, p2, dimPt, "ALIGNED") { text = txt; }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbAlignedDimension>(*this); }
};

// 2. AcDbRotatedDimension
class CAD_API AcDbRotatedDimension : public AcDbDimension {
public:
    float rotationAngleDeg = 0.0f;

    AcDbRotatedDimension() : AcDbDimension() { dimType = "ROTATED"; }
    AcDbRotatedDimension(const Vec3& p1, const Vec3& p2, const Vec3& dimPt, float rotDeg, const std::string& txt = "")
        : AcDbDimension(p1, p2, dimPt, "ROTATED"), rotationAngleDeg(rotDeg) { text = txt; }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRotatedDimension>(*this); }
};

// 3. AcDbRadialDimension
class CAD_API AcDbRadialDimension : public AcDbDimension {
public:
    Vec3 center;
    Vec3 chordPoint;
    float leaderLength = 5.0f;

    AcDbRadialDimension() : AcDbDimension() { dimType = "RADIAL"; }
    AcDbRadialDimension(const Vec3& c, const Vec3& chord, float lLen = 5.0f)
        : AcDbDimension(c, chord, chord, "RADIAL"), center(c), chordPoint(chord), leaderLength(lLen) {
        measurement = (chord - c).length();
    }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbRadialDimension>(*this); }
};

// 4. AcDbDiametricDimension
class CAD_API AcDbDiametricDimension : public AcDbDimension {
public:
    Vec3 chordPoint;
    Vec3 farChordPoint;
    float leaderLength = 5.0f;

    AcDbDiametricDimension() : AcDbDimension() { dimType = "DIAMETRIC"; }
    AcDbDiametricDimension(const Vec3& chord1, const Vec3& chord2, float lLen = 5.0f)
        : AcDbDimension(chord1, chord2, chord2, "DIAMETRIC"), chordPoint(chord1), farChordPoint(chord2), leaderLength(lLen) {
        measurement = (chord2 - chord1).length();
    }
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbDiametricDimension>(*this); }
};

// 5. AcDb2LineAngularDimension
class CAD_API AcDb2LineAngularDimension : public AcDbDimension {
public:
    Vec3 xLine1Start, xLine1End;
    Vec3 xLine2Start, xLine2End;
    Vec3 arcPoint;

    AcDb2LineAngularDimension() : AcDbDimension() { dimType = "ANGULAR2LINE"; }
    AcDb2LineAngularDimension(const Vec3& s1, const Vec3& e1, const Vec3& s2, const Vec3& e2, const Vec3& arcPt)
        : AcDbDimension(s1, e1, arcPt, "ANGULAR2LINE"), xLine1Start(s1), xLine1End(e1), xLine2Start(s2), xLine2End(e2), arcPoint(arcPt) {}
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDb2LineAngularDimension>(*this); }
};

// 6. AcDb3PointAngularDimension
class CAD_API AcDb3PointAngularDimension : public AcDbDimension {
public:
    Vec3 centerPoint;
    Vec3 xLine1Point;
    Vec3 xLine2Point;
    Vec3 arcPoint;

    AcDb3PointAngularDimension() : AcDbDimension() { dimType = "ANGULAR3POINT"; }
    AcDb3PointAngularDimension(const Vec3& c, const Vec3& p1, const Vec3& p2, const Vec3& arcPt)
        : AcDbDimension(p1, p2, arcPt, "ANGULAR3POINT"), centerPoint(c), xLine1Point(p1), xLine2Point(p2), arcPoint(arcPt) {}
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDb3PointAngularDimension>(*this); }
};

// 7. AcDbArcDimension
class CAD_API AcDbArcDimension : public AcDbDimension {
public:
    Vec3 xLine1Point;
    Vec3 xLine2Point;
    Vec3 arcPoint;
    Vec3 centerPoint;

    AcDbArcDimension() : AcDbDimension() { dimType = "ARC"; }
    AcDbArcDimension(const Vec3& p1, const Vec3& p2, const Vec3& arcPt, const Vec3& c)
        : AcDbDimension(p1, p2, arcPt, "ARC"), xLine1Point(p1), xLine2Point(p2), arcPoint(arcPt), centerPoint(c) {}
    std::unique_ptr<AcDbEntity> clone() const override { return std::make_unique<AcDbArcDimension>(*this); }
};

} // namespace MyCAD
