#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public value struct BoxBoundsResultCLI
{
    bool IsValid;
    bool Is3D;
    float MinX;
    float MinY;
    float MinZ;
    float MaxX;
    float MaxY;
    float MaxZ;
    float CenterX;
    float CenterY;
    float CenterZ;
    float Dx;
    float Dy;
    float Dz;
};

public ref class BoxCommandCLI abstract sealed
{
public:
    static BoxBoundsResultCLI ComputeBaseBounds(Vec3CLI p0, Vec3CLI p1OrCursor, bool centerMode, bool cubeMode);
    static BoxBoundsResultCLI ComputeBoxFromCursor(Vec3CLI p0, Vec3CLI p1, Vec3CLI heightCursor, bool centerMode);
    static BoxBoundsResultCLI ComputeBoxFromHeight(Vec3CLI p0, Vec3CLI p1, double height, bool centerMode);
    static BoxBoundsResultCLI ComputeCube(Vec3CLI p0, double side, bool centerMode);
    static float ComputeHeightFromRay(Vec3CLI anchorXy, float baseZ, Vec3CLI rayOrigin, Vec3CLI rayDir);
};

}} // namespace MyCAD::NativeCLI
