#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbBlockReferenceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbMInsertBlockCLI sealed : public AcDbBlockReferenceCLI
    {
    public:
        property int Rows;
        property int Columns;
        property double RowSpacing;
        property double ColumnSpacing;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::MInsertBlock; } }

        AcDbMInsertBlockCLI(System::String^ blockName, Vec3CLI position, int rows, int cols, double rowSpacing, double colSpacing);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
