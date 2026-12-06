#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbSweptSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbSweptSurfaceCLI(double radius, double length);
    };

} // namespace NativeCLI
} // namespace MyCAD
