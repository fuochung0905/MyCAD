#include "AcDbGeoPositionMarkerCLI.h"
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

    AcDbGeoPositionMarkerCLI::AcDbGeoPositionMarkerCLI(Vec3CLI position, double radius, String^ notes)
    {
        Position = position; Radius = radius; Notes = notes;
    }

    CadMeshCLI^ AcDbGeoPositionMarkerCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        wd->Geometry->Circle(Position, Radius, V3(0, 0, 1));
        wd->Geometry->Polyline(gcnew array<Vec3CLI>{ Position, V3(Position.X, Position.Y, Position.Z + Radius * 2.0) }, V3(0, 0, 1), IntPtr::Zero);
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
