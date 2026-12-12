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
    pin_ptr<float> pN = (mesh->Normals != nullptr && mesh->Normals->Length >= mesh->Vertices->Length) ? &mesh->Normals[0] : nullptr;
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

void GsViewCLI::SetPickMode(bool enabled)
{
    if (_ctx) gs_view_set_pick_mode(_ctx, enabled ? 1 : 0);
}

bool GsViewCLI::PopPendingPick(Vec3CLI% point)
{
    if (!_ctx)
    {
        point = Vec3CLI();
        return false;
    }
    float x = 0, y = 0, z = 0;
    if (gs_view_pop_pending_pick(_ctx, &x, &y, &z))
    {
        Vec3CLI v;
        v.X = x; v.Y = y; v.Z = z;
        point = v;
        return true;
    }
    point = Vec3CLI();
    return false;
}

void GsViewCLI::SetJigRubberBand(bool active, Vec3CLI basePoint, bool ortho, System::UInt32 rgb)
{
    if (!_ctx) return;
    ::Vec3 bp{ basePoint.X, basePoint.Y, basePoint.Z };
    gs_view_set_jig_rubberband(_ctx, active ? 1 : 0, bp, ortho ? 1 : 0, rgb);
}

void GsViewCLI::SetJigSegments(array<Vec3CLI>^ pts, System::UInt32 rgb)
{
    if (!_ctx) return;
    if (pts == nullptr || pts->Length < 2)
    {
        gs_view_clear_jig(_ctx);
        return;
    }
    pin_ptr<Vec3CLI> p = &pts[0];
    gs_view_set_jig_segments(_ctx, reinterpret_cast<const ::Vec3*>(p), pts->Length, rgb);
}

