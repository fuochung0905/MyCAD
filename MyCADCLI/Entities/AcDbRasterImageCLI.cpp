#include "AcDbRasterImageCLI.h"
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

    AcDbRasterImageCLI::AcDbRasterImageCLI(Vec3CLI origin, double width, double height, String^ imagePath)
    {
        Origin = origin; Width = width; Height = height; ImagePath = imagePath;
    }

    CadMeshCLI^ AcDbRasterImageCLI::ToMesh()
    {
        return AcDbMeshHelperCLI::BuildRectMesh(V3(Origin.X + Width * 0.5, Origin.Y + Height * 0.5, Origin.Z), Width, Height);
    }

} // namespace NativeCLI
} // namespace MyCAD
