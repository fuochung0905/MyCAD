#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbTableCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property System::String^ Title;
        property int Rows;
        property int Columns;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Table; } }

        AcDbTableCLI(Vec3CLI position, System::String^ title, int rows, int columns);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
