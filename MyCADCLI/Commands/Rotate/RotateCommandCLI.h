#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public ref class RotateCommandCLI abstract sealed
{
public:
    static void RotateMeshXY(CadMeshCLI^ mesh, float offsetX, float offsetY, float baseX, float baseY, double angleDeg);
};

}} // namespace MyCAD::NativeCLI
