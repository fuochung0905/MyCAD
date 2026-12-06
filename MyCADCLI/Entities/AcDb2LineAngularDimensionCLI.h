#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDb2LineAngularDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        AcDb2LineAngularDimensionCLI(Vec3CLI p1, Vec3CLI p2, Vec3CLI arcPt, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
