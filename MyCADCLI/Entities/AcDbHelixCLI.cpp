#include "AcDbHelixCLI.h"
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

    AcDbHelixCLI::AcDbHelixCLI(Vec3CLI basePoint, double baseRadius, double topRadius, double turns, double height)
    {
        AxisBasePoint = basePoint;
        AxisVector = V3(0, 0, 1);
        BaseRadius = baseRadius;
        TopRadius = topRadius;
        Turns = turns;
        Height = height;
        Clockwise = false;
    }

    CadMeshCLI^ AcDbHelixCLI::ToMesh()
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        int segs = std::max(16, static_cast<int>(Turns * 24.0));
        auto pts = gcnew array<Vec3CLI>(segs + 1);
        double dirSign = Clockwise ? -1.0 : 1.0;
        for (int i = 0; i <= segs; ++i)
        {
            double t = static_cast<double>(i) / segs;
            double ang = dirSign * t * Turns * 2.0 * 3.14159265358979323846;
            double r = BaseRadius + (TopRadius - BaseRadius) * t;
            pts[i] = V3(
                AxisBasePoint.X + r * std::cos(ang),
                AxisBasePoint.Y + r * std::sin(ang),
                AxisBasePoint.Z + Height * t);
        }
        wd->Geometry->Polyline(pts, AxisVector, IntPtr::Zero);
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
