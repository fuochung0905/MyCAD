#include "AcDbDimensionCLI.h"
#include <cmath>
#include <vector>
#include <algorithm>

using namespace System;
using namespace System::Collections::Generic;

namespace MyCAD {
namespace NativeCLI {

    namespace {
        inline Vec3CLI V3(double x, double y, double z)
        {
            return Vec3CLI{ static_cast<float>(x), static_cast<float>(y), static_cast<float>(z) };
        }

        CadMeshCLI^ MakeWireMeshVec(const std::vector<float>& verts, const std::vector<int>& edges)
        {
            auto va = gcnew array<float>(static_cast<int>(verts.size()));
            auto ea = gcnew array<int>(static_cast<int>(edges.size()));
            for (size_t i = 0; i < verts.size(); ++i) va[static_cast<int>(i)] = verts[i];
            for (size_t i = 0; i < edges.size(); ++i) ea[static_cast<int>(i)] = edges[i];
            return AcDbMeshHelperCLI::MakeWireMesh(va, ea);
        }
    }

AcDbDimensionCLI::AcDbDimensionCLI(String^ dimKind, Vec3CLI p1, Vec3CLI p2, Vec3CLI dimPt, String^ text)
{
    DimKind = dimKind; Point1 = p1; Point2 = p2; DimLinePoint = dimPt; DimensionText = text;
}

CadMeshCLI^ AcDbDimensionCLI::ToMesh()
{
    return MakeWireMeshVec(
        { Point1.X, Point1.Y, Point1.Z, Point2.X, Point2.Y, Point2.Z, DimLinePoint.X, DimLinePoint.Y, DimLinePoint.Z },
        { 0, 2, 1, 2 });
}

} // namespace NativeCLI
} // namespace MyCAD
