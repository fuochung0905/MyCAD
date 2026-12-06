#include "AcDbNurbSurfaceCLI.h"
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

    AcDbNurbSurfaceCLI::AcDbNurbSurfaceCLI(int uCount, int vCount, double span)
        : AcDbSurfaceCLI("NurbSurface", nullptr)
    {
        int rows = std::max(2, uCount);
        int cols = std::max(2, vCount);
        auto verts = gcnew array<Vec3CLI>(rows * cols);
        for (int r = 0; r < rows; ++r)
        {
            for (int c = 0; c < cols; ++c)
            {
                double u = static_cast<double>(r) / (rows - 1);
                double v = static_cast<double>(c) / (cols - 1);
                double z = std::sin(u * 3.14159) * std::sin(v * 3.14159) * (span * 0.25);
                verts[r * cols + c] = V3((u - 0.5) * span, (v - 0.5) * span, z);
            }
        }
        auto wd = gcnew AcGiWorldDrawCLI();
        wd->Geometry->Mesh(rows, cols, verts, nullptr);
        _mesh = wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
