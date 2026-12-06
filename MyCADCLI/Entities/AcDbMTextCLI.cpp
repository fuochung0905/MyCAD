#include "AcDbMTextCLI.h"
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

AcDbMTextCLI::AcDbMTextCLI(Vec3CLI location, String^ contents, double height, double width)
{
    Location = location; Contents = contents; TextHeight = height; Width = width;
}

CadMeshCLI^ AcDbMTextCLI::ToMesh()
{
    float w = Width > 0 ? static_cast<float>(Width) : 40.0f;
    float h = static_cast<float>(TextHeight);
    return MakeWireMeshVec(
        {
            Location.X, Location.Y, Location.Z,
            Location.X + w, Location.Y, Location.Z,
            Location.X + w, Location.Y + h, Location.Z,
            Location.X, Location.Y + h, Location.Z
        },
        { 0, 1, 1, 2, 2, 3, 3, 0 });
}

} // namespace NativeCLI
} // namespace MyCAD
