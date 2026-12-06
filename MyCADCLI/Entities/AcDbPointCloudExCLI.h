#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbPointCloudCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbPointCloudExCLI sealed : public AcDbPointCloudCLI
    {
    public:
        property System::String^ SourceFile;
        AcDbPointCloudExCLI(System::String^ sourceFile);
    };

} // namespace NativeCLI
} // namespace MyCAD
