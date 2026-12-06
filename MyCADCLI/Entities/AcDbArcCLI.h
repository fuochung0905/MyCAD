#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbArcCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Center;
        property double Radius;
        property double StartAngle;
        property double EndAngle;
        property Vec3CLI Normal;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Arc; } }

        AcDbArcCLI(Vec3CLI center, double radius, double startAngleRad, double endAngleRad);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
