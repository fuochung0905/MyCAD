#include "CadCoreCLI.h"
#include "cad_core_c_api.h"
#include "gs_view.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <vector>

using namespace System;

namespace MyCAD {
namespace NativeCLI {

static CadMeshCLI^ MarshalMesh(
    Vec3* verts, int32_t vertCount,
    Vec3* norms,
    TriIndices* tris, int32_t triCount,
    EdgeIndices* edges, int32_t edgeCount,
    const AABB& aabb)
{
    auto mesh = gcnew CadMeshCLI();
    mesh->Vertices = gcnew array<float>(vertCount * 3);
    mesh->Normals = gcnew array<float>(vertCount * 3);
    mesh->Triangles = gcnew array<int>(triCount * 3);
    mesh->Edges = gcnew array<int>(edgeCount * 2);

    if (vertCount > 0 && verts != nullptr)
    {
        pin_ptr<float> pV = &mesh->Vertices[0];
        std::memcpy(pV, verts, static_cast<size_t>(vertCount) * sizeof(Vec3));
    }
    if (vertCount > 0 && norms != nullptr)
    {
        pin_ptr<float> pN = &mesh->Normals[0];
        std::memcpy(pN, norms, static_cast<size_t>(vertCount) * sizeof(Vec3));
    }
    if (triCount > 0 && tris != nullptr)
    {
        pin_ptr<int> pT = &mesh->Triangles[0];
        std::memcpy(pT, tris, static_cast<size_t>(triCount) * sizeof(TriIndices));
    }
    if (edgeCount > 0 && edges != nullptr)
    {
        pin_ptr<int> pE = &mesh->Edges[0];
        std::memcpy(pE, edges, static_cast<size_t>(edgeCount) * sizeof(EdgeIndices));
    }

    AabbCLI b;
    b.Min = Vec3CLI{ aabb.min_pt.x, aabb.min_pt.y, aabb.min_pt.z };
    b.Max = Vec3CLI{ aabb.max_pt.x, aabb.max_pt.y, aabb.max_pt.z };
    b.Center = Vec3CLI{ aabb.center.x, aabb.center.y, aabb.center.z };
    b.Size = Vec3CLI{ aabb.size.x, aabb.size.y, aabb.size.z };
    b.Radius = aabb.radius;
    mesh->Bounds = b;

    if (verts) cad_core_free_buffer(verts);
    if (norms) cad_core_free_buffer(norms);
    if (tris) cad_core_free_buffer(tris);
    if (edges) cad_core_free_buffer(edges);

    return mesh;
}

String^ CadCoreCLI::GetVersion()
{
    const char* ver = cad_core_get_version();
    return gcnew String(ver ? ver : "Unknown");
}

CadMeshCLI^ CadCoreCLI::GenerateBox(float dx, float dy, float dz)
{
    Vec3* v = nullptr; Vec3* n = nullptr; TriIndices* t = nullptr; EdgeIndices* e = nullptr;
    int32_t vc = 0, tc = 0, ec = 0;
    AABB aabb{};
    cad_core_generate_box(dx, dy, dz, &v, &vc, &n, &t, &tc, &e, &ec, &aabb);
    return MarshalMesh(v, vc, n, t, tc, e, ec, aabb);
}

CadMeshCLI^ CadCoreCLI::GenerateCylinder(float radius, float height, int segments)
{
    Vec3* v = nullptr; Vec3* n = nullptr; TriIndices* t = nullptr; EdgeIndices* e = nullptr;
    int32_t vc = 0, tc = 0, ec = 0;
    AABB aabb{};
    cad_core_generate_cylinder(radius, height, segments, &v, &vc, &n, &t, &tc, &e, &ec, &aabb);
    return MarshalMesh(v, vc, n, t, tc, e, ec, aabb);
}

CadMeshCLI^ CadCoreCLI::GenerateSphere(float radius, int rings, int sectors)
{
    Vec3* v = nullptr; Vec3* n = nullptr; TriIndices* t = nullptr; EdgeIndices* e = nullptr;
    int32_t vc = 0, tc = 0, ec = 0;
    AABB aabb{};
    cad_core_generate_sphere(radius, rings, sectors, &v, &vc, &n, &t, &tc, &e, &ec, &aabb);
    return MarshalMesh(v, vc, n, t, tc, e, ec, aabb);
}

CadMeshCLI^ CadCoreCLI::ClusterMeshLOD(CadMeshCLI^ mesh, float gridSize)
{
    if (mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3 ||
        mesh->Triangles == nullptr || mesh->Triangles->Length < 3)
        return mesh;

    pin_ptr<float> pInV = &mesh->Vertices[0];
    pin_ptr<int> pInT = &mesh->Triangles[0];

    Vec3* v = nullptr; Vec3* n = nullptr; TriIndices* t = nullptr; EdgeIndices* e = nullptr;
    int32_t vc = 0, tc = 0, ec = 0;
    cad_core_cluster_mesh(
        reinterpret_cast<const Vec3*>(pInV), mesh->Vertices->Length / 3,
        reinterpret_cast<const TriIndices*>(pInT), mesh->Triangles->Length / 3,
        gridSize,
        &v, &vc, &n, &t, &tc, &e, &ec);

    AABB aabb = {
        Vec3(mesh->Bounds.Min.X, mesh->Bounds.Min.Y, mesh->Bounds.Min.Z),
        Vec3(mesh->Bounds.Max.X, mesh->Bounds.Max.Y, mesh->Bounds.Max.Z),
        Vec3(mesh->Bounds.Center.X, mesh->Bounds.Center.Y, mesh->Bounds.Center.Z),
        Vec3(mesh->Bounds.Size.X, mesh->Bounds.Size.Y, mesh->Bounds.Size.Z),
        mesh->Bounds.Radius
    };
    return MarshalMesh(v, vc, n, t, tc, e, ec, aabb);
}

HitResultCLI CadCoreCLI::RaycastMesh(
    Vec3CLI rayOrigin,
    Vec3CLI rayDirection,
    Vec3CLI objectPosition,
    array<float>^ vertices,
    array<int>^ triangles,
    AabbCLI bounds)
{
    HitResultCLI outHit{};
    if (vertices == nullptr || triangles == nullptr || vertices->Length < 3 || triangles->Length < 3)
        return outHit;

    Ray3D ray{ Vec3(rayOrigin.X, rayOrigin.Y, rayOrigin.Z), Vec3(rayDirection.X, rayDirection.Y, rayDirection.Z) };
    Vec3 pos(objectPosition.X, objectPosition.Y, objectPosition.Z);
    AABB aabb{
        Vec3(bounds.Min.X, bounds.Min.Y, bounds.Min.Z),
        Vec3(bounds.Max.X, bounds.Max.Y, bounds.Max.Z),
        Vec3(bounds.Center.X, bounds.Center.Y, bounds.Center.Z),
        Vec3(bounds.Size.X, bounds.Size.Y, bounds.Size.Z),
        bounds.Radius
    };

    pin_ptr<float> pV = &vertices[0];
    pin_ptr<int> pT = &triangles[0];
    HitResult res{};
    cad_core_raycast_mesh(
        &ray, &pos,
        reinterpret_cast<const Vec3*>(pV), vertices->Length / 3,
        reinterpret_cast<const TriIndices*>(pT), triangles->Length / 3,
        &aabb, &res);

    outHit.Hit = res.hit != 0;
    outHit.T = res.t;
    outHit.FaceIndex = res.face_index;
    outHit.HitPoint = Vec3CLI{ res.hit_point.x, res.hit_point.y, res.hit_point.z };
    outHit.Normal = Vec3CLI{ res.normal.x, res.normal.y, res.normal.z };
    return outHit;
}

static inline void DrawLineBresenham(
    uint32_t* pixels, int w, int h,
    int x0, int y0, int x1, int y1,
    uint32_t color)
{
    int dx = std::abs(x1 - x0);
    int sx = x0 < x1 ? 1 : -1;
    int dy = -std::abs(y1 - y0);
    int sy = y0 < y1 ? 1 : -1;
    int err = dx + dy;

    while (true)
    {
        if (x0 >= 0 && x0 < w && y0 >= 0 && y0 < h)
            pixels[y0 * w + x0] = color;
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

array<Byte>^ CadCoreCLI::RenderIsometricPreviewBgra(
    int width,
    int height,
    array<float>^ worldEdgePoints,
    UInt32 bgColorBgra,
    UInt32 lineColorBgra,
    int maxEdgesLod)
{
    int w = std::max(16, std::min(4096, width));
    int h = std::max(16, std::min(4096, height));
    auto buffer = gcnew array<Byte>(w * h * 4);

    pin_ptr<Byte> pBuf = &buffer[0];
    uint32_t* pixels = reinterpret_cast<uint32_t*>(pBuf);
    std::fill(pixels, pixels + (w * h), bgColorBgra);

    if (worldEdgePoints == nullptr || worldEdgePoints->Length < 6)
        return buffer;

    int totalEdges = worldEdgePoints->Length / 6;
    int step = 1;
    if (maxEdgesLod > 0 && totalEdges > maxEdgesLod)
        step = std::max(1, totalEdges / maxEdgesLod);

    pin_ptr<float> pPts = &worldEdgePoints[0];
    const float cos30 = 0.86602540378f;
    const float sin30 = 0.5f;

    float minX = std::numeric_limits<float>::max();
    float maxX = std::numeric_limits<float>::lowest();
    float minY = std::numeric_limits<float>::max();
    float maxY = std::numeric_limits<float>::lowest();

    std::vector<float> proj((totalEdges / step + 1) * 4);
    int count = 0;

    for (int i = 0; i < totalEdges; i += step)
    {
        const float* e = pPts + i * 6;
        float x0 = (e[0] - e[1]) * cos30;
        float y0 = e[2] - (e[0] + e[1]) * sin30;
        float x1 = (e[3] - e[4]) * cos30;
        float y1 = e[5] - (e[3] + e[4]) * sin30;

        minX = std::min(minX, std::min(x0, x1));
        maxX = std::max(maxX, std::max(x0, x1));
        minY = std::min(minY, std::min(y0, y1));
        maxY = std::max(maxY, std::max(y0, y1));

        proj[count * 4 + 0] = x0;
        proj[count * 4 + 1] = y0;
        proj[count * 4 + 2] = x1;
        proj[count * 4 + 3] = y1;
        count++;
    }

    if (count == 0 || minX > maxX) return buffer;

    float rangeX = std::max(1.0f, maxX - minX);
    float rangeY = std::max(1.0f, maxY - minY);
    float midX = (minX + maxX) * 0.5f;
    float midY = (minY + maxY) * 0.5f;
    float scaleFit = std::min((w * 0.78f) / rangeX, (h * 0.78f) / rangeY);
    float cx = w * 0.5f;
    float cy = h * 0.5f;

    for (int i = 0; i < count; ++i)
    {
        int sx0 = static_cast<int>(std::lround(cx + (proj[i * 4 + 0] - midX) * scaleFit));
        int sy0 = static_cast<int>(std::lround(cy - (proj[i * 4 + 1] - midY) * scaleFit));
        int sx1 = static_cast<int>(std::lround(cx + (proj[i * 4 + 2] - midX) * scaleFit));
        int sy1 = static_cast<int>(std::lround(cy - (proj[i * 4 + 3] - midY) * scaleFit));
        DrawLineBresenham(pixels, w, h, sx0, sy0, sx1, sy1, lineColorBgra);
    }

    return buffer;
}

// ============================================================================
// GsViewCLI (Native C++ OpenGL GSView wrapper)
// ============================================================================

GsViewCLI::GsViewCLI(IntPtr parentHwnd, int width, int height)
{
    _disposed = false;
    _ctx = gs_view_create(parentHwnd.ToPointer(), width, height);
}

GsViewCLI::~GsViewCLI()
{
    this->!GsViewCLI();
}

GsViewCLI::!GsViewCLI()
{
    if (_disposed) return;
    _disposed = true;
    if (_ctx != nullptr)
    {
        gs_view_destroy(_ctx);
        _ctx = nullptr;
    }
}

IntPtr GsViewCLI::Hwnd::get()
{
    return _ctx ? IntPtr(gs_view_get_hwnd(_ctx)) : IntPtr::Zero;
}

void GsViewCLI::Resize(int width, int height)
{
    if (_ctx) gs_view_resize(_ctx, width, height);
}

void GsViewCLI::Clear()
{
    if (_ctx) gs_view_clear(_ctx);
}

void GsViewCLI::SetMesh(CadMeshCLI^ mesh)
{
    if (mesh == nullptr) { Clear(); return; }
    SetMeshRaw(mesh->Vertices, mesh->Normals, mesh->Triangles, mesh->Edges);
}

void GsViewCLI::AddMesh(CadMeshCLI^ mesh, float ox, float oy, float oz)
{
    if (!_ctx || mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3) return;
    pin_ptr<float> pV = &mesh->Vertices[0];
    pin_ptr<float> pN = (mesh->Normals != nullptr && mesh->Normals->Length >= 3) ? &mesh->Normals[0] : nullptr;
    pin_ptr<int> pT = (mesh->Triangles != nullptr && mesh->Triangles->Length >= 3) ? &mesh->Triangles[0] : nullptr;
    pin_ptr<int> pE = (mesh->Edges != nullptr && mesh->Edges->Length >= 2) ? &mesh->Edges[0] : nullptr;
    gs_view_add_mesh(
        _ctx,
        reinterpret_cast<const Vec3*>(pV), mesh->Vertices->Length / 3,
        pN ? reinterpret_cast<const Vec3*>(pN) : nullptr,
        pT ? reinterpret_cast<const TriIndices*>(pT) : nullptr, mesh->Triangles ? mesh->Triangles->Length / 3 : 0,
        pE ? reinterpret_cast<const EdgeIndices*>(pE) : nullptr, mesh->Edges ? mesh->Edges->Length / 2 : 0,
        ox, oy, oz);
}

void GsViewCLI::SetVisualStyle(GsVisualStyle style)
{
    if (_ctx) gs_view_set_visual_style(_ctx, static_cast<int>(style));
}

void GsViewCLI::SetSelectionMode(bool enabled)
{
    if (_ctx) gs_view_set_selection_mode(_ctx, enabled ? 1 : 0);
}

int GsViewCLI::GetSelectedIndex()
{
    return _ctx ? gs_view_get_selected_index(_ctx) : -1;
}

void GsViewCLI::SetSelectedIndex(int index)
{
    if (_ctx) gs_view_set_selected_index(_ctx, index);
}

int GsViewCLI::PickAt(int screenX, int screenY)
{
    return _ctx ? gs_view_pick_at(_ctx, screenX, screenY) : -1;
}

void GsViewCLI::SetAutoLod(bool enabled)
{
    if (_ctx) gs_view_set_auto_lod(_ctx, enabled ? 1 : 0);
}

void GsViewCLI::SetLodDebugColors(bool enabled)
{
    if (_ctx) gs_view_set_lod_debug_colors(_ctx, enabled ? 1 : 0);
}

void GsViewCLI::GetLodStats(int% lod0, int% lod1, int% lod2, int% lod3)
{
    int32_t l0 = 0, l1 = 0, l2 = 0, l3 = 0;
    if (_ctx) gs_view_get_lod_stats(_ctx, &l0, &l1, &l2, &l3);
    lod0 = l0; lod1 = l1; lod2 = l2; lod3 = l3;
}

void GsViewCLI::GetCursorInfo(
    int% screenX, int% screenY,
    float% worldX, float% worldY, float% worldZ,
    int% snapType,
    float% snapX, float% snapY, float% snapZ)
{
    int32_t sx = 0, sy = 0, st = 0;
    float wx = 0, wy = 0, wz = 0, snx = 0, sny = 0, snz = 0;
    if (_ctx) gs_view_get_cursor_info(_ctx, &sx, &sy, &wx, &wy, &wz, &st, &snx, &sny, &snz);
    screenX = sx; screenY = sy;
    worldX = wx; worldY = wy; worldZ = wz;
    snapType = st;
    snapX = snx; snapY = sny; snapZ = snz;
}

void GsViewCLI::SetCamera(float yawDeg, float pitchDeg)
{
    if (_ctx) gs_view_set_camera(_ctx, yawDeg, pitchDeg);
}

void GsViewCLI::GetCamera(float% yawDeg, float% pitchDeg)
{
    float y = 45.0f, p = 35.264f;
    if (_ctx) gs_view_get_camera(_ctx, &y, &p);
    yawDeg = y;
    pitchDeg = p;
}

void GsViewCLI::SetMeshRaw(array<float>^ vertices, array<float>^ normals, array<int>^ triangles, array<int>^ edges)
{
    if (!_ctx) return;
    if (vertices == nullptr || vertices->Length < 3) { Clear(); return; }

    pin_ptr<float> pV = &vertices[0];
    const Vec3* vPtr = reinterpret_cast<const Vec3*>(pV);
    int vCount = vertices->Length / 3;

    pin_ptr<float> pN = (normals != nullptr && normals->Length >= 3) ? &normals[0] : nullptr;
    const Vec3* nPtr = pN ? reinterpret_cast<const Vec3*>(pN) : nullptr;

    pin_ptr<int> pT = (triangles != nullptr && triangles->Length >= 3) ? &triangles[0] : nullptr;
    const TriIndices* tPtr = pT ? reinterpret_cast<const TriIndices*>(pT) : nullptr;
    int tCount = (triangles != nullptr) ? triangles->Length / 3 : 0;

    pin_ptr<int> pE = (edges != nullptr && edges->Length >= 2) ? &edges[0] : nullptr;
    const EdgeIndices* ePtr = pE ? reinterpret_cast<const EdgeIndices*>(pE) : nullptr;
    int eCount = (edges != nullptr) ? edges->Length / 2 : 0;

    gs_view_set_mesh(_ctx, vPtr, vCount, nPtr, tPtr, tCount, ePtr, eCount);
}

void GsViewCLI::SetViewPreset(GsViewPreset preset)
{
    if (_ctx) gs_view_set_view_preset(_ctx, static_cast<int>(preset));
}

void GsViewCLI::ZoomExtents()
{
    if (_ctx) gs_view_zoom_extents(_ctx);
}

void GsViewCLI::Render()
{
    if (_ctx) gs_view_render(_ctx);
}

} // namespace NativeCLI
} // namespace MyCAD
