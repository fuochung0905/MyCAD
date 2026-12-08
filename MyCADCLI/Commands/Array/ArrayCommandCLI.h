#pragma once

namespace MyCAD { namespace NativeCLI {

public ref class ArrayCommandCLI abstract sealed
{
public:
    static int ComputeRectangularOffsets(int rows, int cols, float rowSpacing, float colSpacing,
                                         [System::Runtime::InteropServices::Out] array<float>^% outDx,
                                         [System::Runtime::InteropServices::Out] array<float>^% outDy);
};

}} // namespace MyCAD::NativeCLI
