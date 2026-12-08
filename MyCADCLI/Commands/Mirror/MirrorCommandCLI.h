#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public ref class MirrorCommandCLI abstract sealed
{
public:
    static array<float>^ MirrorVerticesXY(array<float>^ srcVertices, float offsetX, float offsetY,
                                          float p1X, float p1Y, float p2X, float p2Y);
};

}} // namespace MyCAD::NativeCLI
