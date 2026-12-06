#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbLightCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property Vec3CLI TargetLocation;
        property System::String^ LightType;
        property double Intensity;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Light; } }

        AcDbLightCLI(Vec3CLI position, System::String^ lightType, double intensity);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
