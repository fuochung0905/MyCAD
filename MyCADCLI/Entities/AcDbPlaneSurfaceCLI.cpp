#include "AcDbPlaneSurfaceCLI.h"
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

    AcDbPlaneSurfaceCLI::AcDbPlaneSurfaceCLI(Vec3CLI origin, double width, double height)
        : AcDbSurfaceCLI("PlaneSurface", nullptr)
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        float hw = static_cast<float>(width * 0.5);
        float hh = static_cast<float>(height * 0.5);
        wd->Geometry->Polygon(gcnew array<Vec3CLI>{
            V3(origin.X - hw, origin.Y - hh, origin.Z),
            V3(origin.X + hw, origin.Y - hh, origin.Z),
            V3(origin.X + hw, origin.Y + hh, origin.Z),
            V3(origin.X - hw, origin.Y + hh, origin.Z)
        });
        _mesh = wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
