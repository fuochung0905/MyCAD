#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbShapeCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property System::String^ Name;
        property double Size;
        property double Rotation;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Shape; } }

        AcDbShapeCLI(Vec3CLI position, System::String^ name, double size);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
