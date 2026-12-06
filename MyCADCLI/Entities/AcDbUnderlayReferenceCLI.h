#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbUnderlayReferenceCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property double Width;
        property double Height;
        property System::String^ FilePath;
        property System::String^ UnderlayType;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::UnderlayReference; } }

        AcDbUnderlayReferenceCLI(Vec3CLI position, double width, double height, System::String^ filePath, System::String^ underlayType);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
