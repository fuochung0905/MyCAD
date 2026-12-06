#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbTraceCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Point0;
        property Vec3CLI Point1;
        property Vec3CLI Point2;
        property Vec3CLI Point3;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Trace; } }

        AcDbTraceCLI(Vec3CLI p0, Vec3CLI p1, Vec3CLI p2, Vec3CLI p3);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
