#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbRayCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI BasePoint;
        property Vec3CLI UnitDir;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Ray; } }

        AcDbRayCLI(Vec3CLI basePoint, Vec3CLI unitDir);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
