#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbRevolvedSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbRevolvedSurfaceCLI(double radius, double height, int segments);
    };

} // namespace NativeCLI
} // namespace MyCAD
