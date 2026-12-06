#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbProxyEntityCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::String^ OriginalClassName;
        property System::String^ ApplicationDescription;
        property Vec3CLI Position;
        property double BoundingSize;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::ProxyEntity; } }

        AcDbProxyEntityCLI(System::String^ originalClassName, System::String^ appDescription, Vec3CLI position, double boundingSize);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
