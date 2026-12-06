#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbFcfCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Location;
        property System::String^ Text;
        property double Height;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Tolerance; } }

        AcDbFcfCLI(Vec3CLI location, System::String^ text, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
