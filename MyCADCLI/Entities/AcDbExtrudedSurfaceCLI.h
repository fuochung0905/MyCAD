#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbExtrudedSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbExtrudedSurfaceCLI(double width, double depth, double height);
    };

} // namespace NativeCLI
} // namespace MyCAD
