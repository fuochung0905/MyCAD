#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public ref class ScaleCommandCLI abstract sealed
{
public:
    static void ScaleMesh3D(CadMeshCLI^ mesh, float offsetX, float offsetY, float offsetZ,
                            float baseX, float baseY, float baseZ, float factor);
};

}} // namespace MyCAD::NativeCLI
