#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDb3PointAngularDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        property Vec3CLI CenterPoint;
        AcDb3PointAngularDimensionCLI(Vec3CLI center, Vec3CLI p1, Vec3CLI p2, Vec3CLI arcPt, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
