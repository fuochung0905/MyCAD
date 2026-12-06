#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbOle2FrameCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property double Width;
        property double Height;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Ole2Frame; } }

        AcDbOle2FrameCLI(Vec3CLI position, double width, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
