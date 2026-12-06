#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPlaneSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbPlaneSurfaceCLI(Vec3CLI origin, double width, double height);
    };

} // namespace NativeCLI
} // namespace MyCAD
