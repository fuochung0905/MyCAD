#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbSplineCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ ControlPoints;
        property bool Closed;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Spline; } }

        AcDbSplineCLI();
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
