#include "AcDb3dPolylineCLI.h"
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

AcDb3dPolylineCLI::AcDb3dPolylineCLI(bool closed)
{
    Points = gcnew List<Vec3CLI>();
    Closed = closed;
}

CadMeshCLI^ AcDb3dPolylineCLI::ToMesh()
{
    std::vector<float> v;
    std::vector<int> e;
    int n = Points->Count;
    for (int i = 0; i < n; ++i)
    {
        v.push_back(Points[i].X);
        v.push_back(Points[i].Y);
        v.push_back(Points[i].Z);
        if (i + 1 < n) { e.push_back(i); e.push_back(i + 1); }
    }
    if (Closed && n > 2) { e.push_back(n - 1); e.push_back(0); }
    return MakeWireMeshVec(v, e);
}

} // namespace NativeCLI
} // namespace MyCAD
