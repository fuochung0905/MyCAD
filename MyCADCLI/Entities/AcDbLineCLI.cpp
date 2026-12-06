#include "AcDbLineCLI.h"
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

AcDbLineCLI::AcDbLineCLI(Vec3CLI start, Vec3CLI end)
{
    StartPoint = start;
    EndPoint = end;
}

double AcDbLineCLI::Length::get()
{
    double dx = EndPoint.X - StartPoint.X;
    double dy = EndPoint.Y - StartPoint.Y;
    double dz = EndPoint.Z - StartPoint.Z;
    return Math::Sqrt(dx * dx + dy * dy + dz * dz);
}

CadMeshCLI^ AcDbLineCLI::ToMesh()
{
    return MakeWireMeshVec(
        { StartPoint.X, StartPoint.Y, StartPoint.Z, EndPoint.X, EndPoint.Y, EndPoint.Z },
        { 0, 1 });
}

} // namespace NativeCLI
} // namespace MyCAD
