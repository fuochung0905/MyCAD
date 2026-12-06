#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbAttributeCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property System::String^ Tag;
        property System::String^ TextString;
        property double Height;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Attribute; } }

        AcDbAttributeCLI(Vec3CLI position, System::String^ tag, System::String^ value, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
