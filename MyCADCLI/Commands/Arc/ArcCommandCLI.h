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
};

}} // namespace MyCAD::NativeCLI
