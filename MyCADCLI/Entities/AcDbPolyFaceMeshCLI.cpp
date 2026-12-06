#include "AcDbPolyFaceMeshCLI.h"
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

    AcDbPolyFaceMeshCLI::AcDbPolyFaceMeshCLI()
    {
        Vertices = gcnew List<Vec3CLI>();
        Faces = gcnew List<int>();
    }

    CadMeshCLI^ AcDbPolyFaceMeshCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (Vertices->Count > 0 && Faces->Count > 0)
        {
            wd->Geometry->Shell(Vertices->ToArray(), Faces->ToArray());
        }
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
