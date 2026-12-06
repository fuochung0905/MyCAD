#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbHatchCLI sealed : public AcDbEntityCLI
    {
    public:
        property System::String^ PatternName;
        property double PatternScale;
        property double PatternAngle;
        property System::Collections::Generic::List<Vec3CLI>^ BoundaryLoop;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Hatch; } }

        AcDbHatchCLI(System::String^ patternName);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
