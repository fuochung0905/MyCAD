#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbRotatedDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        property double Rotation;
        AcDbRotatedDimensionCLI(double rotationRad, Vec3CLI p1, Vec3CLI p2, Vec3CLI dimPt, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
