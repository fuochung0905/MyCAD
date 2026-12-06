#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbSubDMeshCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ Vertices;
        property System::Collections::Generic::List<int>^ FaceArray;
        property int SubdivisionLevel;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::SubDMesh; } }

        AcDbSubDMeshCLI();
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
