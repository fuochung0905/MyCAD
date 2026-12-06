#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPolylineCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<PolylineVertexCLI>^ Vertices;
        property bool Closed;
        property double Elevation;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Polyline; } }

        AcDbPolylineCLI(bool closed);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
