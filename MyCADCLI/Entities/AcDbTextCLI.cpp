#include "AcDbTextCLI.h"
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

AcDbTextCLI::AcDbTextCLI(Vec3CLI position, String^ text, double height)
{
    Position = position; TextString = text; Height = height; Rotation = 0;
}

CadMeshCLI^ AcDbTextCLI::ToMesh()
{
    float w = Math::Max(5.0f, (TextString ? TextString->Length : 1) * static_cast<float>(Height) * 0.6f);
    float h = static_cast<float>(Height);
    return MakeWireMeshVec(
        {
            Position.X, Position.Y, Position.Z,
            Position.X + w, Position.Y, Position.Z,
            Position.X + w, Position.Y + h, Position.Z,
            Position.X, Position.Y + h, Position.Z
        },
        { 0, 1, 1, 2, 2, 3, 3, 0 });
}

} // namespace NativeCLI
} // namespace MyCAD
