#include "AcDbWipeoutCLI.h"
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

    AcDbWipeoutCLI::AcDbWipeoutCLI(Vec3CLI minPt, Vec3CLI maxPt)
    {
        ClipBoundary = gcnew List<Vec3CLI>();
        ClipBoundary->Add(V3(minPt.X, minPt.Y, minPt.Z));
        ClipBoundary->Add(V3(maxPt.X, minPt.Y, minPt.Z));
        ClipBoundary->Add(V3(maxPt.X, maxPt.Y, minPt.Z));
        ClipBoundary->Add(V3(minPt.X, maxPt.Y, minPt.Z));
    }

    CadMeshCLI^ AcDbWipeoutCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (ClipBoundary->Count >= 3) wd->Geometry->Polygon(ClipBoundary->ToArray());
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
