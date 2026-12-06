#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPolygonMeshCLI sealed : public AcDbEntityCLI
    {
    public:
        property int MSize;
        property int NSize;
        property System::Collections::Generic::List<Vec3CLI>^ Vertices;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::PolygonMesh; } }

        AcDbPolygonMeshCLI(int mSize, int nSize);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
