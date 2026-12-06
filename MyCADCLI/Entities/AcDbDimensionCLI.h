#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbDimensionCLI : public AcDbEntityCLI
    {
    public:
        property System::String^ DimKind;
        property Vec3CLI Point1;
        property Vec3CLI Point2;
        property Vec3CLI DimLinePoint;
        property System::String^ DimensionText;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Dimension; } }

        AcDbDimensionCLI(System::String^ dimKind, Vec3CLI p1, Vec3CLI p2, Vec3CLI dimPt, System::String^ text);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
