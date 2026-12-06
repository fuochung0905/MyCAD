#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDb3dSolidCLI sealed : public AcDbEntityCLI
    {
    private:
        CadMeshCLI^ _mesh;

    public:
        property System::String^ PrimitiveType;
        virtual property AcDbEntityKindCLI Kind { AcDbEntityKindCLI get() override { return AcDbEntityKindCLI::Solid3d; } }

        AcDb3dSolidCLI(System::String^ primitiveType, CadMeshCLI^ mesh);
        static AcDb3dSolidCLI^ CreateBox(float dx, float dy, float dz);
        static AcDb3dSolidCLI^ CreateCylinder(float radius, float height, int segments);
        static AcDb3dSolidCLI^ CreateSphere(float radius, int rings, int sectors);
        static AcDb3dSolidCLI^ CreateCone(float radius, float height, int segments);
        static AcDb3dSolidCLI^ CreateWedge(float dx, float dy, float dz);
        static AcDb3dSolidCLI^ CreatePyramid(float baseSize, float height);
        static AcDb3dSolidCLI^ CreateTorus(float majorRadius, float minorRadius, int majorSegs, int minorSegs);

        virtual CadMeshCLI^ ToMesh() override { return _mesh; }
    };

} // namespace NativeCLI
} // namespace MyCAD
