#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbRasterImageCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Origin;
        property double Width;
        property double Height;
        property System::String^ ImagePath;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::RasterImage; } }

        AcDbRasterImageCLI(Vec3CLI origin, double width, double height, System::String^ imagePath);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
