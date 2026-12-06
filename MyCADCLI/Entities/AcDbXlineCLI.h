#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbXlineCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI BasePoint;
        property Vec3CLI UnitDir;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Xline; } }

        AcDbXlineCLI(Vec3CLI basePoint, Vec3CLI unitDir);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
