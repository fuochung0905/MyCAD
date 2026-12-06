#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbTextCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property System::String^ TextString;
        property double Height;
        property double Rotation;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Text; } }

        AcDbTextCLI(Vec3CLI position, System::String^ text, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
