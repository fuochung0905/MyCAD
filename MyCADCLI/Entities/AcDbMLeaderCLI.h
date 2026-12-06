#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbMLeaderCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<System::Collections::Generic::List<Vec3CLI>^>^ LeaderLines;
        property Vec3CLI TextLocation;
        property System::String^ TextContents;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::MLeader; } }

        AcDbMLeaderCLI(Vec3CLI arrowPt, Vec3CLI landingPt, System::String^ text);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
