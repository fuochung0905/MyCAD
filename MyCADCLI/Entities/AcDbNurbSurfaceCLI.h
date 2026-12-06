#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSurfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbNurbSurfaceCLI sealed : public AcDbSurfaceCLI
    {
    public:
        AcDbNurbSurfaceCLI(int uCount, int vCount, double span);
    };

} // namespace NativeCLI
} // namespace MyCAD
