#include "AcDbTraceCLI.h"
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

    AcDbTraceCLI::AcDbTraceCLI(Vec3CLI p0, Vec3CLI p1, Vec3CLI p2, Vec3CLI p3)
    {
        Point0 = p0; Point1 = p1; Point2 = p2; Point3 = p3;
    }

    CadMeshCLI^ AcDbTraceCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        wd->Geometry->Polygon(gcnew array<Vec3CLI>{ Point0, Point1, Point3, Point2 });
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
