#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbEllipseCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Center;
        property double MajorRadius;
        property double MinorRadius;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Ellipse; } }

        AcDbEllipseCLI(Vec3CLI center, double majorRadius, double minorRadius);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
