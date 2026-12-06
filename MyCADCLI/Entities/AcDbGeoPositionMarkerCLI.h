#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbGeoPositionMarkerCLI sealed : public AcDbEntityCLI
    {
    public:
        property Vec3CLI Position;
        property double Radius;
        property System::String^ Notes;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::GeoPositionMarker; } }

        AcDbGeoPositionMarkerCLI(Vec3CLI position, double radius, System::String^ notes);
        virtual CadMeshCLI^ ToMesh() override;
    };

} // namespace NativeCLI
} // namespace MyCAD