void GsViewCLI::ClearJig()
{
    if (_ctx) gs_view_clear_jig(_ctx);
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
    float y = -45.0f, p = 35.264f;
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

    pin_ptr<float> pN = (normals != nullptr && normals->Length >= vertices->Length) ? &normals[0] : nullptr;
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

bool GsViewCLI::GetExtents(Vec3CLI% minPoint, Vec3CLI% maxPoint)
{
    float mn[3] = {0, 0, 0}, mx[3] = {0, 0, 0};
    bool ok = _ctx && gs_view_get_extents(_ctx, mn, mx) != 0;
    minPoint.X = mn[0]; minPoint.Y = mn[1]; minPoint.Z = mn[2];
    maxPoint.X = mx[0]; maxPoint.Y = mx[1]; maxPoint.Z = mx[2];
    return ok;
}

void GsViewCLI::Render()
{
    if (_ctx) gs_view_render(_ctx);
}

// ============================================================================
// GsModelCLI (OdGsModel) + phan mo rong GsViewCLI theo OdGsView/OdGsDevice
// ============================================================================

namespace {
    // Ghim mang managed va goi gs_model_add_mesh (index < 0) hoac gs_model_update_mesh
    static int PushMeshToModel(void* model, int index, CadMeshCLI^ mesh, float ox, float oy, float oz)
    {
        if (model == nullptr || mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3) return -1;
        int vCount = mesh->Vertices->Length / 3;
        pin_ptr<float> pV = &mesh->Vertices[0];
        // Normals chi dung khi du so dinh; thieu thi native tu tinh
        bool hasN = mesh->Normals != nullptr && mesh->Normals->Length >= vCount * 3;
        pin_ptr<float> pN = hasN ? &mesh->Normals[0] : nullptr;
        bool hasT = mesh->Triangles != nullptr && mesh->Triangles->Length >= 3;
        pin_ptr<int> pT = hasT ? &mesh->Triangles[0] : nullptr;
        bool hasE = mesh->Edges != nullptr && mesh->Edges->Length >= 2;
        pin_ptr<int> pE = hasE ? &mesh->Edges[0] : nullptr;

        const Vec3* v = reinterpret_cast<const Vec3*>(pV);
        const Vec3* n = hasN ? reinterpret_cast<const Vec3*>(pN) : nullptr;
        const TriIndices* t = hasT ? reinterpret_cast<const TriIndices*>(pT) : nullptr;
        const EdgeIndices* e = hasE ? reinterpret_cast<const EdgeIndices*>(pE) : nullptr;
        int tCount = hasT ? mesh->Triangles->Length / 3 : 0;
        int eCount = hasE ? mesh->Edges->Length / 2 : 0;

        if (index < 0) {
            int added = gs_model_add_mesh(model, v, vCount, n, t, tCount, e, eCount, ox, oy, oz);
            if (added >= 0 && mesh->IsAnnotation)
                gs_model_set_mesh_annotations(model, &added, 1, 1);
            return added;
        }
        int updated = gs_model_update_mesh(model, index, v, vCount, n, t, tCount, e, eCount, ox, oy, oz);
        if (updated == 1)
            gs_model_set_mesh_annotations(model, &index, 1, mesh->IsAnnotation ? 1 : 0);
        return updated;
    }

    inline Vec3CLI ToVec(const float* p)
    {
        Vec3CLI v;
        v.X = p[0]; v.Y = p[1]; v.Z = p[2];
        return v;
    }
}

GsModelCLI::GsModelCLI(GsModelRenderType renderType)
{
    _disposed = false;
    _model = gs_model_create(static_cast<int32_t>(renderType));
}

GsModelCLI::~GsModelCLI()
{
    this->!GsModelCLI();
}

GsModelCLI::!GsModelCLI()
{
    if (_disposed) return;
    _disposed = true;
    if (_model != nullptr)
    {
        gs_model_release(_model);   // chi tha ref cua wrapper; view van giu model
        _model = nullptr;
    }
}

int GsModelCLI::Count::get() { return _model ? gs_model_get_count(_model) : 0; }

GsModelRenderType GsModelCLI::RenderType::get()
{
    return static_cast<GsModelRenderType>(_model ? gs_model_get_render_type(_model) : 0);
}

void GsModelCLI::RenderType::set(GsModelRenderType value)
{
    if (_model) gs_model_set_render_type(_model, static_cast<int32_t>(value));
}

bool GsModelCLI::Selectable::get() { return _model && gs_model_is_selectable(_model) != 0; }
void GsModelCLI::Selectable::set(bool value) { if (_model) gs_model_set_selectable(_model, value ? 1 : 0); }

GsRenderMode GsModelCLI::RenderModeOverride::get()
{
    return static_cast<GsRenderMode>(_model ? gs_model_get_render_mode_override(_model) : 7);
}

void GsModelCLI::RenderModeOverride::set(GsRenderMode value)
{
    if (_model) gs_model_set_render_mode_override(_model, static_cast<int32_t>(value));
}

void GsModelCLI::SetViewExtentsCalculation(bool enable)
{
    if (_model) gs_model_set_view_extents_calculation(_model, enable ? 1 : 0);
}

void GsModelCLI::SetNodeColor(int index, System::UInt32 rgb, bool useColor)
{
    if (_model) gs_model_set_node_color(_model, index, rgb, useColor ? 1 : 0);
}

int GsModelCLI::AddMesh(CadMeshCLI^ mesh, float ox, float oy, float oz)
{
    return PushMeshToModel(_model, -1, mesh, ox, oy, oz);
}

array<int>^ GsModelCLI::AddMeshesBatch(array<CadMeshCLI^>^ meshes)
{
    return AddMeshesBatch(meshes, nullptr);
}

array<int>^ GsModelCLI::AddMeshesBatch(array<CadMeshCLI^>^ meshes, array<System::UInt32>^ rgbColors)
{
    if (_model == nullptr || meshes == nullptr || meshes->Length == 0)
        return gcnew array<int>(0);

    int count = meshes->Length;
    std::vector<GsMeshDesc> descs(count);
    std::vector<int32_t> indices(count, -1);
    auto pins = gcnew System::Collections::Generic::List<System::Runtime::InteropServices::GCHandle>(count * 4);

    try
    {
        for (int i = 0; i < count; ++i)
        {
            CadMeshCLI^ m = meshes[i];
            GsMeshDesc d{};
            if (rgbColors != nullptr && i < rgbColors->Length && rgbColors[i] != 0xFFFFFFFFu)
            {
                d.color_rgb = rgbColors[i] & 0xFFFFFFu;
                d.has_color = 1;
            }
            if (m != nullptr && m->Vertices != nullptr && m->Vertices->Length >= 3)
            {
                auto hv = System::Runtime::InteropServices::GCHandle::Alloc(m->Vertices, System::Runtime::InteropServices::GCHandleType::Pinned);
                pins->Add(hv);
                d.vertices = reinterpret_cast<const Vec3*>(hv.AddrOfPinnedObject().ToPointer());
                d.vert_count = m->Vertices->Length / 3;

                if (m->Normals != nullptr && m->Normals->Length == m->Vertices->Length)
                {
                    auto hn = System::Runtime::InteropServices::GCHandle::Alloc(m->Normals, System::Runtime::InteropServices::GCHandleType::Pinned);
                    pins->Add(hn);
                    d.normals = reinterpret_cast<const Vec3*>(hn.AddrOfPinnedObject().ToPointer());
                }
                if (m->Triangles != nullptr && m->Triangles->Length >= 3)
                {
                    auto ht = System::Runtime::InteropServices::GCHandle::Alloc(m->Triangles, System::Runtime::InteropServices::GCHandleType::Pinned);
                    pins->Add(ht);
                    d.triangles = reinterpret_cast<const TriIndices*>(ht.AddrOfPinnedObject().ToPointer());
                    d.tri_count = m->Triangles->Length / 3;
                }
                if (m->Edges != nullptr && m->Edges->Length >= 2)
                {
                    auto he = System::Runtime::InteropServices::GCHandle::Alloc(m->Edges, System::Runtime::InteropServices::GCHandleType::Pinned);
                    pins->Add(he);
                    d.edges = reinterpret_cast<const EdgeIndices*>(he.AddrOfPinnedObject().ToPointer());
                    d.edge_count = m->Edges->Length / 2;
                }
            }
            descs[i] = d;
        }
        gs_model_add_meshes_batch(_model, descs.data(), count, indices.data());
        std::vector<int32_t> annotations;
        for (int i = 0; i < count; ++i) {
            if (indices[i] >= 0 && meshes[i] != nullptr && meshes[i]->IsAnnotation)
                annotations.push_back(indices[i]);
        }
        if (!annotations.empty())
            gs_model_set_mesh_annotations(_model, annotations.data(), static_cast<int32_t>(annotations.size()), 1);
    }
    finally
    {
        for each (auto h in pins)
        {
            if (h.IsAllocated) h.Free();
        }
    }

    auto result = gcnew array<int>(count);
    for (int i = 0; i < count; ++i) result[i] = indices[i];
    return result;
}

int GsModelCLI::LoadAssimpFile(System::String^ filePath)
{
    if (_model == nullptr || System::String::IsNullOrWhiteSpace(filePath))
        return -1;
    array<unsigned char>^ utf8 = System::Text::Encoding::UTF8->GetBytes(filePath + "\0");
    pin_ptr<unsigned char> p = &utf8[0];
    return gs_model_load_assimp(_model, reinterpret_cast<const char*>(p));
}

bool GsModelCLI::UpdateMesh(int index, CadMeshCLI^ mesh, float ox, float oy, float oz)
{
    return index >= 0 && PushMeshToModel(_model, index, mesh, ox, oy, oz) == 1;
}

bool GsModelCLI::Erase(int index) { return _model && gs_model_erase(_model, index) != 0; }
void GsModelCLI::Clear() { if (_model) gs_model_clear(_model); }
void GsModelCLI::Highlight(int index, bool on) { if (_model) gs_model_highlight(_model, index, on ? 1 : 0); }
void GsModelCLI::Hide(int index, bool hide) { if (_model) gs_model_hide(_model, index, hide ? 1 : 0); }
int GsModelCLI::ApplyHiddenMask(array<System::Byte>^ mask)
{
    if (!_model || mask == nullptr || mask->Length == 0) return 0;
    pin_ptr<System::Byte> flags = &mask[0];
    return gs_model_apply_hidden_mask(_model, flags, mask->Length);
}
void GsModelCLI::Invalidate() { if (_model) gs_model_invalidate(_model); }

bool GsModelCLI::GetExtents(Vec3CLI% minPoint, Vec3CLI% maxPoint)
{
    float mn[3] = {0, 0, 0}, mx[3] = {0, 0, 0};
    bool ok = _model && gs_model_get_extents(_model, mn, mx) != 0;
    minPoint = ToVec(mn);
    maxPoint = ToVec(mx);
    return ok;
}

// ---- GsViewCLI: Device
void GsViewCLI::Invalidate() { if (_ctx) gs_view_invalidate(_ctx); }

System::UInt32 GsViewCLI::BackgroundColor::get() { return _ctx ? gs_view_get_background_color(_ctx) : 0x16181Du; }
void GsViewCLI::BackgroundColor::set(System::UInt32 rgb) { if (_ctx) gs_view_set_background_color(_ctx, rgb); }

void GsViewCLI::SetGridVisible(bool visible) { if (_ctx) gs_view_set_grid_visible(_ctx, visible ? 1 : 0); }

// ---- GsViewCLI: Camera
void GsViewCLI::SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, float fieldWidth, float fieldHeight, bool perspective)
{
    if (!_ctx) return;
    float p[3] = { position.X, position.Y, position.Z };
    float t[3] = { target.X, target.Y, target.Z };
    float u[3] = { upVector.X, upVector.Y, upVector.Z };
    gs_view_set_view(_ctx, p, t, u, fieldWidth, fieldHeight, perspective ? 1 : 0);
}

