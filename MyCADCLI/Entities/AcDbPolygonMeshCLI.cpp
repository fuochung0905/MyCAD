#include "AcDbPolygonMeshCLI.h"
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

    AcDbPolygonMeshCLI::AcDbPolygonMeshCLI(int mSize, int nSize)
    {
        MSize = std::max(2, mSize);
        NSize = std::max(2, nSize);
        Vertices = gcnew List<Vec3CLI>();
    }

    CadMeshCLI^ AcDbPolygonMeshCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (Vertices->Count >= MSize * NSize)
        {
            wd->Geometry->Mesh(MSize, NSize, Vertices->ToArray(), nullptr);
        }
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
