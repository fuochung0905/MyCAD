#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbAttributeDefinitionCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property System::String^ Tag;
        property System::String^ Prompt;
        property System::String^ TextString;
        property double Height;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::AttributeDefinition; } }

        AcDbAttributeDefinitionCLI(Vec3CLI position, System::String^ tag, System::String^ prompt, System::String^ defaultText, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
