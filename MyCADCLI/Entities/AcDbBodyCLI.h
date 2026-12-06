#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbBodyCLI sealed : public AcDbEntityCLI
    {
    private:
        CadMeshCLI^ _mesh;
    public:
        property System::String^ Description;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Body; } }

        AcDbBodyCLI(System::String^ description, CadMeshCLI^ mesh);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
