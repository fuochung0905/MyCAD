#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbMTextCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Location;
        property System::String^ Contents;
        property double TextHeight;
        property double Width;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::MText; } }

        AcDbMTextCLI(Vec3CLI location, System::String^ contents, double height, double width);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
