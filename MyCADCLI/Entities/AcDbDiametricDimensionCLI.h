#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbDiametricDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        AcDbDiametricDimensionCLI(Vec3CLI chordPoint, Vec3CLI farChordPoint, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
