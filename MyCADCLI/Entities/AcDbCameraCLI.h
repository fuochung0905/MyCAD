#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbCameraCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property Vec3CLI Target;
        property double LensLength;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Camera; } }

        AcDbCameraCLI(Vec3CLI position, Vec3CLI target, double lensLength);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
