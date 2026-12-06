#include "AcDbMInsertBlockCLI.h"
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

    AcDbMInsertBlockCLI::AcDbMInsertBlockCLI(String^ blockName, Vec3CLI position, int rows, int cols, double rowSpacing, double colSpacing)
        : AcDbBlockReferenceCLI(blockName, position)
    {
        Rows = Math::Max(1, rows);
        Columns = Math::Max(1, cols);
        RowSpacing = rowSpacing;
        ColumnSpacing = colSpacing;
    }

    CadMeshCLI^ AcDbMInsertBlockCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        for (int r = 0; r < Rows; ++r)
        {
            for (int c = 0; c < Columns; ++c)
            {
                Vec3CLI p = V3(Position.X + c * ColumnSpacing, Position.Y + r * RowSpacing, Position.Z);
                wd->Geometry->AppendCadMesh(AcDbMeshHelperCLI::BuildRectMesh(p, 8.0, 8.0));
            }
        }
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