void GsViewCLI::GetView(Vec3CLI% position, Vec3CLI% target, Vec3CLI% upVector, float% fieldWidth, float% fieldHeight, bool% perspective)
{
    float p[3] = {0, 0, 0}, t[3] = {0, 0, 0}, u[3] = {0, 0, 1};
    float fw = 0, fh = 0;
    int32_t persp = 0;
    if (_ctx) gs_view_get_view(_ctx, p, t, u, &fw, &fh, &persp);
    position = ToVec(p);
    target = ToVec(t);
    upVector = ToVec(u);
    fieldWidth = fw;
    fieldHeight = fh;
    perspective = persp != 0;
}

bool GsViewCLI::IsPerspective::get() { return _ctx && gs_view_is_perspective(_ctx) != 0; }
void GsViewCLI::IsPerspective::set(bool value) { if (_ctx) gs_view_set_perspective(_ctx, value ? 1 : 0); }

void GsViewCLI::Zoom(float factor) { if (_ctx) gs_view_zoom(_ctx, factor); }
void GsViewCLI::ZoomAt(int screenX, int screenY, float factor) { if (_ctx) gs_view_zoom_at(_ctx, screenX, screenY, factor); }
void GsViewCLI::ZoomWindow(int x0, int y0, int x1, int y1) { if (_ctx) gs_view_zoom_window(_ctx, x0, y0, x1, y1); }
void GsViewCLI::PanPixels(int dx, int dy) { if (_ctx) gs_view_pan_pixels(_ctx, dx, dy); }
void GsViewCLI::Dolly(float eyeDx, float eyeDy, float eyeDz) { if (_ctx) gs_view_dolly(_ctx, eyeDx, eyeDy, eyeDz); }
void GsViewCLI::Orbit(float yawDeltaDeg, float pitchDeltaDeg) { if (_ctx) gs_view_orbit(_ctx, yawDeltaDeg, pitchDeltaDeg); }
void GsViewCLI::Roll(float angleDeg) { if (_ctx) gs_view_roll(_ctx, angleDeg); }

