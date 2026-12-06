#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbFaceCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Vertex0;
        property Vec3CLI Vertex1;
        property Vec3CLI Vertex2;
        property Vec3CLI Vertex3;
        property bool HasFourVertices;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Face3d; } }

        AcDbFaceCLI(Vec3CLI v0, Vec3CLI v1, Vec3CLI v2);
        AcDbFaceCLI(Vec3CLI v0, Vec3CLI v1, Vec3CLI v2, Vec3CLI v3);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
