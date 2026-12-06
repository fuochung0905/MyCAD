#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbLineCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI StartPoint;
        property Vec3CLI EndPoint;
        property double Length { double get(); }
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Line; } }

        AcDbLineCLI(Vec3CLI start, Vec3CLI end);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
