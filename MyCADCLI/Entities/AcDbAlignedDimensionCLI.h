#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbAlignedDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        AcDbAlignedDimensionCLI(Vec3CLI p1, Vec3CLI p2, Vec3CLI dimPt, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
