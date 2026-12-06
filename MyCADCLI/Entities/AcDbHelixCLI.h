#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbHelixCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI AxisBasePoint;
        property Vec3CLI AxisVector;
        property double BaseRadius;
        property double TopRadius;
        property double Turns;
        property double Height;
        property bool Clockwise;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Helix; } }

        AcDbHelixCLI(Vec3CLI basePoint, double baseRadius, double topRadius, double turns, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
