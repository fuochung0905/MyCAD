#include "AcDb2dPolylineCLI.h"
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

    AcDb2dPolylineCLI::AcDb2dPolylineCLI(bool closed)
    {
        Vertices = gcnew List<Vec3CLI>();
        Closed = closed;
        Elevation = 0.0;
    }

    CadMeshCLI^ AcDb2dPolylineCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (Vertices->Count >= 2)
        {
            int count = Vertices->Count + (Closed ? 1 : 0);
            auto pts = gcnew array<Vec3CLI>(count);
            for (int i = 0; i < Vertices->Count; ++i)
            {
                Vec3CLI v = Vertices[i];
                pts[i] = V3(v.X, v.Y, v.Z + Elevation);
            }
            if (Closed) pts[count - 1] = pts[0];
            wd->Geometry->Polyline(pts, V3(0, 0, 1), IntPtr::Zero);
        }
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
