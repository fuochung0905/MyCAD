#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPolyFaceMeshCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ Vertices;
        property System::Collections::Generic::List<int>^ Faces;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::PolyFaceMesh; } }

        AcDbPolyFaceMeshCLI();
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
