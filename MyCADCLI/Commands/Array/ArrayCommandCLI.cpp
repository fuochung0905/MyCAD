#include "ArrayCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

int ArrayCommandCLI::ComputeRectangularOffsets(int rows, int cols, float rowSpacing, float colSpacing,
                                             array<float>^% outDx, array<float>^% outDy)
{
    int maxCount = rows * cols;
    if (maxCount <= 1)
    {
        outDx = gcnew array<float>(0);
        outDy = gcnew array<float>(0);
        return 0;
    }
    auto dx = gcnew array<float>(maxCount);
    auto dy = gcnew array<float>(maxCount);
    pin_ptr<float> pDx = &dx[0];
    pin_ptr<float> pDy = &dy[0];
    int count = cad_cmd_array_rect_offsets(rows, cols, rowSpacing, colSpacing, pDx, pDy, maxCount);
    outDx = gcnew array<float>(count);
    outDy = gcnew array<float>(count);
    System::Array::Copy(dx, outDx, count);
    System::Array::Copy(dy, outDy, count);
    return count;
}

}} // namespace MyCAD::NativeCLI
