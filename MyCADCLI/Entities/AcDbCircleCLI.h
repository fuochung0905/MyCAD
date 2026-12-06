#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbCircleCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Center;
        property double Radius;
        property Vec3CLI Normal;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Circle; } }

        AcDbCircleCLI(Vec3CLI center, double radius);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
