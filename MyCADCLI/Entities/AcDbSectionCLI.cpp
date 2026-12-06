#include "AcDbSectionCLI.h"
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

    AcDbSectionCLI::AcDbSectionCLI(Vec3CLI start, Vec3CLI end, double height)
    {
        Vertices = gcnew List<Vec3CLI>();
        Vertices->Add(start);
        Vertices->Add(end);
        Height = height;
    }

    CadMeshCLI^ AcDbSectionCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (Vertices->Count >= 2)
        {
            Vec3CLI a = Vertices[0];
            Vec3CLI b = Vertices[1];
            wd->Geometry->Polygon(gcnew array<Vec3CLI>{
                a, b, V3(b.X, b.Y, b.Z + Height), V3(a.X, a.Y, a.Z + Height)
            });
        }
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
