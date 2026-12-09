#pragma once
#include "../../CadCoreCLI.h"

namespace MyCAD { namespace NativeCLI {

public ref class CommandLineCLI abstract sealed
{
public:
    static System::String^ ResolveAlias(System::String^ raw);

    static Vec3CLI ApplyOrtho(Vec3CLI basePoint, Vec3CLI rawPoint);

    static bool TryParsePoint(
        System::String^ input,
        [System::Runtime::InteropServices::Out] Vec3CLI% point);

    static bool TryResolvePointInput(
        System::String^ input,
        bool hasBasePoint,
        Vec3CLI basePoint,
        Vec3CLI cursorPoint,
        bool orthoEnabled,
        [System::Runtime::InteropServices::Out] Vec3CLI% resolvedPoint);
};

}} // namespace MyCAD::NativeCLI
