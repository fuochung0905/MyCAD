#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public value struct ArcBuildResultCLI
{
    bool IsValid;
    Vec3CLI Center;
    float Radius;
    float StartAngleRad;
    float EndAngleRad;
};

public ref class ArcCommandCLI abstract sealed
{
public:
    static ArcBuildResultCLI BuildFromThreePoints(Vec3CLI p1, Vec3CLI p2, Vec3CLI p3);
    static ArcBuildResultCLI BuildFromCenterStartEnd(Vec3CLI center, Vec3CLI start, Vec3CLI endOrCursor, bool reverseDirection);
    static ArcBuildResultCLI BuildFromStartEndRadius(Vec3CLI start, Vec3CLI end, double radius, bool reverseDirection);
};

}} // namespace MyCAD::NativeCLI
