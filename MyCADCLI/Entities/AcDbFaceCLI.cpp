#include "AcDbFaceCLI.h"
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

    AcDbFaceCLI::AcDbFaceCLI(Vec3CLI v0, Vec3CLI v1, Vec3CLI v2)
    {
        Vertex0 = v0; Vertex1 = v1; Vertex2 = v2; Vertex3 = v2;
        HasFourVertices = false;
    }

    AcDbFaceCLI::AcDbFaceCLI(Vec3CLI v0, Vec3CLI v1, Vec3CLI v2, Vec3CLI v3)
    {
        Vertex0 = v0; Vertex1 = v1; Vertex2 = v2; Vertex3 = v3;
        HasFourVertices = true;
    }

    CadMeshCLI^ AcDbFaceCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        if (HasFourVertices) wd->Geometry->Polygon(gcnew array<Vec3CLI>{ Vertex0, Vertex1, Vertex2, Vertex3 });
        else wd->Geometry->Polygon(gcnew array<Vec3CLI>{ Vertex0, Vertex1, Vertex2 });
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
