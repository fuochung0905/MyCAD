#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbWipeoutCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ ClipBoundary;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Wipeout; } }

        AcDbWipeoutCLI(Vec3CLI minPt, Vec3CLI maxPt);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
