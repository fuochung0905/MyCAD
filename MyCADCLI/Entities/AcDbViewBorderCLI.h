#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbViewBorderCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI CenterPoint;
        property double Width;
        property double Height;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::ViewBorder; } }

        AcDbViewBorderCLI(Vec3CLI center, double width, double height);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
