#pragma once
#include "../../CadCoreCLI.h"
#include "../../Entities/AcDbPolylineCLI.h"

namespace MyCAD { namespace NativeCLI {

public ref class PolylineCommandCLI abstract sealed
{
public:
    static double ComputeTangentBulge(
        bool hasPrevSegment,
        Vec3CLI prevPoint,
        Vec3CLI startPoint,
        Vec3CLI endPoint,
        bool reverseDirection);

    static double ComputeBulgeFromAngle(double includedAngleDeg);

    static double ComputeBulgeFromDirection(
        Vec3CLI startPoint,
        Vec3CLI directionPoint,
        Vec3CLI endPoint,
        bool reverseDirection);

    static double ComputeBulgeFromRadius(
        Vec3CLI startPoint,
        Vec3CLI endPoint,
        double radius,
        bool reverseDirection);

    static double ComputeBulgeFromSecondPoint(
        Vec3CLI startPoint,
        Vec3CLI secondPoint,
        Vec3CLI endPoint);

    static double ComputeBulgeFromCenter(
        Vec3CLI startPoint,
        Vec3CLI centerPoint,
        Vec3CLI endPoint,
        bool reverseDirection);

    static Vec3CLI ComputeCenterArcEndpoint(
        Vec3CLI startPoint,
        Vec3CLI centerPoint,
        Vec3CLI cursorPoint);

    static Vec3CLI ComputeLengthContinuation(
        bool hasPrevSegment,
        Vec3CLI prevPoint,
        Vec3CLI lastPoint,
        double length);

    static AcDbPolylineCLI^ BuildRectangle(
        Vec3CLI c1, Vec3CLI c2,
        double filletRadius, double chamferD1, double chamferD2);
};

}} // namespace MyCAD::NativeCLI
