#include "AcDb3dSolidCLI.h"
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

AcDb3dSolidCLI::AcDb3dSolidCLI(String^ primitiveType, CadMeshCLI^ mesh)
{
    PrimitiveType = primitiveType;
    _mesh = mesh;
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateBox(float dx, float dy, float dz)
{
    return gcnew AcDb3dSolidCLI("Box", CadCoreCLI::GenerateBox(dx, dy, dz));
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateCylinder(float radius, float height, int segments)
{
    return gcnew AcDb3dSolidCLI("Cylinder", CadCoreCLI::GenerateCylinder(radius, height, segments));
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateSphere(float radius, int rings, int sectors)
{
    return gcnew AcDb3dSolidCLI("Sphere", CadCoreCLI::GenerateSphere(radius, rings, sectors));
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateCone(float radius, float height, int segments)
{
    int segs = Math::Max(8, segments);
    auto m = gcnew CadMeshCLI();
    m->Vertices = gcnew array<float>((segs + 2) * 3);
    m->Normals = gcnew array<float>((segs + 2) * 3);
    m->Triangles = gcnew array<int>(segs * 2 * 3);
    m->Edges = gcnew array<int>(segs * 2 * 2);

    float hz = height * 0.5f;
    m->Vertices[0] = 0; m->Vertices[1] = 0; m->Vertices[2] = hz;   // Apex
    m->Vertices[3] = 0; m->Vertices[4] = 0; m->Vertices[5] = -hz;  // Base center
    m->Normals[2] = 1; m->Normals[5] = -1;

    for (int i = 0; i < segs; ++i)
    {
        double a = (2.0 * Math::PI * i) / segs;
        float x = static_cast<float>(radius * Math::Cos(a));
        float y = static_cast<float>(radius * Math::Sin(a));
        int vi = i + 2;
        m->Vertices[vi * 3 + 0] = x; m->Vertices[vi * 3 + 1] = y; m->Vertices[vi * 3 + 2] = -hz;
        m->Normals[vi * 3 + 0] = static_cast<float>(Math::Cos(a));
        m->Normals[vi * 3 + 1] = static_cast<float>(Math::Sin(a));
        m->Normals[vi * 3 + 2] = 0.4f;

        int next = ((i + 1) % segs) + 2;
        m->Triangles[i * 6 + 0] = 0; m->Triangles[i * 6 + 1] = vi; m->Triangles[i * 6 + 2] = next;
        m->Triangles[i * 6 + 3] = 1; m->Triangles[i * 6 + 4] = next; m->Triangles[i * 6 + 5] = vi;

        m->Edges[i * 4 + 0] = vi; m->Edges[i * 4 + 1] = next;
        m->Edges[i * 4 + 2] = 0;  m->Edges[i * 4 + 3] = vi;
    }
    AabbCLI b{};
    b.Min = Vec3CLI{ -radius, -radius, -hz };
    b.Max = Vec3CLI{ radius, radius, hz };
    b.Size = Vec3CLI{ radius * 2, radius * 2, height };
    b.Radius = MathF::Sqrt(radius * radius + hz * hz);
    m->Bounds = b;
    return gcnew AcDb3dSolidCLI("Cone", m);
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateWedge(float dx, float dy, float dz)
{
    float hx = dx * 0.5f, hy = dy * 0.5f, hz = dz * 0.5f;
    auto m = gcnew CadMeshCLI();
    m->Vertices = gcnew array<float>{
        -hx,-hy,-hz,  hx,-hy,-hz,  hx, hy,-hz, -hx, hy,-hz,
        -hx,-hy, hz, -hx, hy, hz
    };
    m->Normals = gcnew array<float>{
        0,0,-1, 0,0,-1, 0,0,-1, 0,0,-1,
        0,0,1,  0,0,1
    };
    m->Triangles = gcnew array<int>{
        0,2,1, 0,3,2, // bottom
        0,1,4,        // front
        3,5,2,        // back
        0,4,5, 0,5,3, // left vertical
        1,2,5, 1,5,4  // sloped top
    };
    m->Edges = gcnew array<int>{ 0,1, 1,2, 2,3, 3,0, 4,5, 0,4, 3,5, 1,4, 2,5 };
    AabbCLI b{};
    b.Min = Vec3CLI{ -hx,-hy,-hz }; b.Max = Vec3CLI{ hx,hy,hz };
    b.Size = Vec3CLI{ dx,dy,dz }; b.Radius = MathF::Sqrt(hx*hx + hy*hy + hz*hz);
    m->Bounds = b;
    return gcnew AcDb3dSolidCLI("Wedge", m);
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreatePyramid(float baseSize, float height)
{
    float hs = baseSize * 0.5f, hz = height * 0.5f;
    auto m = gcnew CadMeshCLI();
    m->Vertices = gcnew array<float>{
        -hs,-hs,-hz,  hs,-hs,-hz,  hs, hs,-hz, -hs, hs,-hz,
        0, 0, hz
    };
    m->Normals = gcnew array<float>{
        -1,-1,-1, 1,-1,-1, 1,1,-1, -1,1,-1, 0,0,1
    };
    m->Triangles = gcnew array<int>{
        0,2,1, 0,3,2,
        0,1,4, 1,2,4, 2,3,4, 3,0,4
    };
    m->Edges = gcnew array<int>{ 0,1, 1,2, 2,3, 3,0, 0,4, 1,4, 2,4, 3,4 };
    AabbCLI b{};
    b.Min = Vec3CLI{ -hs,-hs,-hz }; b.Max = Vec3CLI{ hs,hs,hz };
    b.Size = Vec3CLI{ baseSize,baseSize,height }; b.Radius = MathF::Sqrt(hs*hs + hs*hs + hz*hz);
    m->Bounds = b;
    return gcnew AcDb3dSolidCLI("Pyramid", m);
}

AcDb3dSolidCLI^ AcDb3dSolidCLI::CreateTorus(float majorRadius, float minorRadius, int majorSegs, int minorSegs)
{
    int maj = Math::Max(12, majorSegs);
    int minS = Math::Max(8, minorSegs);
    auto m = gcnew CadMeshCLI();
    m->Vertices = gcnew array<float>(maj * minS * 3);
    m->Normals = gcnew array<float>(maj * minS * 3);
    m->Triangles = gcnew array<int>(maj * minS * 6);
    m->Edges = gcnew array<int>(maj * minS * 4);

    for (int i = 0; i < maj; ++i)
    {
        double u = 2.0 * Math::PI * i / maj;
        double cu = Math::Cos(u), su = Math::Sin(u);
        for (int j = 0; j < minS; ++j)
        {
            double v = 2.0 * Math::PI * j / minS;
            double cv = Math::Cos(v), sv = Math::Sin(v);
            int idx = i * minS + j;
            m->Vertices[idx * 3 + 0] = static_cast<float>((majorRadius + minorRadius * cv) * cu);
            m->Vertices[idx * 3 + 1] = static_cast<float>((majorRadius + minorRadius * cv) * su);
            m->Vertices[idx * 3 + 2] = static_cast<float>(minorRadius * sv);
            m->Normals[idx * 3 + 0] = static_cast<float>(cv * cu);
            m->Normals[idx * 3 + 1] = static_cast<float>(cv * su);
            m->Normals[idx * 3 + 2] = static_cast<float>(sv);

            int ni = (i + 1) % maj;
            int nj = (j + 1) % minS;
            int a = i * minS + j, b = ni * minS + j, c = ni * minS + nj, d = i * minS + nj;
            m->Triangles[idx * 6 + 0] = a; m->Triangles[idx * 6 + 1] = b; m->Triangles[idx * 6 + 2] = c;
            m->Triangles[idx * 6 + 3] = a; m->Triangles[idx * 6 + 4] = c; m->Triangles[idx * 6 + 5] = d;
            m->Edges[idx * 4 + 0] = a; m->Edges[idx * 4 + 1] = b;
            m->Edges[idx * 4 + 2] = a; m->Edges[idx * 4 + 3] = d;
        }
    }
    float r = majorRadius + minorRadius;
    AabbCLI bb{};
    bb.Min = Vec3CLI{ -r,-r,-minorRadius }; bb.Max = Vec3CLI{ r,r,minorRadius };
    bb.Size = Vec3CLI{ r*2, r*2, minorRadius*2 }; bb.Radius = r;
    m->Bounds = bb;
    return gcnew AcDb3dSolidCLI("Torus", m);
}

} // namespace NativeCLI
} // namespace MyCAD
