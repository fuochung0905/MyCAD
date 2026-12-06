#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbSurfaceCLI : public AcDbEntityCLI
    {
    protected:
        CadMeshCLI^ _mesh;
    public:
        property System::String^ SurfaceKind;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Surface; } }

        AcDbSurfaceCLI(System::String^ surfaceKind, CadMeshCLI^ mesh);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
