#include "AcDbCameraCLI.h"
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

    AcDbCameraCLI::AcDbCameraCLI(Vec3CLI position, Vec3CLI target, double lensLength)
    {
        Position = position; Target = target; LensLength = lensLength;
    }

    CadMeshCLI^ AcDbCameraCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        wd->Geometry->Polyline(gcnew array<Vec3CLI>{ Position, Target }, V3(0, 0, 1), IntPtr::Zero);
        wd->Geometry->AppendCadMesh(AcDbMeshHelperCLI::BuildRectMesh(Position, 6.0, 4.0));
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
