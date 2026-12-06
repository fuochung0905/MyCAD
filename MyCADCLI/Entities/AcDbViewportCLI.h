#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbViewportCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI CenterPoint;
        property double Width;
        property double Height;
        property double CustomScale;
        property int Number;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Viewport; } }

        AcDbViewportCLI(Vec3CLI center, double width, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
