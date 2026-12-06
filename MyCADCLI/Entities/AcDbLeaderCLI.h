#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbLeaderCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ Vertices;
        property bool HasArrowhead;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Leader; } }

        AcDbLeaderCLI();
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
