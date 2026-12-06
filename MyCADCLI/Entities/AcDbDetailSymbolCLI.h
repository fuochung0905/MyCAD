#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbDetailSymbolCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI BoundaryCenter;
        property double Radius;
        property System::String^ Identifier;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::DetailSymbol; } }

        AcDbDetailSymbolCLI(Vec3CLI center, double radius, System::String^ identifier);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
