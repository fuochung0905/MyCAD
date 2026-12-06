#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbBlockReferenceCLI : public AcDbEntityCLI
    {
    public:
        property System::String^ BlockName;
        property Vec3CLI Position;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::BlockReference; } }

        AcDbBlockReferenceCLI(System::String^ blockName, Vec3CLI position);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
