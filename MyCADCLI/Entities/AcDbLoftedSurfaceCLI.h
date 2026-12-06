#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbLoftedSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbLoftedSurfaceCLI(double baseRadius, double topRadius, double height);
    };

} // namespace NativeCLI
} // namespace MyCAD
