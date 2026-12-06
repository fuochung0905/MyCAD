#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbRadialDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        AcDbRadialDimensionCLI(Vec3CLI center, Vec3CLI chordPoint, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