// ---- GsViewCLI: API theo ODA
GsRenderMode GsViewCLI::RenderMode::get() { return static_cast<GsRenderMode>(_ctx ? gs_view_get_render_mode(_ctx) : 6); }
void GsViewCLI::RenderMode::set(GsRenderMode value) { if (_ctx) gs_view_set_render_mode(_ctx, static_cast<int32_t>(value)); }

float GsViewCLI::LensLength::get() { return _ctx ? gs_view_get_lens_length(_ctx) : 50.0f; }
void GsViewCLI::LensLength::set(float value) { if (_ctx) gs_view_set_lens_length(_ctx, value); }
float GsViewCLI::FocalLength::get() { return _ctx ? gs_view_get_focal_length(_ctx) : 0.0f; }

void GsViewCLI::SetFrontClip(bool enable, float distance) { if (_ctx) gs_view_set_front_clip(_ctx, enable ? 1 : 0, distance); }
void GsViewCLI::SetBackClip(bool enable, float distance) { if (_ctx) gs_view_set_back_clip(_ctx, enable ? 1 : 0, distance); }
void GsViewCLI::OrbitCamera(float xOrbitRad, float yOrbitRad) { if (_ctx) gs_view_orbit_camera(_ctx, xOrbitRad, yOrbitRad); }
void GsViewCLI::PanCamera(float xPanRad, float yPanRad) { if (_ctx) gs_view_pan_camera(_ctx, xPanRad, yPanRad); }

void GsViewCLI::ZoomExtents(Vec3CLI minPoint, Vec3CLI maxPoint)
{
    if (!_ctx) return;
    float mn[3] = { minPoint.X, minPoint.Y, minPoint.Z };
    float mx[3] = { maxPoint.X, maxPoint.Y, maxPoint.Z };
    gs_view_zoom_extents_box(_ctx, mn, mx);
}

void GsViewCLI::ZoomWindowNdc(float lowerLeftX, float lowerLeftY, float upperRightX, float upperRightY)
{
    if (_ctx) gs_view_zoom_window_ndc(_ctx, lowerLeftX, lowerLeftY, upperRightX, upperRightY);
}

