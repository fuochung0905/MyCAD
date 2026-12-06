#include "AcDbArcCLI.h"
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

AcDbArcCLI::AcDbArcCLI(Vec3CLI center, double radius, double startAngleRad, double endAngleRad)
{
    Center = center;
    Radius = radius;
    StartAngle = startAngleRad;
    EndAngle = endAngleRad;
    Normal = Vec3CLI{ 0, 0, 1 };
}

CadMeshCLI^ AcDbArcCLI::ToMesh()
{
    const int segs = 32;
    double s = StartAngle;
    double eAng = EndAngle;
    if (eAng < s) eAng += 2.0 * Math::PI;
    std::vector<float> v;
    std::vector<int> e;
    for (int i = 0; i <= segs; ++i)
    {
        double a = s + (eAng - s) * i / segs;
        v.push_back(static_cast<float>(Center.X + Radius * Math::Cos(a)));
        v.push_back(static_cast<float>(Center.Y + Radius * Math::Sin(a)));
        v.push_back(Center.Z);
        if (i < segs) { e.push_back(i); e.push_back(i + 1); }
    }
    return MakeWireMeshVec(v, e);
}

} // namespace NativeCLI
} // namespace MyCAD
