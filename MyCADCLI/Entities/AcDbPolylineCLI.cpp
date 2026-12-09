#include "AcDbPolylineCLI.h"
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
        int AppendPoint(std::vector<float>& v, double x, double y, double z)
        {
            int idx = static_cast<int>(v.size() / 3);
            v.push_back(static_cast<float>(x));
            v.push_back(static_cast<float>(y));
            v.push_back(static_cast<float>(z));
            return idx;
        }

        int AppendBulgeSegment(
            std::vector<float>& v, std::vector<int>& e,
            PolylineVertexCLI a, PolylineVertexCLI b, double elevation, int startIdx)
        {
            double bulge = a.Bulge;
            double dx = b.X - a.X;
            double dy = b.Y - a.Y;
            double chord = std::sqrt(dx * dx + dy * dy);
            if (std::abs(bulge) < 1e-6 || chord < 1e-6)
            {
                int endIdx = AppendPoint(v, b.X, b.Y, elevation);
                e.push_back(startIdx);
                e.push_back(endIdx);
                return endIdx;
            }

            double theta = 4.0 * std::atan(bulge);
            double halfTheta = theta * 0.5;
            double sinHalf = std::sin(std::abs(halfTheta));
            if (sinHalf < 1e-6)
            {
                int endIdx = AppendPoint(v, b.X, b.Y, elevation);
                e.push_back(startIdx);
                e.push_back(endIdx);
                return endIdx;
            }

            double radius = chord / (2.0 * sinHalf);
            double mx = (a.X + b.X) * 0.5;
            double my = (a.Y + b.Y) * 0.5;
            double nx = -dy / chord;
            double ny = dx / chord;
            double h = (chord * 0.5) / std::tan(halfTheta);
            double cx = mx + nx * h;
            double cy = my + ny * h;
            double a0 = std::atan2(a.Y - cy, a.X - cx);

            int steps = std::clamp(static_cast<int>(std::ceil(std::abs(theta) * 16.0)), 8, 48);
            int prevIdx = startIdx;
            for (int s = 1; s <= steps; ++s)
            {
                double t = static_cast<double>(s) / steps;
                double ang = a0 + theta * t;
                int ptIdx = (s == steps)
                    ? AppendPoint(v, b.X, b.Y, elevation)
                    : AppendPoint(v, cx + radius * std::cos(ang), cy + radius * std::sin(ang), elevation);
                e.push_back(prevIdx);
                e.push_back(ptIdx);
                prevIdx = ptIdx;
            }
            return prevIdx;
        }
    }

AcDbPolylineCLI::AcDbPolylineCLI(bool closed)
{
    Vertices = gcnew List<PolylineVertexCLI>();
    Closed = closed;
    Elevation = 0.0;
}

CadMeshCLI^ AcDbPolylineCLI::ToMesh()
{
    std::vector<float> v;
    std::vector<int> e;
    int n = Vertices->Count;
    if (n == 0) return MakeWireMeshVec(v, e);

    int curIdx = AppendPoint(v, Vertices[0].X, Vertices[0].Y, Elevation);
    for (int i = 0; i + 1 < n; ++i)
    {
        curIdx = AppendBulgeSegment(v, e, Vertices[i], Vertices[i + 1], Elevation, curIdx);
    }
    if (Closed && n > 2)
    {
        AppendBulgeSegment(v, e, Vertices[n - 1], Vertices[0], Elevation, curIdx);
    }
    return MakeWireMeshVec(v, e);
}

} // namespace NativeCLI
} // namespace MyCAD
