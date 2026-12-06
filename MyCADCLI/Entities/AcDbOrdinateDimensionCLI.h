#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbDimensionCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbOrdinateDimensionCLI sealed : public AcDbDimensionCLI
    {
    public:
        property bool UsingXAxis;
        AcDbOrdinateDimensionCLI(bool useXAxis, Vec3CLI definingPt, Vec3CLI leaderEndPt, System::String^ text);
    };

} // namespace NativeCLI
} // namespace MyCAD
