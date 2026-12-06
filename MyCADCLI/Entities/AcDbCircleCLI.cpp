#include "AcDbCircleCLI.h"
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

AcDbCircleCLI::AcDbCircleCLI(Vec3CLI center, double radius)
{
    Center = center;
    Radius = radius;
    Normal = Vec3CLI{ 0, 0, 1 };
}

CadMeshCLI^ AcDbCircleCLI::ToMesh()
{
    const int segs = 48;
    std::vector<float> v;
    std::vector<int> e;
    for (int i = 0; i < segs; ++i)
    {
        double a = (2.0 * Math::PI * i) / segs;
        v.push_back(static_cast<float>(Center.X + Radius * Math::Cos(a)));
        v.push_back(static_cast<float>(Center.Y + Radius * Math::Sin(a)));
        v.push_back(Center.Z);
        e.push_back(i);
        e.push_back((i + 1) % segs);
    }
    return MakeWireMeshVec(v, e);
}

} // namespace NativeCLI
} // namespace MyCAD