bool GsViewCLI::PointInView(Vec3CLI point)
{
    return _ctx && gs_view_point_in_view(_ctx, point.X, point.Y, point.Z) != 0;
}

bool GsViewCLI::ExtentsInView(Vec3CLI minPoint, Vec3CLI maxPoint)
{
    if (!_ctx) return false;
    float mn[3] = { minPoint.X, minPoint.Y, minPoint.Z };
    float mx[3] = { maxPoint.X, maxPoint.Y, maxPoint.Z };
    return gs_view_extents_in_view(_ctx, mn, mx) != 0;
}

float GsViewCLI::GetNumPixelsInUnitSquare(Vec3CLI point)
{
    float px = 0.0f, py = 0.0f;
    if (_ctx) gs_view_get_num_pixels_in_unit_square(_ctx, point.X, point.Y, point.Z, &px, &py);
    return px;
}

int GsViewCLI::SelectPoints(array<int>^ xy, GsSelectionMode mode, bool append)
{
    if (!_ctx || xy == nullptr || xy->Length < 2) return 0;
    pin_ptr<int> p = &xy[0];
    const int* raw = p;
    return gs_view_select_points(_ctx, raw, xy->Length / 2, static_cast<int32_t>(mode), append ? 1 : 0);
}

// ---- GsViewCLI: Matrix
array<float>^ GsViewCLI::GetMatrix(GsMatrixType type)
{
    auto result = gcnew array<float>(16);
    float m[16] = {};
    if (_ctx) gs_view_get_matrix(_ctx, static_cast<int32_t>(type), m);
    for (int i = 0; i < 16; ++i) result[i] = m[i];
    return result;
}

bool GsViewCLI::WorldToScreen(Vec3CLI world, float% screenX, float% screenY)
{
    float sx = 0, sy = 0;
    bool ok = _ctx && gs_view_world_to_screen(_ctx, world.X, world.Y, world.Z, &sx, &sy) != 0;
    screenX = sx;
    screenY = sy;
    return ok;
}

void GsViewCLI::ScreenToWorldRay(int screenX, int screenY, Vec3CLI% origin, Vec3CLI% direction)
{
    float o[3] = {0, 0, 0}, d[3] = {0, 0, -1};
    if (_ctx) gs_view_screen_to_world_ray(_ctx, screenX, screenY, o, d);
    origin = ToVec(o);
    direction = ToVec(d);
}

// ---- GsViewCLI: Selection
int GsViewCLI::Select(int x0, int y0, int x1, int y1, GsSelectionMode mode, bool append)
{
    return _ctx ? gs_view_select(_ctx, x0, y0, x1, y1, static_cast<int32_t>(mode), append ? 1 : 0) : 0;
}

int GsViewCLI::SelectedCount::get() { return _ctx ? gs_view_get_selected_count(_ctx) : 0; }

array<int>^ GsViewCLI::GetSelectedIndices()
{
    int count = SelectedCount;
    auto result = gcnew array<int>(count);
    if (count > 0)
    {
        pin_ptr<int> p = &result[0];
        int* raw = p;   // int32_t == int tren MSVC
        gs_view_get_selected_indices(_ctx, raw, count);
    }
    return result;
}

void GsViewCLI::ClearSelection() { if (_ctx) gs_view_clear_selection(_ctx); }
void GsViewCLI::SetSelectTool(GsSelectTool tool) { if (_ctx) gs_view_set_select_tool(_ctx, static_cast<int32_t>(tool)); }
GsSelectTool GsViewCLI::GetSelectTool() { return _ctx ? static_cast<GsSelectTool>(gs_view_get_select_tool(_ctx)) : GsSelectTool::Auto; }
int GsViewCLI::SelectAll() { return _ctx ? gs_view_select_all(_ctx) : 0; }

// ---- GsViewCLI: Model
void GsViewCLI::AttachModel(GsModelCLI^ model)
{
    if (_ctx) gs_view_set_model(_ctx, model != nullptr ? model->NativeHandle() : nullptr);
}

void GsViewCLI::AddModel(GsModelCLI^ model)
{
    if (_ctx && model != nullptr) gs_view_add_model(_ctx, model->NativeHandle());
}

void GsViewCLI::EraseModel(GsModelCLI^ model)
{
    if (_ctx && model != nullptr) gs_view_erase_model(_ctx, model->NativeHandle());
}

} // namespace NativeCLI
} // namespace MyCAD
