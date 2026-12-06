#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPointCloudCLI : public AcDbEntityCLI
    {
    public:
        property System::Collections::Generic::List<Vec3CLI>^ Points;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::PointCloud; } }

        AcDbPointCloudCLI();
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
