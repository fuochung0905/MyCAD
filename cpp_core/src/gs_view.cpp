#include "gs_view.h"
#include "lod_core.h"

#include <windows.h>
#include <gl/GL.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>
#include <memory>
#include <mutex>
#include <thread>
#include <vector>

namespace {

constexpr GLenum kGlArrayBuffer = 0x8892;
constexpr GLenum kGlElementArrayBuffer = 0x8893;
constexpr GLenum kGlStaticDraw = 0x88E4;
constexpr GLenum kGlDynamicDraw = 0x88E8;

using PfnGlGenBuffers = void (APIENTRY*)(GLsizei, GLuint*);
using PfnGlBindBuffer = void (APIENTRY*)(GLenum, GLuint);
using PfnGlBufferData = void (APIENTRY*)(GLenum, ptrdiff_t, const void*, GLenum);
using PfnGlDeleteBuffers = void (APIENTRY*)(GLsizei, const GLuint*);

struct GlVboApi {
    bool probed = false;
    bool ok = false;
    PfnGlGenBuffers gen = nullptr;
    PfnGlBindBuffer bind = nullptr;
    PfnGlBufferData data = nullptr;
    PfnGlDeleteBuffers del = nullptr;
};

GlVboApi& VboApi() {
    static GlVboApi api;
    if (!api.probed) {
        api.probed = true;
        api.gen  = reinterpret_cast<PfnGlGenBuffers>(wglGetProcAddress("glGenBuffers"));
        api.bind = reinterpret_cast<PfnGlBindBuffer>(wglGetProcAddress("glBindBuffer"));
        api.data = reinterpret_cast<PfnGlBufferData>(wglGetProcAddress("glBufferData"));
        api.del  = reinterpret_cast<PfnGlDeleteBuffers>(wglGetProcAddress("glDeleteBuffers"));
        api.ok = (api.gen && api.bind && api.data && api.del);
    }
    return api;
}

struct GsBatchBuffers {
    std::vector<Vec3> verts;
    std::vector<Vec3> norms;
    std::vector<uint32_t> faceColors;
    std::vector<uint32_t> edgeColors;
    std::vector<uint32_t> tris;
    std::vector<uint32_t> annotationTris;
    std::vector<uint32_t> edges;
    GLuint vboVerts = 0;
    GLuint vboNorms = 0;
    GLuint vboFaceColors = 0;
    GLuint vboEdgeColors = 0;
    GLuint vboTris = 0;
    GLuint vboAnnotationTris = 0;
    GLuint vboEdges = 0;
    bool built = false;
    bool vboUploaded = false;
    bool vertexVbosUploaded = false;
    bool dirty = true;
    bool visibilityDirty = true;
    int32_t builtStyle = -1;

    void ReleaseVbos() {
        auto& api = VboApi();
        if (api.ok) {
            GLuint bufs[] = { vboVerts, vboNorms, vboFaceColors, vboEdgeColors, vboTris, vboEdges, vboAnnotationTris };
            for (GLuint b : bufs) if (b) api.del(1, &b);
        }
        vboVerts = vboNorms = vboFaceColors = vboEdgeColors = vboTris = vboEdges = 0;
        vboAnnotationTris = 0;
        vboUploaded = false;
        vertexVbosUploaded = false;
    }

    void Invalidate() {
        dirty = true;
        built = false;
        vertexVbosUploaded = false;
        InvalidateIndices();
    }

    void InvalidateIndices() {
        visibilityDirty = true;
        vboUploaded = false;
    }

    ~GsBatchBuffers() { ReleaseVbos(); }
};

constexpr GLenum kGlFramebuffer        = 0x8D40;
constexpr GLenum kGlReadFramebuffer    = 0x8CA8;
constexpr GLenum kGlDrawFramebuffer    = 0x8CA9;
constexpr GLenum kGlColorAttachment0   = 0x8CE0;
constexpr GLenum kGlDepthAttachment    = 0x8D00;
constexpr GLenum kGlRenderbuffer       = 0x8D41;
constexpr GLenum kGlRgba8              = 0x8058;
constexpr GLenum kGlDepthComponent24   = 0x81A6;
constexpr GLenum kGlFramebufferComplete = 0x8CD5;

using PfnGlGenFramebuffers        = void (APIENTRY*)(GLsizei, GLuint*);
using PfnGlDeleteFramebuffers     = void (APIENTRY*)(GLsizei, const GLuint*);
using PfnGlBindFramebuffer        = void (APIENTRY*)(GLenum, GLuint);
using PfnGlGenRenderbuffers       = void (APIENTRY*)(GLsizei, GLuint*);
using PfnGlDeleteRenderbuffers    = void (APIENTRY*)(GLsizei, const GLuint*);
using PfnGlBindRenderbuffer       = void (APIENTRY*)(GLenum, GLuint);
using PfnGlRenderbufferStorage    = void (APIENTRY*)(GLenum, GLenum, GLsizei, GLsizei);
using PfnGlFramebufferRenderbuffer = void (APIENTRY*)(GLenum, GLenum, GLenum, GLuint);
using PfnGlCheckFramebufferStatus = GLenum (APIENTRY*)(GLenum);
using PfnGlBlitFramebuffer        = void (APIENTRY*)(GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLbitfield, GLenum);

struct GlFboApi {
    bool probed = false;
    bool ok = false;
    PfnGlGenFramebuffers genFbo = nullptr;
    PfnGlDeleteFramebuffers delFbo = nullptr;
    PfnGlBindFramebuffer bindFbo = nullptr;
    PfnGlGenRenderbuffers genRb = nullptr;
    PfnGlDeleteRenderbuffers delRb = nullptr;
    PfnGlBindRenderbuffer bindRb = nullptr;
    PfnGlRenderbufferStorage rbStorage = nullptr;
    PfnGlFramebufferRenderbuffer fbRb = nullptr;
    PfnGlCheckFramebufferStatus checkFbo = nullptr;
    PfnGlBlitFramebuffer blitFbo = nullptr;
};

GlFboApi& FboApi() {
    static GlFboApi api;
    if (!api.probed) {
        api.probed = true;
        api.genFbo    = reinterpret_cast<PfnGlGenFramebuffers>(wglGetProcAddress("glGenFramebuffers"));
        if (!api.genFbo) api.genFbo = reinterpret_cast<PfnGlGenFramebuffers>(wglGetProcAddress("glGenFramebuffersEXT"));
        api.delFbo    = reinterpret_cast<PfnGlDeleteFramebuffers>(wglGetProcAddress("glDeleteFramebuffers"));
        if (!api.delFbo) api.delFbo = reinterpret_cast<PfnGlDeleteFramebuffers>(wglGetProcAddress("glDeleteFramebuffersEXT"));
        api.bindFbo   = reinterpret_cast<PfnGlBindFramebuffer>(wglGetProcAddress("glBindFramebuffer"));
        if (!api.bindFbo) api.bindFbo = reinterpret_cast<PfnGlBindFramebuffer>(wglGetProcAddress("glBindFramebufferEXT"));
        api.genRb     = reinterpret_cast<PfnGlGenRenderbuffers>(wglGetProcAddress("glGenRenderbuffers"));
        if (!api.genRb) api.genRb = reinterpret_cast<PfnGlGenRenderbuffers>(wglGetProcAddress("glGenRenderbuffersEXT"));
        api.delRb     = reinterpret_cast<PfnGlDeleteRenderbuffers>(wglGetProcAddress("glDeleteRenderbuffers"));
        if (!api.delRb) api.delRb = reinterpret_cast<PfnGlDeleteRenderbuffers>(wglGetProcAddress("glDeleteRenderbuffersEXT"));
        api.bindRb    = reinterpret_cast<PfnGlBindRenderbuffer>(wglGetProcAddress("glBindRenderbuffer"));
        if (!api.bindRb) api.bindRb = reinterpret_cast<PfnGlBindRenderbuffer>(wglGetProcAddress("glBindRenderbufferEXT"));
        api.rbStorage = reinterpret_cast<PfnGlRenderbufferStorage>(wglGetProcAddress("glRenderbufferStorage"));
        if (!api.rbStorage) api.rbStorage = reinterpret_cast<PfnGlRenderbufferStorage>(wglGetProcAddress("glRenderbufferStorageEXT"));
        api.fbRb      = reinterpret_cast<PfnGlFramebufferRenderbuffer>(wglGetProcAddress("glFramebufferRenderbuffer"));
        if (!api.fbRb) api.fbRb = reinterpret_cast<PfnGlFramebufferRenderbuffer>(wglGetProcAddress("glFramebufferRenderbufferEXT"));
        api.checkFbo  = reinterpret_cast<PfnGlCheckFramebufferStatus>(wglGetProcAddress("glCheckFramebufferStatus"));
        if (!api.checkFbo) api.checkFbo = reinterpret_cast<PfnGlCheckFramebufferStatus>(wglGetProcAddress("glCheckFramebufferStatusEXT"));
        api.blitFbo   = reinterpret_cast<PfnGlBlitFramebuffer>(wglGetProcAddress("glBlitFramebuffer"));
        if (!api.blitFbo) api.blitFbo = reinterpret_cast<PfnGlBlitFramebuffer>(wglGetProcAddress("glBlitFramebufferEXT"));
        api.ok = (api.genFbo && api.delFbo && api.bindFbo && api.genRb && api.delRb &&
                  api.bindRb && api.rbStorage && api.fbRb && api.checkFbo && api.blitFbo);
    }
    return api;
}

constexpr float kPi = 3.14159265358979323846f;
constexpr float kDeg2Rad = kPi / 180.0f;
constexpr float kRad2Deg = 180.0f / kPi;
constexpr float kDefaultLensMm = 50.0f;      
constexpr float kFilmDiagonalMm = 42.0f;    
constexpr float kOsnapAperturePx = 24.0f;
constexpr float kPickBoxPx = 5.0f;
struct Vec4 { float x, y, z, w; };

struct Mat4 {
    float m[16];

    static Mat4 Identity() {
        Mat4 r{};
        r.m[0] = r.m[5] = r.m[10] = r.m[15] = 1.0f;
        return r;
    }
    float& at(int row, int col) { return m[col * 4 + row]; }
    float at(int row, int col) const { return m[col * 4 + row]; }

    Mat4 operator*(const Mat4& b) const {
        Mat4 r{};
        for (int row = 0; row < 4; ++row)
            for (int col = 0; col < 4; ++col) {
                float s = 0.0f;
                for (int k = 0; k < 4; ++k) s += at(row, k) * b.at(k, col);
                r.at(row, col) = s;
            }
        return r;
    }
    Vec4 Transform(const Vec3& p) const {
        return {
            at(0, 0) * p.x + at(0, 1) * p.y + at(0, 2) * p.z + at(0, 3),
            at(1, 0) * p.x + at(1, 1) * p.y + at(1, 2) * p.z + at(1, 3),
            at(2, 0) * p.x + at(2, 1) * p.y + at(2, 2) * p.z + at(2, 3),
            at(3, 0) * p.x + at(3, 1) * p.y + at(3, 2) * p.z + at(3, 3)
        };
    }
};

inline Vec3 MinV(const Vec3& a, const Vec3& b) { return { std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z) }; }
inline Vec3 MaxV(const Vec3& a, const Vec3& b) { return { std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z) }; }
inline bool IsFinite(const Vec3& v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }

inline Vec3 RotateAroundAxis(const Vec3& v, const Vec3& axisUnit, float angleRad) {
    float c = std::cos(angleRad), s = std::sin(angleRad);   // Rodrigues
    return v * c + axisUnit.cross(v) * s + axisUnit * (axisUnit.dot(v) * (1.0f - c));
}

int32_t RenderModeToStyle(int32_t rm) {
    switch (rm) {
        case GS_RM_2D_OPTIMIZED: return 0;
        case GS_RM_WIREFRAME: return 1;
        case GS_RM_HIDDEN_LINE: return 2;
        case GS_RM_FLAT_SHADED:
        case GS_RM_GOURAUD_SHADED: return 4;
        default: return 5;   
    }
}
inline bool RenderModeIsFlat(int32_t rm) { return rm == GS_RM_FLAT_SHADED || rm == GS_RM_FLAT_SHADED_WITH_WIRE; }

int32_t StyleToRenderMode(int32_t st) {
    static const int32_t map[10] = {
        GS_RM_2D_OPTIMIZED, GS_RM_WIREFRAME, GS_RM_HIDDEN_LINE, GS_RM_GOURAUD_SHADED, GS_RM_GOURAUD_SHADED,
        GS_RM_GOURAUD_SHADED_WITH_WIRE, GS_RM_GOURAUD_SHADED, GS_RM_WIREFRAME, GS_RM_GOURAUD_SHADED, GS_RM_GOURAUD_SHADED
    };
    return (st >= 0 && st < 10) ? map[st] : GS_RM_GOURAUD_SHADED_WITH_WIRE;
}
struct GsMeshLevel {
    std::vector<Vec3> vertices;
    std::vector<Vec3> normals;
    std::vector<TriIndices> triangles;
    std::vector<EdgeIndices> edges;
};

struct GsNode {
    GsMeshLevel lods[4];                               // 0=High, 1=Medium, 2=Low, 3=Proxy
    mutable std::unique_ptr<GsMeshLevel> flat[4];      // kFlatShaded: tao khi can
    Vec3 offset{0, 0, 0};
    Vec3 localMin{0, 0, 0}, localMax{0, 0, 0};
    Vec3 boundsMin{0, 0, 0}, boundsMax{0, 0, 0};       // world
    Vec3 center{0, 0, 0};
    float radius = 1.0f;
    uint32_t color = 0;                                // ~ subEntityTraits().setTrueColor
    bool hasColor = false;
    bool isAnnotation = false;
    bool highlighted = false;                          // OdGsModel::highlight
    bool hidden = false;                               // OdGsModel::hide

    bool SetHidden(bool value) {
        if (hidden == value && !(value && highlighted)) return false;
        hidden = value;
        if (hidden) highlighted = false;
        return true;
    }

    const GsMeshLevel& Level(int lod) const {
        return lods[lod].vertices.empty() ? lods[0] : lods[lod];
    }
    // Moi tam giac 3 dinh rieng + phap tuyen mat -> to bong phang dung nghia
    const GsMeshLevel& FlatLevel(int lod) const {
        int k = lods[lod].vertices.empty() ? 0 : lod;
        if (!flat[k]) {
            const GsMeshLevel& src = lods[k];
            auto f = std::make_unique<GsMeshLevel>();
            f->vertices.reserve(src.triangles.size() * 3);
            f->normals.reserve(src.triangles.size() * 3);
            f->triangles.reserve(src.triangles.size());
            for (const auto& t : src.triangles) {
                const Vec3 &a = src.vertices[t.v0], &b = src.vertices[t.v1], &c = src.vertices[t.v2];
                Vec3 n = (b - a).cross(c - a).normalized();
                int32_t base = static_cast<int32_t>(f->vertices.size());
                f->vertices.push_back(a); f->vertices.push_back(b); f->vertices.push_back(c);
                f->normals.push_back(n); f->normals.push_back(n); f->normals.push_back(n);
                f->triangles.push_back({base, base + 1, base + 2});
            }
            flat[k] = std::move(f);
        }
        return *flat[k];
    }
};

void ComputeVertexNormals(const std::vector<Vec3>& v, const std::vector<TriIndices>& t, std::vector<Vec3>& out) {
    out.assign(v.size(), Vec3(0, 0, 0));
    for (const auto& tri : t) {
        Vec3 fn = (v[tri.v1] - v[tri.v0]).cross(v[tri.v2] - v[tri.v0]);
        out[tri.v0] += fn; out[tri.v1] += fn; out[tri.v2] += fn;
    }
    for (auto& n : out) {
        n = n.normalized();
        if (n.length_sq() < 0.5f) n = Vec3(0, 0, 1);
    }
}

GsMeshLevel BuildBoundingProxy(const Vec3& bmin, const Vec3& bmax) {
    GsMeshLevel p;
    const Vec3 c[8] = {
        {bmin.x, bmin.y, bmin.z}, {bmax.x, bmin.y, bmin.z}, {bmax.x, bmax.y, bmin.z}, {bmin.x, bmax.y, bmin.z},
        {bmin.x, bmin.y, bmax.z}, {bmax.x, bmin.y, bmax.z}, {bmax.x, bmax.y, bmax.z}, {bmin.x, bmax.y, bmax.z}
    };
    struct Face { int i[4]; Vec3 n; };
    const Face faces[6] = {
        {{0, 3, 2, 1}, {0, 0, -1}}, {{4, 5, 6, 7}, {0, 0, 1}},
        {{0, 1, 5, 4}, {0, -1, 0}}, {{2, 3, 7, 6}, {0, 1, 0}},
        {{0, 4, 7, 3}, {-1, 0, 0}}, {{1, 2, 6, 5}, {1, 0, 0}}
    };
    for (const auto& f : faces) {
        int32_t base = static_cast<int32_t>(p.vertices.size());
        for (int k = 0; k < 4; ++k) { p.vertices.push_back(c[f.i[k]]); p.normals.push_back(f.n); }
        p.triangles.push_back({base, base + 1, base + 2});
        p.triangles.push_back({base, base + 2, base + 3});
    }
    int32_t cornerBase = static_cast<int32_t>(p.vertices.size());
    for (int k = 0; k < 8; ++k) { p.vertices.push_back(c[k]); p.normals.push_back(Vec3(0, 0, 1)); }
    const int e[12][2] = {{0,1},{1,2},{2,3},{3,0},{4,5},{5,6},{6,7},{7,4},{0,4},{1,5},{2,6},{3,7}};
    for (const auto& ed : e) p.edges.push_back({cornerBase + ed[0], cornerBase + ed[1]});
    return p;
}

bool BuildNode(GsNode& node,
               const Vec3* vertices, int32_t vert_count,
               const Vec3* normals,
               const TriIndices* triangles, int32_t tri_count,
               const EdgeIndices* edges, int32_t edge_count,
               float ox, float oy, float oz)
{
    if (!vertices || vert_count <= 0) return false;

    GsMeshLevel& l0 = node.lods[0];
    l0 = GsMeshLevel{};
    l0.vertices.assign(vertices, vertices + vert_count);

    auto validIdx = [vert_count](int32_t i) { return i >= 0 && i < vert_count; };
    if (triangles && tri_count > 0) {
        l0.triangles.reserve(tri_count);
        for (int32_t i = 0; i < tri_count; ++i) {
            const auto& t = triangles[i];
            if (validIdx(t.v0) && validIdx(t.v1) && validIdx(t.v2)) l0.triangles.push_back(t);
        }
    }
    if (edges && edge_count > 0) {
        l0.edges.reserve(edge_count);
        for (int32_t i = 0; i < edge_count; ++i) {
            const auto& e = edges[i];
            if (validIdx(e.v0) && validIdx(e.v1)) l0.edges.push_back(e);
        }
    }
    if (normals) l0.normals.assign(normals, normals + vert_count);
    else if (!l0.triangles.empty()) ComputeVertexNormals(l0.vertices, l0.triangles, l0.normals);

    Vec3 lmin = l0.vertices[0], lmax = l0.vertices[0];
    for (const auto& v : l0.vertices) { lmin = MinV(lmin, v); lmax = MaxV(lmax, v); }

    node.offset = Vec3(ox, oy, oz);
    node.localMin = lmin;
    node.localMax = lmax;
    node.boundsMin = lmin + node.offset;
    node.boundsMax = lmax + node.offset;
    node.center = (node.boundsMin + node.boundsMax) * 0.5f;
    node.radius = std::max(1e-3f, (lmax - lmin).length() * 0.5f);

    int32_t triCount = static_cast<int32_t>(l0.triangles.size());
    if (triCount > 12) {
        float diag = std::max(1e-3f, (lmax - lmin).length());
        const float cell[2] = { 0.08f, 0.18f };
        for (int k = 0; k < 2; ++k) {
            GsMeshLevel& lk = node.lods[k + 1];
            MyCAD::LODCore::ClusterMesh(
                l0.vertices.data(), static_cast<int>(l0.vertices.size()),
                l0.triangles.data(), triCount,
                diag * cell[k],
                lk.vertices, lk.normals, lk.triangles, lk.edges);
            if (lk.vertices.empty()) lk = l0;
        }
    } else {
        node.lods[1] = l0;
        node.lods[2] = l0;
    }
    node.lods[3] = BuildBoundingProxy(lmin, lmax);
    return true;
}
struct GsViewContext;
void InvalidateView(GsViewContext* ctx);
void InvalidateViewExtents(GsViewContext* ctx);

struct GsModel {
    std::atomic<int> refCount{1}; 
    mutable std::recursive_mutex mtx;
    int32_t renderType = GS_RENDER_MAIN;
    int32_t renderModeOverride = GS_RM_NONE;   
    std::vector<std::unique_ptr<GsNode>> nodes;
    std::vector<GsViewContext*> views;

    Vec3 extMin{0, 0, 0}, extMax{0, 0, 0};    
    bool extentsValid = true;
    bool hasExtents = false;
    bool selectable = true;          
    bool viewExtentsCalc = true;     
    GsBatchBuffers batch;
    GsBatchBuffers highlightBatch;

    void NotifySelectionChanged() {
        highlightBatch.Invalidate();
        std::vector<GsViewContext*> snapshot;
        {
            std::lock_guard<std::recursive_mutex> lk(mtx);
            snapshot = views;
        }
        for (auto* v : snapshot) InvalidateView(v);
    }

    void AddRef() { ++refCount; }
    void Release() { if (--refCount <= 0) delete this; }

    void NotifyViews() {
        std::vector<GsViewContext*> snapshot;
        {
            std::lock_guard<std::recursive_mutex> lk(mtx);
            snapshot = views;
        }
        for (auto* v : snapshot) InvalidateViewExtents(v);
    }

    void AttachView(GsViewContext* v) {
        std::lock_guard<std::recursive_mutex> lk(mtx);
        if (std::find(views.begin(), views.end(), v) == views.end()) views.push_back(v);
    }
    void DetachView(GsViewContext* v) {
        std::lock_guard<std::recursive_mutex> lk(mtx);
        views.erase(std::remove(views.begin(), views.end(), v), views.end());
    }

    GsNode* NodeAt(int32_t i) {
        std::lock_guard<std::recursive_mutex> lk(mtx);
        return (i >= 0 && i < static_cast<int32_t>(nodes.size())) ? nodes[i].get() : nullptr;
    }

    void InvalidateExtents() {
        std::lock_guard<std::recursive_mutex> lk(mtx);
        extentsValid = false;
    }

    void InvalidateVisibility() {
        extentsValid = false;
        batch.InvalidateIndices();
        highlightBatch.Invalidate();
    }

    void UnionExtents(const GsNode& n) {
        if (n.hidden) return;
        if (!hasExtents) { extMin = n.boundsMin; extMax = n.boundsMax; hasExtents = true; }
        else { extMin = MinV(extMin, n.boundsMin); extMax = MaxV(extMax, n.boundsMax); }
    }

    bool GetExtents(Vec3& mn, Vec3& mx) {
        std::lock_guard<std::recursive_mutex> lk(mtx);
        if (!extentsValid) {
            hasExtents = false;
            for (const auto& n : nodes) UnionExtents(*n);
            extentsValid = true;
        }
        if (!hasExtents) return false;
        mn = extMin; mx = extMax;
        return true;
    }

    int32_t Add(std::unique_ptr<GsNode> node) {
        int32_t idx;
        {
            std::lock_guard<std::recursive_mutex> lk(mtx);
            if (extentsValid) UnionExtents(*node);
            nodes.push_back(std::move(node));
            batch.Invalidate();
            highlightBatch.Invalidate();
            idx = static_cast<int32_t>(nodes.size()) - 1;
        }
        NotifyViews();
        return idx;
    }

    void Clear() {
        {
            std::lock_guard<std::recursive_mutex> lk(mtx);
            nodes.clear();
            hasExtents = false;
            extentsValid = true;
            batch.Invalidate();
            highlightBatch.Invalidate();
        }
        NotifyViews();
    }

    ~GsModel();
};
struct GsCamera {
    Vec3 position{0, 0, 0};
    Vec3 target{0, 0, 0};
    Vec3 up{0, 0, 1};
    float fieldW = 200.0f;
    float fieldH = 200.0f;
    float lensLength = kDefaultLensMm;
    float frontClip = 1.0f;      
    float backClip = 0.0f;       
    bool frontClipOn = false;
    bool backClipOn = false;
    bool perspective = true;     
};

struct GsBasis { Vec3 f, r, u; float dist; };

GsBasis CameraBasis(const GsCamera& c) {
    GsBasis b;
    Vec3 d = c.target - c.position;
    b.dist = std::max(1e-6f, d.length());
    b.f = d.length_sq() > 1e-20f ? d.normalized() : Vec3(0, 0, -1);
    b.r = b.f.cross(c.up);
    if (b.r.length_sq() < 1e-12f) {
        Vec3 alt = std::fabs(b.f.z) < 0.9f ? Vec3(0, 0, 1) : Vec3(0, 1, 0);
        b.r = b.f.cross(alt);
    }
    b.r = b.r.normalized();
    b.u = b.r.cross(b.f);
    return b;
}


inline float CalcFocalLength(float lensMm, float fieldW, float fieldH) {
    return lensMm / kFilmDiagonalMm * std::sqrt(fieldW * fieldW + fieldH * fieldH);
}

inline float FocalPerHalfHeight(float lensMm, float aspect) {
    return lensMm / kFilmDiagonalMm * 2.0f * std::sqrt(1.0f + aspect * aspect);
}

void CameraToYawPitch(const GsCamera& c, float& yawDeg, float& pitchDeg) {
    Vec3 d = c.position - c.target;
    float len = std::max(1e-9f, d.length());
    pitchDeg = std::asin(std::max(-1.0f, std::min(1.0f, d.z / len))) * kRad2Deg;
    float xy = std::sqrt(d.x * d.x + d.y * d.y);
    if (xy > 1e-5f * len) {
        yawDeg = std::atan2(d.y, d.x) * kRad2Deg;
    } else {
        GsBasis b = CameraBasis(c);
        yawDeg = (pitchDeg > 0.0f) ? std::atan2(-b.u.y, -b.u.x) * kRad2Deg
                                   : std::atan2(b.u.y, b.u.x) * kRad2Deg;
    }
}

void CameraFromYawPitch(GsCamera& c, float yawDeg, float pitchDeg) {
    pitchDeg = std::max(-90.0f, std::min(90.0f, pitchDeg));
    float yaw = yawDeg * kDeg2Rad, pitch = pitchDeg * kDeg2Rad;
    float cp = std::cos(pitch), sp = std::sin(pitch);
    float cy = std::cos(yaw), sy = std::sin(yaw);
    float dist = std::max(1e-6f, (c.position - c.target).length());
    Vec3 toEye(cp * cy, cp * sy, sp);
    c.position = c.target + toEye * dist;
    Vec3 f = -toEye;
    Vec3 r(-sy, cy, 0.0f);
    c.up = r.cross(f).normalized();
}

struct GsViewContext {
    HWND hwnd = nullptr;
    HDC hdc = nullptr;
    HGLRC hglrc = nullptr;
    int width = 800;
    int height = 600;
    uint32_t background = 0x212830;
    bool gridVisible = true;
    bool inRender = false;

    GsCamera cam;
    int32_t visualStyle = 5;
    int32_t renderMode = GS_RM_GOURAUD_SHADED_WITH_WIRE;
    GsModel* mainModel = nullptr;
    std::vector<GsModel*> extraModels;

    bool autoLod = true;
    bool lodDebugColors = false;
    int32_t lodCounts[4] = {0, 0, 0, 0};

    bool orbiting = false;
    bool panning = false;
    bool selecting = false;
    bool impliedWindow = false;
    bool polySelecting = false;
    bool selectionMode = true;   // Mac dinh AutoCAD: chuot trai chon doi tuong / quet chon
    bool pickMode = false;       // Dang ve lenh tuong tac (LINE/CIRCLE...): khong quet chon/orbit khi click trai
    bool hasPendingPick = false;
    Vec3 pendingPickWorld{0, 0, 0};

    struct JigOverlayState {
        bool rubberBand = false;
        Vec3 basePoint{0, 0, 0};
        bool ortho = false;
        uint32_t rgb = 0x00E5FFu;
        std::vector<Vec3> segmentPairs;
    } jig;
    int32_t selectTool = GS_SELTOOL_AUTO;
    bool mouseInside = false;
    bool movedDuringPress = false;
    POINT pressMouse{0, 0};
    POINT selStart{0, 0};
    POINT selEnd{0, 0};
    POINT lastMouse{0, 0};
    std::vector<POINT> selPoly;

    Vec3 cursorWorld{0, 0, 0};
    int32_t snapType = 0; 
    Vec3 snapWorld{0, 0, 0};
    POINT snapScreen{0, 0};
    Vec3 cachedExtMin{0, 0, 0}, cachedExtMax{0, 0, 0};
    bool cachedHasExtents = false;
    bool cachedExtentsValid = false;

    GLuint sceneFbo = 0;
    GLuint sceneColorRb = 0;
    GLuint sceneDepthRb = 0;
    int fboW = 0;
    int fboH = 0;
    bool sceneDirty = true;
};

GsModel::~GsModel() {
    for (auto* v : views) {
        if (v && v->mainModel == this) { v->mainModel = nullptr; v->cachedExtentsValid = false; }
        if (v) {
            v->extraModels.erase(std::remove(v->extraModels.begin(), v->extraModels.end(), this), v->extraModels.end());
            v->cachedExtentsValid = false;
        }
    }
}

void InvalidateOverlay(GsViewContext* ctx) {
    if (ctx && ctx->hwnd) InvalidateRect(ctx->hwnd, nullptr, FALSE);
}

void InvalidateView(GsViewContext* ctx) {
    if (ctx) ctx->sceneDirty = true;
    InvalidateOverlay(ctx);
}

void InvalidateViewExtents(GsViewContext* ctx) {
    if (ctx) ctx->cachedExtentsValid = false;
    InvalidateView(ctx);
}

void ViewSetMainModel(GsViewContext* ctx, GsModel* model) {
    if (ctx->mainModel == model) return;
    GsModel* old = ctx->mainModel;
    ctx->mainModel = model;
    if (model) { model->AddRef(); model->AttachView(ctx); }
    if (old) { old->DetachView(ctx); old->Release(); }
    InvalidateViewExtents(ctx);
}

GsModel* EnsureMainModel(GsViewContext* ctx) {
    if (!ctx->mainModel) {
        auto* m = new GsModel();
        m->AttachView(ctx);
        ctx->mainModel = m;
    }
    return ctx->mainModel;
}

bool SceneExtents(GsViewContext* ctx, Vec3& mn, Vec3& mx) {
    if (!ctx) return false;
    if (ctx->cachedExtentsValid) {
        if (!ctx->cachedHasExtents) return false;
        mn = ctx->cachedExtMin;
        mx = ctx->cachedExtMax;
        return true;
    }
    bool any = false;
    auto acc = [&](GsModel* m) {
        Vec3 a, b;
        if (m && m->viewExtentsCalc && m->GetExtents(a, b)) {
            if (!any) { mn = a; mx = b; any = true; }
            else { mn = MinV(mn, a); mx = MaxV(mx, b); }
        }
    };
    acc(ctx->mainModel);
    for (auto* m : ctx->extraModels) acc(m);
    ctx->cachedHasExtents = any;
    if (any) {
        ctx->cachedExtMin = mn;
        ctx->cachedExtMax = mx;
    }
    ctx->cachedExtentsValid = true;
    return any;
}

float NiceStep(float x) {
    if (x <= 0.0f || !std::isfinite(x)) return 1.0f;
    float p = std::pow(10.0f, std::floor(std::log10(x)));
    float n = x / p;
    float s = n <= 1.0f ? 1.0f : n <= 2.0f ? 2.0f : n <= 5.0f ? 5.0f : 10.0f;
    return s * p;
}

float GridHalfExtent(GsViewContext* ctx) {
    float span = std::max(200.0f, ctx->cam.fieldH * 2.5f);
    Vec3 mn, mx;
    if (SceneExtents(ctx, mn, mx)) {
        float m = std::max({std::fabs(mn.x), std::fabs(mn.y), std::fabs(mx.x), std::fabs(mx.y)});
        span = std::max(span, m * 1.2f);
    }
    return NiceStep(span);
}

float Aspect(const GsViewContext* ctx) {
    return static_cast<float>(std::max(1, ctx->width)) / static_cast<float>(std::max(1, ctx->height));
}

// ----------------------------------------------------------------------------
// Frame: viewingMatrix / projectionMatrix / screenMatrix
// ----------------------------------------------------------------------------
struct GsFrame {
    GsBasis b;
    Vec3 eye{0, 0, 0};       // diem nhin thuc (perspective: target - f*focal)
    float D = 1.0f;          // khoang cach eye -> mat target
    float focal = 1.0f;      // focalLength (ODA)
    float halfW = 100.0f, halfH = 100.0f;
    float zNear = 0.5f, zFar = 50000.0f;
    int w = 1, h = 1;
    bool perspective = true;
    Mat4 viewing, projection, screen, worldToDevice;
};

void EffectiveHalfField(const GsCamera& c, int w, int h, float& hw, float& hh) {
    float aspect = static_cast<float>(std::max(1, w)) / static_cast<float>(std::max(1, h));
    hw = std::max(1e-6f, c.fieldW * 0.5f);
    hh = std::max(1e-6f, c.fieldH * 0.5f);
    if (hw / hh < aspect) hw = hh * aspect; else hh = hw / aspect;
}

GsFrame ComputeFrame(GsViewContext* ctx) {
    GsFrame fr;
    const GsCamera& cam = ctx->cam;
    fr.w = std::max(1, ctx->width);
    fr.h = std::max(1, ctx->height);
    fr.perspective = cam.perspective;
    fr.b = CameraBasis(cam);
    EffectiveHalfField(cam, fr.w, fr.h, fr.halfW, fr.halfH);
    fr.focal = std::max(1e-6f, CalcFocalLength(cam.lensLength, 2.0f * fr.halfW, 2.0f * fr.halfH));
    if (fr.perspective) {
        fr.D = fr.focal;
        fr.eye = cam.target - fr.b.f * fr.D;
    } else {
        fr.D = fr.b.dist;
        fr.eye = cam.position;
    }

    const Vec3& eye = fr.eye;
    const Vec3 &f = fr.b.f, &r = fr.b.r, &u = fr.b.u;

    Mat4 V = Mat4::Identity();
    V.at(0, 0) = r.x;  V.at(0, 1) = r.y;  V.at(0, 2) = r.z;  V.at(0, 3) = -r.dot(eye);
    V.at(1, 0) = u.x;  V.at(1, 1) = u.y;  V.at(1, 2) = u.z;  V.at(1, 3) = -u.dot(eye);
    V.at(2, 0) = -f.x; V.at(2, 1) = -f.y; V.at(2, 2) = -f.z; V.at(2, 3) = f.dot(eye);
    fr.viewing = V;

    float dMin = fr.D, dMax = fr.D;
    auto accDepth = [&](const Vec3& p) {
        float d = (p - eye).dot(f);
        dMin = std::min(dMin, d); dMax = std::max(dMax, d);
    };
    Vec3 mn, mx;
    if (SceneExtents(ctx, mn, mx)) {
        for (int i = 0; i < 8; ++i)
            accDepth(Vec3((i & 1) ? mx.x : mn.x, (i & 2) ? mx.y : mn.y, (i & 4) ? mx.z : mn.z));
    }
    if (ctx->gridVisible) {
        float g = GridHalfExtent(ctx);
        accDepth(Vec3(-g, -g, 0)); accDepth(Vec3(g, -g, 0));
        accDepth(Vec3(g, g, 0));   accDepth(Vec3(-g, g, 0));
        accDepth(Vec3(0, 0, g * 0.6f));
    }
    float margin = std::max(1.0f, (dMax - dMin) * 0.02f);
    float zn = dMin - margin, zf = dMax + margin;

    // Front/Back clip theo ODA: khoang cach tu target, duong ve phia camera
    if (cam.frontClipOn) zn = std::max(zn, fr.D - cam.frontClip);
    if (cam.backClipOn)  zf = std::min(zf, fr.D - cam.backClip);

    Mat4 P{};
    if (fr.perspective) {
        zf = std::max(zf, 1e-3f);
        zn = std::max({zn, zf * 1e-5f, 1e-4f});
        if (zf <= zn) zf = zn * 1.001f + 1e-4f;
        fr.zNear = zn; fr.zFar = zf;
        float rN = fr.halfW * zn / fr.D, tN = fr.halfH * zn / fr.D;   // glFrustum
        P.at(0, 0) = zn / rN;
        P.at(1, 1) = zn / tN;
        P.at(2, 2) = -(zf + zn) / (zf - zn);
        P.at(2, 3) = -2.0f * zf * zn / (zf - zn);
        P.at(3, 2) = -1.0f;
    } else {
        if (zf <= zn) zf = zn + 1e-3f;
        fr.zNear = zn; fr.zFar = zf;
        P.at(0, 0) = 1.0f / fr.halfW;                                  // glOrtho
        P.at(1, 1) = 1.0f / fr.halfH;
        P.at(2, 2) = -2.0f / (zf - zn);
        P.at(2, 3) = -(zf + zn) / (zf - zn);
        P.at(3, 3) = 1.0f;
    }
    fr.projection = P;

    Mat4 S = Mat4::Identity();
    S.at(0, 0) = fr.w * 0.5f;  S.at(0, 3) = fr.w * 0.5f;
    S.at(1, 1) = -fr.h * 0.5f; S.at(1, 3) = fr.h * 0.5f;
    S.at(2, 2) = 0.5f;         S.at(2, 3) = 0.5f;
    fr.screen = S;

    fr.worldToDevice = S * P * V;
    return fr;
}

bool WorldToScreen(const GsFrame& fr, const Vec3& p, float& sx, float& sy) {
    Vec4 c = fr.worldToDevice.Transform(p);
    if (c.w <= 1e-7f) return false;
    sx = c.x / c.w;
    sy = c.y / c.w;
    return std::isfinite(sx) && std::isfinite(sy);
}

void ScreenRay(const GsFrame& fr, float sx, float sy, Vec3& origin, Vec3& dir) {
    float ndcX = 2.0f * sx / fr.w - 1.0f;
    float ndcY = 1.0f - 2.0f * sy / fr.h;
    if (fr.perspective) {
        origin = fr.eye;
        dir = (fr.b.f * fr.D + fr.b.r * (ndcX * fr.halfW) + fr.b.u * (ndcY * fr.halfH)).normalized();
    } else {
        origin = fr.eye + fr.b.r * (ndcX * fr.halfW) + fr.b.u * (ndcY * fr.halfH) + fr.b.f * fr.zNear;
        dir = fr.b.f;
    }
}

Vec3 ScreenToTargetPlane(const GsFrame& fr, const GsCamera& cam, float sx, float sy) {
    float ndcX = 2.0f * sx / fr.w - 1.0f;
    float ndcY = 1.0f - 2.0f * sy / fr.h;
    return cam.target + fr.b.r * (ndcX * fr.halfW) + fr.b.u * (ndcY * fr.halfH);
}

float PixelsPerUnit(const GsFrame& fr, float depth) {
    if (fr.perspective) {
        float halfAtDepth = fr.halfH * std::max(1e-6f, depth) / fr.D;
        return fr.h / (2.0f * halfAtDepth);
    }
    return fr.h / (2.0f * fr.halfH);
}

bool SphereVisible(const GsFrame& fr, const Vec3& c, float rad) {
    Vec3 d = c - fr.eye;
    float xe = d.dot(fr.b.r), ye = d.dot(fr.b.u), ze = d.dot(fr.b.f);
    if (ze + rad < fr.zNear || ze - rad > fr.zFar) return false;
    if (!fr.perspective) {
        return std::fabs(xe) <= fr.halfW + rad && std::fabs(ye) <= fr.halfH + rad;
    }
    float D = fr.D;
    float nx = std::sqrt(D * D + fr.halfW * fr.halfW);
    float ny = std::sqrt(D * D + fr.halfH * fr.halfH);
    if ((xe * D - ze * fr.halfW) / nx > rad) return false;
    if ((-xe * D - ze * fr.halfW) / nx > rad) return false;
    if ((ye * D - ze * fr.halfH) / ny > rad) return false;
    if ((-ye * D - ze * fr.halfH) / ny > rad) return false;
    return true;
}

// ----------------------------------------------------------------------------
// Ve
// ----------------------------------------------------------------------------
inline void ColorRGB(uint32_t rgb, float& r, float& g, float& b) {
    r = ((rgb >> 16) & 0xFF) / 255.0f; g = ((rgb >> 8) & 0xFF) / 255.0f; b = (rgb & 0xFF) / 255.0f;
}

const float kLodColors[4][3] = {
    { 0.28f, 0.70f, 0.95f }, { 0.25f, 0.85f, 0.35f }, { 0.95f, 0.85f, 0.20f }, { 0.95f, 0.35f, 0.20f }
};

void DrawGrid(GsViewContext* ctx) {
    if (!ctx->gridVisible) return;
    float step = NiceStep(std::max(1.0f, ctx->cam.fieldH / 16.0f));
    float majorStep = step * 5.0f;
    float halfSpan = step * 25.0f;
    float cx = std::floor(ctx->cam.target.x / majorStep) * majorStep;
    float cy = std::floor(ctx->cam.target.y / majorStep) * majorStep;
    float xMin = cx - halfSpan, xMax = cx + halfSpan;
    float yMin = cy - halfSpan, yMax = cy + halfSpan;

    glDisable(GL_LIGHTING);
    glLineWidth(1.0f);
    glBegin(GL_LINES);
    for (int i = -25; i <= 25; ++i) {
        float gx = cx + i * step;
        float gy = cy + i * step;
        if (std::fabs(gx) > 1e-3f) {
            bool majorX = (static_cast<int>(std::llround(gx / step)) % 5) == 0;
            if (majorX) glColor3f(0.22f, 0.27f, 0.33f);
            else        glColor3f(0.16f, 0.20f, 0.25f);
            glVertex3f(gx, yMin, 0.0f); glVertex3f(gx, yMax, 0.0f);
        }
        if (std::fabs(gy) > 1e-3f) {
            bool majorY = (static_cast<int>(std::llround(gy / step)) % 5) == 0;
            if (majorY) glColor3f(0.22f, 0.27f, 0.33f);
            else        glColor3f(0.16f, 0.20f, 0.25f);
            glVertex3f(xMin, gy, 0.0f); glVertex3f(xMax, gy, 0.0f);
        }
    }
    float axisSpan = std::max({ halfSpan, std::fabs(xMin), std::fabs(xMax), std::fabs(yMin), std::fabs(yMax) });
    glColor3f(0.68f, 0.24f, 0.26f); glVertex3f(-axisSpan, 0.0f, 0.0f); glVertex3f(axisSpan, 0.0f, 0.0f);
    glColor3f(0.24f, 0.65f, 0.32f); glVertex3f(0.0f, -axisSpan, 0.0f); glVertex3f(0.0f, axisSpan, 0.0f);
    glColor3f(0.25f, 0.55f, 0.98f); glVertex3f(0.0f, 0.0f, 0.0f); glVertex3f(0.0f, 0.0f, axisSpan * 0.6f);
    glEnd();
}

struct GsDrawStyle {
    int32_t style;          // visual style 0..9
    bool flat;              // kFlatShaded*
    bool forceHighlight;    // kHighlightSelection
};

void DrawNode(GsViewContext* ctx, const GsNode& node, int lod, const GsDrawStyle& ds) {
    const GsMeshLevel& lvl = node.Level(lod);
    if (lvl.vertices.empty()) return;
    const int st = ds.style;
    const bool sel = node.highlighted || ds.forceHighlight;

    glPushMatrix();
    glTranslatef(node.offset.x, node.offset.y, node.offset.z);
    glEnableClientState(GL_VERTEX_ARRAY);

    if (node.isAnnotation) {
        glDisable(GL_LIGHTING);
        float r = 0.85f, g = 0.92f, b = 1.0f;
        if (sel) { r = 0.25f; g = 0.88f; b = 1.0f; }
        else if (node.hasColor) ColorRGB(node.color, r, g, b);
        glColor3f(r, g, b);
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), lvl.vertices.data());
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(-1.0f, -1.0f);
        glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(lvl.triangles.size() * 3), GL_UNSIGNED_INT, lvl.triangles.data());
        glDisable(GL_POLYGON_OFFSET_FILL);
        glDisableClientState(GL_VERTEX_ARRAY);
        glPopMatrix();
        return;
    }

    bool drawFaces = (st >= 2 && st != 7) && !lvl.triangles.empty();
    bool drawEdges = (st != 4) && !lvl.edges.empty();

    if (drawFaces) {
        const GsMeshLevel& fl = (ds.flat && st != 2) ? node.FlatLevel(lod) : lvl;
        bool hasNorms = fl.normals.size() == fl.vertices.size();
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), fl.vertices.data());
        if (st == 2) {
            glDisable(GL_LIGHTING);
            float r, g, b; ColorRGB(ctx->background, r, g, b);
            glColor4f(r, g, b, 1.0f);                    // Hidden: mat to bang mau nen
        } else {
            glEnable(GL_LIGHTING);
            glEnable(GL_LIGHT0);
            glEnable(GL_COLOR_MATERIAL);
            float specOn[] = { 0.7f, 0.7f, 0.7f, 1.0f };
            float specOff[] = { 0.0f, 0.0f, 0.0f, 1.0f };
            glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, st == 9 ? specOn : specOff);
            glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, st == 9 ? 48.0f : 0.0f);

            float a = st == 8 ? (sel ? 0.55f : 0.42f) : 1.0f;
            float r = 0.28f, g = 0.58f, b = 0.88f;
            if (sel)                      { r = 0.15f; g = 0.75f; b = 1.0f; }
            else if (ctx->lodDebugColors) { r = kLodColors[lod][0]; g = kLodColors[lod][1]; b = kLodColors[lod][2]; }
            else if (node.hasColor)       { ColorRGB(node.color, r, g, b); }
            else if (st == 6)             { r = 0.62f; g = 0.64f; b = 0.68f; }
            else if (st == 3)             { r = 0.32f; g = 0.66f; b = 0.92f; }
            glColor4f(r, g, b, a);

            if (st == 8) {
                glEnable(GL_BLEND);
                glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
                glDepthMask(GL_FALSE);
            }
        }
        if (hasNorms) {
            glEnableClientState(GL_NORMAL_ARRAY);
            glNormalPointer(GL_FLOAT, sizeof(Vec3), fl.normals.data());
        }
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(1.0f, 1.0f);
        glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(fl.triangles.size() * 3), GL_UNSIGNED_INT, fl.triangles.data());
        glDisable(GL_POLYGON_OFFSET_FILL);
        if (hasNorms) glDisableClientState(GL_NORMAL_ARRAY);
        if (st == 8) {
            glDepthMask(GL_TRUE);
            glDisable(GL_BLEND);
        }
        glDisable(GL_LIGHTING);
    }

    if (drawEdges) {
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), lvl.vertices.data());
        float r = 0.85f, g = 0.92f, b = 1.0f;
        if (sel)                                    { r = 0.25f; g = 0.88f; b = 1.0f; }
        else if (ctx->lodDebugColors && !drawFaces) { r = kLodColors[lod][0]; g = kLodColors[lod][1]; b = kLodColors[lod][2]; }
        else if (node.hasColor) {
            ColorRGB(node.color, r, g, b);
            if (drawFaces) { r += (1 - r) * 0.45f; g += (1 - g) * 0.45f; b += (1 - b) * 0.45f; }
        }
        else if (st == 7)                           { r = 0.95f; g = 0.92f; b = 0.78f; }
        else if (st == 9)                           { r = 0.60f; g = 0.72f; b = 0.86f; }
        glColor3f(r, g, b);
        glLineWidth(sel ? 2.2f : (st == 7 ? 1.6f : 1.2f));
        glDrawElements(GL_LINES, static_cast<GLsizei>(lvl.edges.size() * 2), GL_UNSIGNED_INT, lvl.edges.data());
    }

    glDisableClientState(GL_VERTEX_ARRAY);
    glPopMatrix();
}

int SelectLod(GsViewContext* ctx, const GsFrame& fr, const GsNode& node) {
    if (node.hidden) return -1;
    if (!SphereVisible(fr, node.center, node.radius)) return -1;   // frustum culling
    if (!ctx->autoLod || node.highlighted || node.isAnnotation) return 0;
    float depth = std::max(1e-3f, (node.center - fr.eye).dot(fr.b.f));
    float px = node.radius * 2.0f * PixelsPerUnit(fr, depth);
    return px >= 150.0f ? 0 : px >= 65.0f ? 1 : px >= 24.0f ? 2 : 3;
}

void ComputeLodStats(GsViewContext* ctx, const GsFrame& fr) {
    ctx->lodCounts[0] = ctx->lodCounts[1] = ctx->lodCounts[2] = ctx->lodCounts[3] = 0;
    if (!ctx->mainModel) return;
    for (const auto& up : ctx->mainModel->nodes) {
        int lod = SelectLod(ctx, fr, *up);
        if (lod >= 0) ctx->lodCounts[lod]++;
    }
}

GsDrawStyle StyleForModel(const GsViewContext* ctx, const GsModel* m) {
    GsDrawStyle ds;
    if (m->renderModeOverride != GS_RM_NONE) {
        ds.style = RenderModeToStyle(m->renderModeOverride);
        ds.flat = RenderModeIsFlat(m->renderModeOverride);
    } else {
        ds.style = ctx->visualStyle;
        ds.flat = RenderModeIsFlat(ctx->renderMode);
    }
    ds.forceHighlight = (m->renderType == GS_RENDER_HIGHLIGHT_SELECTION);
    return ds;
}

inline uint32_t PackRgba(float r, float g, float b, float a) {
    uint32_t R = static_cast<uint32_t>(std::clamp(r, 0.0f, 1.0f) * 255.0f + 0.5f);
    uint32_t G = static_cast<uint32_t>(std::clamp(g, 0.0f, 1.0f) * 255.0f + 0.5f);
    uint32_t B = static_cast<uint32_t>(std::clamp(b, 0.0f, 1.0f) * 255.0f + 0.5f);
    uint32_t A = static_cast<uint32_t>(std::clamp(a, 0.0f, 1.0f) * 255.0f + 0.5f);
    return (A << 24) | (B << 16) | (G << 8) | R;
}

void BuildVisibleBatchIndices(GsModel* model) {
    auto& b = model->batch;
    b.tris.clear();
    b.annotationTris.clear();
    b.edges.clear();

    uint32_t base = 0;
    for (const auto& up : model->nodes) {
        const GsMeshLevel& lvl = up->lods[0];
        if (!up->hidden) {
            auto& triangles = up->isAnnotation ? b.annotationTris : b.tris;
            for (const auto& t : lvl.triangles) {
                triangles.push_back(base + t.v0);
                triangles.push_back(base + t.v1);
                triangles.push_back(base + t.v2);
            }
            if (!up->isAnnotation) {
                for (const auto& e : lvl.edges) {
                    b.edges.push_back(base + e.v0);
                    b.edges.push_back(base + e.v1);
                }
            }
        }
        base += static_cast<uint32_t>(lvl.vertices.size());
    }
    b.visibilityDirty = false;
}

void BuildModelBatch(GsModel* model, const GsDrawStyle& ds) {
    auto& b = model->batch;
    if (!b.dirty && b.built && b.builtStyle == ds.style) {
        if (b.visibilityDirty) BuildVisibleBatchIndices(model);
        return;
    }
    b.verts.clear();
    b.norms.clear();
    b.faceColors.clear();
    b.edgeColors.clear();

    size_t totalV = 0, totalT = 0, totalAnnotations = 0, totalE = 0;
    for (const auto& up : model->nodes) {
        const GsMeshLevel& lvl = up->lods[0];
        totalV += lvl.vertices.size();
        if (up->isAnnotation) totalAnnotations += lvl.triangles.size() * 3;
        else {
            totalT += lvl.triangles.size() * 3;
            totalE += lvl.edges.size() * 2;
        }
    }
    b.verts.reserve(totalV);
    b.norms.reserve(totalV);
    b.faceColors.reserve(totalV);
    b.edgeColors.reserve(totalV);
    b.tris.reserve(totalT);
    b.annotationTris.reserve(totalAnnotations);
    b.edges.reserve(totalE);

    const int st = ds.style;
    const bool drawFaces = (st >= 2 && st != 7);
    const float fa = (st == 8) ? 0.42f : 1.0f;

    for (const auto& up : model->nodes) {
        const GsMeshLevel& lvl = up->lods[0];
        if (lvl.vertices.empty()) continue;
        const Vec3 off = up->offset;

        float fr = (st == 6) ? 0.62f : (st == 3 ? 0.32f : 0.28f);
        float fg = (st == 6) ? 0.64f : (st == 3 ? 0.66f : 0.58f);
        float fb = (st == 6) ? 0.68f : (st == 3 ? 0.92f : 0.88f);
        float er = (st == 7) ? 0.95f : (st == 9 ? 0.60f : 0.85f);
        float eg = (st == 7) ? 0.92f : (st == 9 ? 0.72f : 0.92f);
        float eb = (st == 7) ? 0.78f : (st == 9 ? 0.86f : 1.0f);
        if (up->hasColor) {
            ColorRGB(up->color, fr, fg, fb);
            er = fr; eg = fg; eb = fb;
            if (drawFaces && !up->isAnnotation && !lvl.triangles.empty()) {
                er += (1.0f - er) * 0.45f;
                eg += (1.0f - eg) * 0.45f;
                eb += (1.0f - eb) * 0.45f;
            }
        }
        const uint32_t fc = PackRgba(fr, fg, fb, fa);
        const uint32_t ec = PackRgba(er, eg, eb, 1.0f);

        for (const auto& v : lvl.vertices) b.verts.push_back(v + off);
        if (lvl.normals.size() == lvl.vertices.size()) {
            b.norms.insert(b.norms.end(), lvl.normals.begin(), lvl.normals.end());
        } else {
            b.norms.insert(b.norms.end(), lvl.vertices.size(), Vec3(0, 0, 1));
        }
        b.faceColors.insert(b.faceColors.end(), lvl.vertices.size(), fc);
        b.edgeColors.insert(b.edgeColors.end(), lvl.vertices.size(), ec);
    }

    BuildVisibleBatchIndices(model);
    b.built = true;
    b.dirty = false;
    b.builtStyle = ds.style;
    b.vboUploaded = false;
    b.vertexVbosUploaded = false;
}

void UploadBatchVbos(GsBatchBuffers& b) {
    if (b.vboUploaded || b.verts.empty()) return;
    auto& api = VboApi();
    if (!api.ok) return;

    auto upload = [&](GLuint& id, GLenum target, const void* ptr, ptrdiff_t bytes) {
        if (!ptr || bytes <= 0) return;
        if (!id) api.gen(1, &id);
        api.bind(target, id);
        api.data(target, bytes, ptr, target == kGlArrayBuffer ? kGlStaticDraw : kGlDynamicDraw);
    };

    if (!b.vertexVbosUploaded) {
        upload(b.vboVerts,      kGlArrayBuffer, b.verts.data(),      static_cast<ptrdiff_t>(b.verts.size() * sizeof(Vec3)));
        upload(b.vboNorms,      kGlArrayBuffer, b.norms.data(),      static_cast<ptrdiff_t>(b.norms.size() * sizeof(Vec3)));
        upload(b.vboFaceColors, kGlArrayBuffer, b.faceColors.data(), static_cast<ptrdiff_t>(b.faceColors.size() * sizeof(uint32_t)));
        upload(b.vboEdgeColors, kGlArrayBuffer, b.edgeColors.data(), static_cast<ptrdiff_t>(b.edgeColors.size() * sizeof(uint32_t)));
        b.vertexVbosUploaded = true;
    }
    upload(b.vboTris,       kGlElementArrayBuffer, b.tris.data(),  static_cast<ptrdiff_t>(b.tris.size() * sizeof(uint32_t)));
    upload(b.vboAnnotationTris, kGlElementArrayBuffer, b.annotationTris.data(),
           static_cast<ptrdiff_t>(b.annotationTris.size() * sizeof(uint32_t)));
    upload(b.vboEdges,      kGlElementArrayBuffer, b.edges.data(), static_cast<ptrdiff_t>(b.edges.size() * sizeof(uint32_t)));
    api.bind(kGlArrayBuffer, 0);
    api.bind(kGlElementArrayBuffer, 0);
    b.vboUploaded = true;
}

void DrawBatchedModel(GsViewContext* ctx, GsModel* model, const GsDrawStyle& ds) {
    BuildModelBatch(model, ds);
    auto& b = model->batch;
    if (b.verts.empty()) return;
    UploadBatchVbos(b);

    const int st = ds.style;
    const bool drawFaces = (st >= 2 && st != 7) && !b.tris.empty();
    const bool drawEdges = (st != 4) && !b.edges.empty();
    auto& api = VboApi();
    const bool useVbo = api.ok && b.vboUploaded && b.vboVerts != 0;

    glEnableClientState(GL_VERTEX_ARRAY);
    if (useVbo) {
        api.bind(kGlArrayBuffer, b.vboVerts);
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), nullptr);
    } else {
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), b.verts.data());
    }

    if (drawFaces) {
        if (st == 2) {
            glDisable(GL_LIGHTING);
            float r, g, bl; ColorRGB(ctx->background, r, g, bl);
            glColor4f(r, g, bl, 1.0f);
        } else {
            glEnable(GL_LIGHTING);
            glEnable(GL_LIGHT0);
            glEnable(GL_COLOR_MATERIAL);
            float specOff[] = { 0.0f, 0.0f, 0.0f, 1.0f };
            float specOn[] = { 0.7f, 0.7f, 0.7f, 1.0f };
            glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, st == 9 ? specOn : specOff);
            glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, st == 9 ? 48.0f : 0.0f);
            if (st == 8) {
                glEnable(GL_BLEND);
                glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
                glDepthMask(GL_FALSE);
            }
            glEnableClientState(GL_COLOR_ARRAY);
            if (useVbo && b.vboFaceColors) {
                api.bind(kGlArrayBuffer, b.vboFaceColors);
                glColorPointer(4, GL_UNSIGNED_BYTE, 0, nullptr);
            } else {
                glColorPointer(4, GL_UNSIGNED_BYTE, 0, b.faceColors.data());
            }
        }
        glEnableClientState(GL_NORMAL_ARRAY);
        if (useVbo && b.vboNorms) {
            api.bind(kGlArrayBuffer, b.vboNorms);
            glNormalPointer(GL_FLOAT, sizeof(Vec3), nullptr);
        } else {
            glNormalPointer(GL_FLOAT, sizeof(Vec3), b.norms.data());
        }
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(1.0f, 1.0f);
        if (useVbo && b.vboTris) {
            api.bind(kGlElementArrayBuffer, b.vboTris);
            glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.tris.size()), GL_UNSIGNED_INT, nullptr);
            api.bind(kGlElementArrayBuffer, 0);
        } else {
            glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.tris.size()), GL_UNSIGNED_INT, b.tris.data());
        }
        glDisable(GL_POLYGON_OFFSET_FILL);
        glDisableClientState(GL_NORMAL_ARRAY);
        if (st != 2) glDisableClientState(GL_COLOR_ARRAY);
        if (st == 8) { glDepthMask(GL_TRUE); glDisable(GL_BLEND); }
        glDisable(GL_LIGHTING);
    }

    if (drawEdges || !b.annotationTris.empty()) {
        if (useVbo) {
            api.bind(kGlArrayBuffer, b.vboVerts);
            glVertexPointer(3, GL_FLOAT, sizeof(Vec3), nullptr);
        }
        glEnableClientState(GL_COLOR_ARRAY);
        if (useVbo && b.vboEdgeColors) {
            api.bind(kGlArrayBuffer, b.vboEdgeColors);
            glColorPointer(4, GL_UNSIGNED_BYTE, 0, nullptr);
        } else {
            glColorPointer(4, GL_UNSIGNED_BYTE, 0, b.edgeColors.data());
        }
        if (!b.annotationTris.empty()) {
            glDisable(GL_LIGHTING);
            glEnable(GL_POLYGON_OFFSET_FILL);
            glPolygonOffset(-1.0f, -1.0f);
            if (useVbo && b.vboAnnotationTris) {
                api.bind(kGlElementArrayBuffer, b.vboAnnotationTris);
                glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.annotationTris.size()), GL_UNSIGNED_INT, nullptr);
                api.bind(kGlElementArrayBuffer, 0);
            } else {
                glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.annotationTris.size()), GL_UNSIGNED_INT, b.annotationTris.data());
            }
            glDisable(GL_POLYGON_OFFSET_FILL);
        }
        if (drawEdges) {
            glLineWidth(st == 7 ? 1.5f : 1.1f);
            if (useVbo && b.vboEdges) {
                api.bind(kGlElementArrayBuffer, b.vboEdges);
                glDrawElements(GL_LINES, static_cast<GLsizei>(b.edges.size()), GL_UNSIGNED_INT, nullptr);
                api.bind(kGlElementArrayBuffer, 0);
            } else {
                glDrawElements(GL_LINES, static_cast<GLsizei>(b.edges.size()), GL_UNSIGNED_INT, b.edges.data());
            }
        }
        glDisableClientState(GL_COLOR_ARRAY);
    }

    if (useVbo) api.bind(kGlArrayBuffer, 0);
    glDisableClientState(GL_VERTEX_ARRAY);
}

void DrawBatchedHighlight(GsViewContext* ctx, GsModel* model, const GsDrawStyle& ds) {
    auto& b = model->highlightBatch;
    if (b.dirty || !b.built) {
        b.verts.clear();
        b.norms.clear();
        b.tris.clear();
        b.edges.clear();
        for (const auto& up : model->nodes) {
            if (up->hidden || !up->highlighted) continue;
            const GsMeshLevel& lvl = up->lods[0];
            if (lvl.vertices.empty()) continue;
            const uint32_t base = static_cast<uint32_t>(b.verts.size());
            const Vec3 off = up->offset;
            for (const auto& v : lvl.vertices) b.verts.push_back(v + off);
            if (lvl.normals.size() == lvl.vertices.size())
                b.norms.insert(b.norms.end(), lvl.normals.begin(), lvl.normals.end());
            else
                b.norms.insert(b.norms.end(), lvl.vertices.size(), Vec3(0, 0, 1));
            for (const auto& t : lvl.triangles) {
                b.tris.push_back(base + t.v0);
                b.tris.push_back(base + t.v1);
                b.tris.push_back(base + t.v2);
            }
            for (const auto& e : lvl.edges) {
                b.edges.push_back(base + e.v0);
                b.edges.push_back(base + e.v1);
            }
        }
        b.built = true;
        b.dirty = false;
        b.vboUploaded = false;
    }

    if (b.verts.empty()) return;
    UploadBatchVbos(b);
    auto& api = VboApi();
    const bool useVbo = api.ok && b.vboUploaded && b.vboVerts != 0;
    const int st = ds.style;

    glEnableClientState(GL_VERTEX_ARRAY);
    if (useVbo) {
        api.bind(kGlArrayBuffer, b.vboVerts);
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), nullptr);
    } else {
        glVertexPointer(3, GL_FLOAT, sizeof(Vec3), b.verts.data());
    }

    if (st >= 2 && st != 7 && !b.tris.empty()) {
        glEnable(GL_LIGHTING);
        glEnable(GL_LIGHT0);
        glEnable(GL_COLOR_MATERIAL);
        glColor4f(0.15f, 0.75f, 1.0f, 1.0f);
        glEnableClientState(GL_NORMAL_ARRAY);
        if (useVbo && b.vboNorms) {
            api.bind(kGlArrayBuffer, b.vboNorms);
            glNormalPointer(GL_FLOAT, sizeof(Vec3), nullptr);
        } else {
            glNormalPointer(GL_FLOAT, sizeof(Vec3), b.norms.data());
        }
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(-1.0f, -1.0f);
        if (useVbo && b.vboTris) {
            api.bind(kGlElementArrayBuffer, b.vboTris);
            glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.tris.size()), GL_UNSIGNED_INT, nullptr);
            api.bind(kGlElementArrayBuffer, 0);
        } else {
            glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(b.tris.size()), GL_UNSIGNED_INT, b.tris.data());
        }
        glDisable(GL_POLYGON_OFFSET_FILL);
        glDisableClientState(GL_NORMAL_ARRAY);
        glDisable(GL_LIGHTING);
    }

    if (!b.edges.empty()) {
        if (useVbo) {
            api.bind(kGlArrayBuffer, b.vboVerts);
            glVertexPointer(3, GL_FLOAT, sizeof(Vec3), nullptr);
        }
        glColor3f(0.25f, 0.88f, 1.0f);
        glLineWidth(2.2f);
        if (useVbo && b.vboEdges) {
            api.bind(kGlElementArrayBuffer, b.vboEdges);
            glDrawElements(GL_LINES, static_cast<GLsizei>(b.edges.size()), GL_UNSIGNED_INT, nullptr);
            api.bind(kGlElementArrayBuffer, 0);
        } else {
            glDrawElements(GL_LINES, static_cast<GLsizei>(b.edges.size()), GL_UNSIGNED_INT, b.edges.data());
        }
    }

    if (useVbo) api.bind(kGlArrayBuffer, 0);
    glDisableClientState(GL_VERTEX_ARRAY);
}

void DrawModel(GsViewContext* ctx, GsModel* model, const GsFrame& fr) {
    if (!model) return;
    std::lock_guard<std::recursive_mutex> lk(model->mtx);
    const size_t n = model->nodes.size();
    if (n == 0) {
        model->hasExtents = false;
        model->extentsValid = true;
        return;
    }

    GsDrawStyle ds = StyleForModel(ctx, model);
    const bool rebuildExtents = !model->extentsValid;
    if (rebuildExtents) {
        model->hasExtents = false;
        for (const auto& up : model->nodes) model->UnionExtents(*up);
        model->extentsValid = true;
    }

    if (n >= 64 && !ds.forceHighlight && !ctx->lodDebugColors) {
        DrawBatchedModel(ctx, model, ds);
        DrawBatchedHighlight(ctx, model, ds);
        ctx->lodCounts[0] += static_cast<int32_t>(n);
        return;
    }

    for (const auto& up : model->nodes) {
        int lod = SelectLod(ctx, fr, *up);
        if (lod >= 0) DrawNode(ctx, *up, lod, ds);
    }
}

void DrawOverlay2D(GsViewContext* ctx, const GsFrame& fr) {
    const int w = fr.w, h = fr.h;
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_LIGHTING);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, w, h, 0, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    {   // UCS icon
        float ux = 44.0f, uy = static_cast<float>(h) - 44.0f, arm = 26.0f;
        auto proj = [&](const Vec3& a, float& x, float& y) {
            x = ux + a.dot(fr.b.r) * arm;
            y = uy - a.dot(fr.b.u) * arm;
        };
        float xx, xy, yx, yy, zx, zy;
        proj(Vec3(1, 0, 0), xx, xy); proj(Vec3(0, 1, 0), yx, yy); proj(Vec3(0, 0, 1), zx, zy);
        glLineWidth(2.0f);
        glBegin(GL_LINES);
        glColor3f(0.95f, 0.28f, 0.28f); glVertex2f(ux, uy); glVertex2f(xx, xy);
        glColor3f(0.28f, 0.90f, 0.38f); glVertex2f(ux, uy); glVertex2f(yx, yy);
        glColor3f(0.28f, 0.58f, 0.98f); glVertex2f(ux, uy); glVertex2f(zx, zy);
        glEnd();
        glLineWidth(1.0f);
        glColor3f(0.82f, 0.86f, 0.92f);
        glBegin(GL_LINE_LOOP);
        glVertex2f(ux - 3.0f, uy - 3.0f); glVertex2f(ux + 3.0f, uy - 3.0f);
        glVertex2f(ux + 3.0f, uy + 3.0f); glVertex2f(ux - 3.0f, uy + 3.0f);
        glEnd();
    }

    if (ctx->jig.rubberBand && ctx->mouseInside && !ctx->orbiting && !ctx->panning) {
        Vec3 endPt = (ctx->snapType != 0) ? ctx->snapWorld : ctx->cursorWorld;
        if (ctx->jig.ortho) {
            float dx = std::fabs(endPt.x - ctx->jig.basePoint.x);
            float dy = std::fabs(endPt.y - ctx->jig.basePoint.y);
            if (dx >= dy) { endPt.y = ctx->jig.basePoint.y; endPt.z = ctx->jig.basePoint.z; }
            else          { endPt.x = ctx->jig.basePoint.x; endPt.z = ctx->jig.basePoint.z; }
        }
        float x0, y0, x1, y1;
        if (WorldToScreen(fr, ctx->jig.basePoint, x0, y0) && WorldToScreen(fr, endPt, x1, y1)) {
            float r, g, b; ColorRGB(ctx->jig.rgb, r, g, b);
            glColor3f(r, g, b);
            glLineWidth(1.6f);
            glBegin(GL_LINES);
            glVertex2f(x0, y0); glVertex2f(x1, y1);
            glEnd();
            glLineWidth(1.0f);
        }
    }

    if (ctx->jig.segmentPairs.size() >= 2) {
        float r, g, b; ColorRGB(ctx->jig.rgb, r, g, b);
        glColor3f(r, g, b);
        glLineWidth(1.6f);
        glBegin(GL_LINES);
        for (size_t i = 0; i + 1 < ctx->jig.segmentPairs.size(); i += 2) {
            float x0, y0, x1, y1;
            if (WorldToScreen(fr, ctx->jig.segmentPairs[i], x0, y0) &&
                WorldToScreen(fr, ctx->jig.segmentPairs[i + 1], x1, y1)) {
                glVertex2f(x0, y0); glVertex2f(x1, y1);
            }
        }
        glEnd();
        glLineWidth(1.0f);
    }

    // 3D UCS Triad at World Origin (0,0,0) in 3D views
    if (std::fabs(fr.b.f.z) < 0.98f) {
        float ox, oy;
        if (WorldToScreen(fr, Vec3(0, 0, 0), ox, oy)) {
            float depth0 = std::max(1e-3f, (Vec3(0, 0, 0) - fr.eye).dot(fr.b.f));
            float ppu = std::max(0.01f, PixelsPerUnit(fr, depth0));
            float axisLen = 42.0f / ppu;
            float xEndX, xEndY, yEndX, yEndY, zEndX, zEndY;
            glLineWidth(1.8f);
            glBegin(GL_LINES);
            if (WorldToScreen(fr, Vec3(axisLen, 0, 0), xEndX, xEndY)) {
                glColor3f(0.95f, 0.30f, 0.30f); glVertex2f(ox, oy); glVertex2f(xEndX, xEndY);
            }
            if (WorldToScreen(fr, Vec3(0, axisLen, 0), yEndX, yEndY)) {
                glColor3f(0.30f, 0.90f, 0.40f); glVertex2f(ox, oy); glVertex2f(yEndX, yEndY);
            }
            if (WorldToScreen(fr, Vec3(0, 0, axisLen), zEndX, zEndY)) {
                glColor3f(0.35f, 0.62f, 0.98f); glVertex2f(ox, oy); glVertex2f(zEndX, zEndY);
            }
            glEnd();
            glLineWidth(1.0f);
        }
    }

    if (ctx->mouseInside && !ctx->orbiting && !ctx->panning) {
        float mx = static_cast<float>(ctx->lastMouse.x);
        float my = static_cast<float>(ctx->lastMouse.y);
        float cx = (ctx->snapType != 0) ? static_cast<float>(ctx->snapScreen.x) : mx;
        float cy = (ctx->snapType != 0) ? static_cast<float>(ctx->snapScreen.y) : my;

        if (std::fabs(fr.b.f.z) < 0.98f) {
            // AutoCAD 3D Crosshair: X (Red), Y (Green), Z (Blue) arms in 3D space
            Vec3 cw = ctx->cursorWorld;
            float depthCw = std::max(1e-3f, (cw - fr.eye).dot(fr.b.f));
            float ppu = std::max(0.01f, PixelsPerUnit(fr, depthCw));
            float armW = 34.0f / ppu;
            auto drawAxis3D = [&](const Vec3& dir, float r, float g, float b) {
                float sx0, sy0, sx1, sy1;
                if (WorldToScreen(fr, cw - dir * armW, sx0, sy0) &&
                    WorldToScreen(fr, cw + dir * armW, sx1, sy1)) {
                    glColor3f(r, g, b);
                    glBegin(GL_LINES);
                    glVertex2f(sx0, sy0); glVertex2f(sx1, sy1);
                    glEnd();
                }
            };
            glLineWidth(1.2f);
            drawAxis3D(Vec3(1, 0, 0), 0.95f, 0.30f, 0.30f);
            drawAxis3D(Vec3(0, 1, 0), 0.30f, 0.90f, 0.40f);
            drawAxis3D(Vec3(0, 0, 1), 0.35f, 0.62f, 0.98f);
            glLineWidth(1.0f);
        } else {
            glColor3f(0.75f, 0.78f, 0.82f);
            glLineWidth(1.0f);
            glBegin(GL_LINES);
            glVertex2f(0.0f, cy); glVertex2f(static_cast<float>(w), cy);
            glVertex2f(cx, 0.0f); glVertex2f(cx, static_cast<float>(h));
            glEnd();
        }

        glColor3f(0.85f, 0.88f, 0.92f);
        glBegin(GL_LINE_LOOP);
        glVertex2f(cx - 4.0f, cy - 4.0f); glVertex2f(cx + 4.0f, cy - 4.0f);
        glVertex2f(cx + 4.0f, cy + 4.0f); glVertex2f(cx - 4.0f, cy + 4.0f);
        glEnd();

        if (ctx->snapType != 0) {
            float sx = static_cast<float>(ctx->snapScreen.x);
            float sy = static_cast<float>(ctx->snapScreen.y);
            glColor3f(0.25f, 0.95f, 0.42f);
            glLineWidth(2.0f);
            glBegin(GL_LINE_LOOP);
            if (ctx->snapType == 1) {
                glVertex2f(sx - 6, sy - 6); glVertex2f(sx + 6, sy - 6);
                glVertex2f(sx + 6, sy + 6); glVertex2f(sx - 6, sy + 6);
            } else {
                glVertex2f(sx, sy - 7); glVertex2f(sx - 6, sy + 5); glVertex2f(sx + 6, sy + 5);
            }
            glEnd();
        }
    }

    if (ctx->selecting || ctx->impliedWindow) {
        float x0 = static_cast<float>(ctx->selStart.x), y0 = static_cast<float>(ctx->selStart.y);
        float x1 = static_cast<float>(ctx->selEnd.x),   y1 = static_cast<float>(ctx->selEnd.y);
        bool crossing = (ctx->selectTool == GS_SELTOOL_CROSSING) ||
                        (ctx->selectTool != GS_SELTOOL_WINDOW && x1 < x0);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        if (crossing) glColor4f(0.15f, 0.78f, 0.35f, 0.22f);
        else          glColor4f(0.15f, 0.52f, 0.95f, 0.22f);
        glBegin(GL_QUADS);
        glVertex2f(x0, y0); glVertex2f(x1, y0); glVertex2f(x1, y1); glVertex2f(x0, y1);
        glEnd();
        glDisable(GL_BLEND);
        if (crossing) {
            glEnable(GL_LINE_STIPPLE);
            glLineStipple(2, 0xAAAA);
            glColor3f(0.25f, 0.90f, 0.45f);
        } else {
            glColor3f(0.30f, 0.68f, 1.0f);
        }
        glLineWidth(1.5f);
        glBegin(GL_LINE_LOOP);
        glVertex2f(x0, y0); glVertex2f(x1, y0); glVertex2f(x1, y1); glVertex2f(x0, y1);
        glEnd();
        if (crossing) glDisable(GL_LINE_STIPPLE);
    }

    if (ctx->polySelecting && !ctx->selPoly.empty()) {
        bool isFence = (ctx->selectTool == GS_SELTOOL_FENCE);
        bool isCrossingPoly = (ctx->selectTool == GS_SELTOOL_CPOLY) ||
                              ((ctx->selectTool == GS_SELTOOL_LASSO || ctx->selectTool == GS_SELTOOL_AUTO) &&
                               ctx->lastMouse.x < ctx->selPoly.front().x);
        if (isFence) {
            glEnable(GL_LINE_STIPPLE);
            glLineStipple(2, 0xCCCC);
            glColor3f(1.0f, 0.85f, 0.25f);
            glLineWidth(1.8f);
            glBegin(GL_LINE_STRIP);
            for (const auto& pt : ctx->selPoly)
                glVertex2f(static_cast<float>(pt.x), static_cast<float>(pt.y));
            glVertex2f(static_cast<float>(ctx->lastMouse.x), static_cast<float>(ctx->lastMouse.y));
            glEnd();
            glDisable(GL_LINE_STIPPLE);
        } else {
            if (isCrossingPoly) {
                glEnable(GL_LINE_STIPPLE);
                glLineStipple(2, 0xAAAA);
                glColor3f(0.25f, 0.90f, 0.45f);
            } else {
                glColor3f(0.30f, 0.68f, 1.0f);
            }
            glLineWidth(1.6f);
            glBegin(GL_LINE_LOOP);
            for (const auto& pt : ctx->selPoly)
                glVertex2f(static_cast<float>(pt.x), static_cast<float>(pt.y));
            glVertex2f(static_cast<float>(ctx->lastMouse.x), static_cast<float>(ctx->lastMouse.y));
            glEnd();
            if (isCrossingPoly) glDisable(GL_LINE_STIPPLE);
        }
    }
    glEnable(GL_DEPTH_TEST);
}

// Xu ly Z-buffer cho tung OdGsModel::RenderType (thu tu ve)
struct RenderPass { int32_t type; bool clearBefore; bool depthTest; bool clearAfter; };
const RenderPass kRenderPasses[] = {
    { GS_RENDER_USER_BG1,            false, false, false },  // nen, khong Z
    { GS_RENDER_USER_BG2,            true,  true,  true  },  // nen, Z rieng
    { GS_RENDER_USER_BG3,            false, true,  false },  // nen, Z chinh (+ luoi)
    { GS_RENDER_MAIN,                false, true,  false },
    { GS_RENDER_SPRITE,              true,  true,  false },  // Z phu
    { GS_RENDER_DIRECT,              false, true,  false },
    { GS_RENDER_CONTRAST,            false, true,  false },
    { GS_RENDER_HIGHLIGHT,           false, false, false },  // bo Z
    { GS_RENDER_HIGHLIGHT_SELECTION, false, false, false },
    { GS_RENDER_USER_FG1,            false, true,  false },
    { GS_RENDER_USER_FG2,            true,  true,  false },
    { GS_RENDER_USER_FG3,            false, false, false },
    { GS_RENDER_DIRECT_TOPMOST,      false, false, false },  // tren cung tat ca
};

bool EnsureSceneFbo(GsViewContext* ctx, int w, int h) {
    auto& fbo = FboApi();
    if (!fbo.ok || w <= 0 || h <= 0) return false;
    if (ctx->sceneFbo && ctx->fboW == w && ctx->fboH == h) return true;

    if (!ctx->sceneFbo) fbo.genFbo(1, &ctx->sceneFbo);
    if (!ctx->sceneColorRb) fbo.genRb(1, &ctx->sceneColorRb);
    if (!ctx->sceneDepthRb) fbo.genRb(1, &ctx->sceneDepthRb);

    fbo.bindRb(kGlRenderbuffer, ctx->sceneColorRb);
    fbo.rbStorage(kGlRenderbuffer, kGlRgba8, w, h);
    fbo.bindRb(kGlRenderbuffer, ctx->sceneDepthRb);
    fbo.rbStorage(kGlRenderbuffer, kGlDepthComponent24, w, h);
    fbo.bindRb(kGlRenderbuffer, 0);

    fbo.bindFbo(kGlFramebuffer, ctx->sceneFbo);
    fbo.fbRb(kGlFramebuffer, kGlColorAttachment0, kGlRenderbuffer, ctx->sceneColorRb);
    fbo.fbRb(kGlFramebuffer, kGlDepthAttachment, kGlRenderbuffer, ctx->sceneDepthRb);
    bool complete = (fbo.checkFbo(kGlFramebuffer) == kGlFramebufferComplete);
    fbo.bindFbo(kGlFramebuffer, 0);

    if (!complete) return false;
    ctx->fboW = w;
    ctx->fboH = h;
    ctx->sceneDirty = true;
    return true;
}

void RenderContext(GsViewContext* ctx) {
    if (!ctx || !ctx->hdc || !ctx->hglrc || ctx->inRender) return;
    ctx->inRender = true;
    wglMakeCurrent(ctx->hdc, ctx->hglrc);

    GsFrame fr = ComputeFrame(ctx);
    auto& fbo = FboApi();
    const bool hasFbo = EnsureSceneFbo(ctx, fr.w, fr.h);

    if (!hasFbo || ctx->sceneDirty) {
        if (hasFbo) fbo.bindFbo(kGlFramebuffer, ctx->sceneFbo);
        glViewport(0, 0, fr.w, fr.h);
        float br, bg, bb; ColorRGB(ctx->background, br, bg, bb);
        glClearColor(br, bg, bb, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glEnable(GL_DEPTH_TEST);
        glDepthFunc(GL_LEQUAL);

        glMatrixMode(GL_PROJECTION);
        glLoadMatrixf(fr.projection.m);
        glMatrixMode(GL_MODELVIEW);

        glLoadIdentity();   // den trong he Eye (headlight)
        {
            float lightPos[] = { 0.35f, 0.55f, 1.0f, 0.0f };
            float ambient[] = { 0.35f, 0.38f, 0.42f, 1.0f };
            float diffuse[] = { 0.85f, 0.85f, 0.85f, 1.0f };
            glLightfv(GL_LIGHT0, GL_POSITION, lightPos);
            glLightfv(GL_LIGHT0, GL_AMBIENT, ambient);
            glLightfv(GL_LIGHT0, GL_DIFFUSE, diffuse);
        }
        glLoadMatrixf(fr.viewing.m);

        if (ctx->mainModel && ctx->mainModel->nodes.size() < 64)
            ComputeLodStats(ctx, fr);
        else
            ctx->lodCounts[0] = ctx->lodCounts[1] = ctx->lodCounts[2] = ctx->lodCounts[3] = 0;

        std::vector<GsModel*> models;
        if (ctx->mainModel) models.push_back(ctx->mainModel);
        for (auto* m : ctx->extraModels) if (m) models.push_back(m);

        for (const auto& pass : kRenderPasses) {
            bool any = false;
            for (auto* m : models) if (m->renderType == pass.type) { any = true; break; }
            bool grid = (pass.type == GS_RENDER_USER_BG3);
            if (!any && !grid) continue;
            if (any && pass.clearBefore) glClear(GL_DEPTH_BUFFER_BIT);
            if (pass.depthTest) glEnable(GL_DEPTH_TEST); else glDisable(GL_DEPTH_TEST);
            if (grid) DrawGrid(ctx);
            for (auto* m : models) if (m->renderType == pass.type) DrawModel(ctx, m, fr);
            if (any && pass.clearAfter) glClear(GL_DEPTH_BUFFER_BIT);
        }
        glEnable(GL_DEPTH_TEST);

        // Dam bao view extents cache luon san sang O(1) sau moi lan render
        Vec3 smn, smx;
        SceneExtents(ctx, smn, smx);
        if (hasFbo) {
            fbo.bindFbo(kGlFramebuffer, 0);
            ctx->sceneDirty = false;
        }
    }

    if (hasFbo) {
        fbo.bindFbo(kGlReadFramebuffer, ctx->sceneFbo);
        fbo.bindFbo(kGlDrawFramebuffer, 0);
        fbo.blitFbo(0, 0, fr.w, fr.h, 0, 0, fr.w, fr.h, GL_COLOR_BUFFER_BIT, GL_NEAREST);
        fbo.bindFbo(kGlFramebuffer, 0);
        glViewport(0, 0, fr.w, fr.h);
    }

    DrawOverlay2D(ctx, fr);
    SwapBuffers(ctx->hdc);
    ctx->inRender = false;
}

// ----------------------------------------------------------------------------
// Hinh hoc 2D cho selection
// ----------------------------------------------------------------------------
struct P2 { float x, y; };

bool ProjectBounds(const GsFrame& fr, const Vec3& bmin, const Vec3& bmax, float& x0, float& y0, float& x1, float& y1) {
    x0 = y0 = 1e30f; x1 = y1 = -1e30f;
    bool allFront = true;
    for (int i = 0; i < 8; ++i) {
        Vec3 c((i & 1) ? bmax.x : bmin.x, (i & 2) ? bmax.y : bmin.y, (i & 4) ? bmax.z : bmin.z);
        float sx, sy;
        if (!WorldToScreen(fr, c, sx, sy)) { allFront = false; continue; }
        x0 = std::min(x0, sx); y0 = std::min(y0, sy); x1 = std::max(x1, sx); y1 = std::max(y1, sy);
    }
    return allFront;
}

bool RayAabb(const Vec3& o, const Vec3& d, const Vec3& bmin, const Vec3& bmax, float& tOut) {
    float tmin = -1e30f, tmax = 1e30f;
    const float oo[3] = {o.x, o.y, o.z}, dd[3] = {d.x, d.y, d.z};
    const float mn[3] = {bmin.x, bmin.y, bmin.z}, mx[3] = {bmax.x, bmax.y, bmax.z};
    for (int i = 0; i < 3; ++i) {
        if (std::fabs(dd[i]) < 1e-12f) {
            if (oo[i] < mn[i] || oo[i] > mx[i]) return false;
        } else {
            float inv = 1.0f / dd[i];
            float t1 = (mn[i] - oo[i]) * inv, t2 = (mx[i] - oo[i]) * inv;
            if (t1 > t2) std::swap(t1, t2);
            tmin = std::max(tmin, t1);
            tmax = std::min(tmax, t2);
            if (tmin > tmax) return false;
        }
    }
    if (tmax < 0.0f) return false;
    tOut = tmin >= 0.0f ? tmin : 0.0f;
    return true;
}

bool RayTriangle(const Vec3& o, const Vec3& d, const Vec3& a, const Vec3& b, const Vec3& c, float& t) {
    Vec3 e1 = b - a, e2 = c - a;
    Vec3 p = d.cross(e2);
    float det = e1.dot(p);
    if (std::fabs(det) < 1e-12f) return false;
    float inv = 1.0f / det;
    Vec3 s = o - a;
    float uu = s.dot(p) * inv;
    if (uu < 0.0f || uu > 1.0f) return false;
    Vec3 q = s.cross(e1);
    float vv = d.dot(q) * inv;
    if (vv < 0.0f || uu + vv > 1.0f) return false;
    t = e2.dot(q) * inv;
    return t >= 0.0f;
}

float DistPointSegment2(float px, float py, float ax, float ay, float bx, float by) {
    float vx = bx - ax, vy = by - ay;
    float l2 = vx * vx + vy * vy;
    float t = l2 > 1e-12f ? std::max(0.0f, std::min(1.0f, ((px - ax) * vx + (py - ay) * vy) / l2)) : 0.0f;
    float dx = ax + t * vx - px, dy = ay + t * vy - py;
    return dx * dx + dy * dy;
}

bool SegmentIntersectsRect(float ax, float ay, float bx, float by, float x0, float y0, float x1, float y1) {
    float t0 = 0.0f, t1 = 1.0f, dx = bx - ax, dy = by - ay;   // Liang-Barsky
    const float p[4] = { -dx, dx, -dy, dy };
    const float q[4] = { ax - x0, x1 - ax, ay - y0, y1 - ay };
    for (int i = 0; i < 4; ++i) {
        if (std::fabs(p[i]) < 1e-12f) { if (q[i] < 0.0f) return false; }
        else {
            float r = q[i] / p[i];
            if (p[i] < 0.0f) { if (r > t1) return false; if (r > t0) t0 = r; }
            else             { if (r < t0) return false; if (r < t1) t1 = r; }
        }
    }
    return true;
}

bool PointInTri2(float px, float py, float ax, float ay, float bx, float by, float cx, float cy) {
    float d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by);
    float d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy);
    float d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay);
    bool neg = (d1 < 0) || (d2 < 0) || (d3 < 0);
    bool pos = (d1 > 0) || (d2 > 0) || (d3 > 0);
    return !(neg && pos);
}

inline float Orient(const P2& a, const P2& b, const P2& c) {
    return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
}

bool SegmentsIntersect(const P2& a, const P2& b, const P2& c, const P2& d) {
    float o1 = Orient(a, b, c), o2 = Orient(a, b, d), o3 = Orient(c, d, a), o4 = Orient(c, d, b);
    if (((o1 > 0 && o2 < 0) || (o1 < 0 && o2 > 0)) && ((o3 > 0 && o4 < 0) || (o3 < 0 && o4 > 0))) return true;
    auto onSeg = [](const P2& p, const P2& q, const P2& r) {
        return std::min(p.x, q.x) - 1e-4f <= r.x && r.x <= std::max(p.x, q.x) + 1e-4f &&
               std::min(p.y, q.y) - 1e-4f <= r.y && r.y <= std::max(p.y, q.y) + 1e-4f;
    };
    if (std::fabs(o1) < 1e-6f && onSeg(a, b, c)) return true;
    if (std::fabs(o2) < 1e-6f && onSeg(a, b, d)) return true;
    if (std::fabs(o3) < 1e-6f && onSeg(c, d, a)) return true;
    if (std::fabs(o4) < 1e-6f && onSeg(c, d, b)) return true;
    return false;
}

bool PointInPolygon(const std::vector<P2>& poly, float x, float y) {
    bool in = false;
    for (size_t i = 0, j = poly.size() - 1; i < poly.size(); j = i++) {
        if (((poly[i].y > y) != (poly[j].y > y)) &&
            (x < (poly[j].x - poly[i].x) * (y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x))
            in = !in;
    }
    return in;
}

struct ProjectedNode {
    std::vector<float> sx, sy;
    std::vector<char> ok;
};

void ProjectNode(const GsFrame& fr, const GsNode& node, ProjectedNode& pn) {
    const GsMeshLevel& l0 = node.lods[0];
    size_t n = l0.vertices.size();
    pn.sx.resize(n); pn.sy.resize(n); pn.ok.resize(n);
    for (size_t i = 0; i < n; ++i)
        pn.ok[i] = WorldToScreen(fr, l0.vertices[i] + node.offset, pn.sx[i], pn.sy[i]) ? 1 : 0;
}

// Duyet doan thang cua node tren man hinh (canh; khong co canh thi canh tam giac)
template <typename Fn>
bool AnyNodeSegment(const GsNode& node, const ProjectedNode& pn, Fn fn) {
    const GsMeshLevel& l0 = node.lods[0];
    if (!l0.edges.empty()) {
        for (const auto& e : l0.edges)
            if (pn.ok[e.v0] && pn.ok[e.v1] && fn(P2{pn.sx[e.v0], pn.sy[e.v0]}, P2{pn.sx[e.v1], pn.sy[e.v1]})) return true;
    } else {
        for (const auto& t : l0.triangles) {
            if (!(pn.ok[t.v0] && pn.ok[t.v1] && pn.ok[t.v2])) continue;
            P2 a{pn.sx[t.v0], pn.sy[t.v0]}, b{pn.sx[t.v1], pn.sy[t.v1]}, c{pn.sx[t.v2], pn.sy[t.v2]};
            if (fn(a, b) || fn(b, c) || fn(c, a)) return true;
        }
    }
    return false;
}

bool AnyPointInProjectedTriangle(const GsNode& node, const ProjectedNode& pn, const std::vector<P2>& pts) {
    for (const auto& t : node.lods[0].triangles) {
        if (!(pn.ok[t.v0] && pn.ok[t.v1] && pn.ok[t.v2])) continue;
        for (const auto& p : pts)
            if (PointInTri2(p.x, p.y, pn.sx[t.v0], pn.sy[t.v0], pn.sx[t.v1], pn.sy[t.v1], pn.sx[t.v2], pn.sy[t.v2])) return true;
    }
    return false;
}

void BoundsOf(const std::vector<P2>& pts, float& x0, float& y0, float& x1, float& y1) {
    x0 = y0 = 1e30f; x1 = y1 = -1e30f;
    for (const auto& p : pts) { x0 = std::min(x0, p.x); y0 = std::min(y0, p.y); x1 = std::max(x1, p.x); y1 = std::max(y1, p.y); }
}

// kWindow / kCrossing
bool NodeInRect(const GsFrame& fr, const GsNode& node, float x0, float y0, float x1, float y1, bool crossing) {
    float bx0, by0, bx1, by1;
    if (ProjectBounds(fr, node.boundsMin, node.boundsMax, bx0, by0, bx1, by1)) {
        if (bx0 >= x0 && bx1 <= x1 && by0 >= y0 && by1 <= y1) return true;
        if (bx1 < x0 || bx0 > x1 || by1 < y0 || by0 > y1) return false;
    }
    const GsMeshLevel& l0 = node.lods[0];
    ProjectedNode pn; ProjectNode(fr, node, pn);
    bool allInside = true, anyInside = false;
    for (size_t i = 0; i < pn.ok.size(); ++i) {
        bool in = pn.ok[i] && pn.sx[i] >= x0 && pn.sx[i] <= x1 && pn.sy[i] >= y0 && pn.sy[i] <= y1;
        allInside = allInside && in;
        anyInside = anyInside || in;
    }
    if (!crossing) return allInside;
    if (anyInside) return true;
    for (const auto& e : l0.edges)
        if (pn.ok[e.v0] && pn.ok[e.v1] && SegmentIntersectsRect(pn.sx[e.v0], pn.sy[e.v0], pn.sx[e.v1], pn.sy[e.v1], x0, y0, x1, y1))
            return true;
    float cx = (x0 + x1) * 0.5f, cy = (y0 + y1) * 0.5f;
    for (const auto& t : l0.triangles) {
        if (!(pn.ok[t.v0] && pn.ok[t.v1] && pn.ok[t.v2])) continue;
        if (PointInTri2(cx, cy, pn.sx[t.v0], pn.sy[t.v0], pn.sx[t.v1], pn.sy[t.v1], pn.sx[t.v2], pn.sy[t.v2])) return true;
        if (SegmentIntersectsRect(pn.sx[t.v0], pn.sy[t.v0], pn.sx[t.v1], pn.sy[t.v1], x0, y0, x1, y1) ||
            SegmentIntersectsRect(pn.sx[t.v1], pn.sy[t.v1], pn.sx[t.v2], pn.sy[t.v2], x0, y0, x1, y1) ||
            SegmentIntersectsRect(pn.sx[t.v2], pn.sy[t.v2], pn.sx[t.v0], pn.sy[t.v0], x0, y0, x1, y1)) return true;
    }
    return false;
}

// kWPoly / kCPoly
bool NodeInPolygon(const GsFrame& fr, const GsNode& node, const std::vector<P2>& poly, bool crossing) {
    float px0, py0, px1, py1; BoundsOf(poly, px0, py0, px1, py1);
    float bx0, by0, bx1, by1;
    if (ProjectBounds(fr, node.boundsMin, node.boundsMax, bx0, by0, bx1, by1) &&
        (bx1 < px0 || bx0 > px1 || by1 < py0 || by0 > py1)) return false;

    ProjectedNode pn; ProjectNode(fr, node, pn);
    bool allInside = true, anyInside = false;
    for (size_t i = 0; i < pn.ok.size(); ++i) {
        bool in = pn.ok[i] && PointInPolygon(poly, pn.sx[i], pn.sy[i]);
        allInside = allInside && in;
        anyInside = anyInside || in;
    }
    auto crossesPoly = [&](const P2& a, const P2& b) {
        for (size_t i = 0, j = poly.size() - 1; i < poly.size(); j = i++)
            if (SegmentsIntersect(a, b, poly[j], poly[i])) return true;
        return false;
    };
    bool edgeCross = AnyNodeSegment(node, pn, crossesPoly);
    if (!crossing) return allInside && !edgeCross;      // da giac lom: canh khong duoc ra ngoai
    return anyInside || edgeCross || AnyPointInProjectedTriangle(node, pn, poly);
}

// kFence
bool NodeCrossesFence(const GsFrame& fr, const GsNode& node, const std::vector<P2>& fence) {
    float px0, py0, px1, py1; BoundsOf(fence, px0, py0, px1, py1);
    float bx0, by0, bx1, by1;
    if (ProjectBounds(fr, node.boundsMin, node.boundsMax, bx0, by0, bx1, by1) &&
        (bx1 < px0 || bx0 > px1 || by1 < py0 || by0 > py1)) return false;
    ProjectedNode pn; ProjectNode(fr, node, pn);
    auto crossesFence = [&](const P2& a, const P2& b) {
        for (size_t i = 0; i + 1 < fence.size(); ++i)
            if (SegmentsIntersect(a, b, fence[i], fence[i + 1])) return true;
        return false;
    };
    if (AnyNodeSegment(node, pn, crossesFence)) return true;
    return AnyPointInProjectedTriangle(node, pn, fence);   // fence nam trong 1 mat
}

// kPoint: ray -> AABB -> tam giac (che do co mat) hoac canh trong pickbox
int32_t PickNodeAt(GsViewContext* ctx, float fx, float fy) {
    GsModel* model = ctx->mainModel;
    if (!model || !model->selectable) return -1;
    GsFrame fr = ComputeFrame(ctx);
    Vec3 o, d;
    ScreenRay(fr, fx, fy, o, d);
    GsDrawStyle ds = StyleForModel(ctx, model);
    const bool facesShown = ds.style >= 2 && ds.style != 7;
    const float pick2 = kPickBoxPx * kPickBoxPx;
    const float padWorld = kPickBoxPx / PixelsPerUnit(fr, fr.D);

    int32_t bestIdx = -1;
    float bestT = 1e30f;
    auto& nodes = model->nodes;
    for (int32_t i = 0; i < static_cast<int32_t>(nodes.size()); ++i) {
        const GsNode& node = *nodes[i];
        if (node.hidden) continue;
        Vec3 pad(padWorld, padWorld, padWorld);
        float tBox;
        if (!RayAabb(o, d, node.boundsMin - pad, node.boundsMax + pad, tBox)) continue;
        if (tBox > bestT) continue;

        const GsMeshLevel& l0 = node.lods[0];
        Vec3 ol = o - node.offset;
        float tHit = 1e30f;
        bool hit = false;
        if (facesShown) {
            for (const auto& t : l0.triangles) {
                float tt;
                if (RayTriangle(ol, d, l0.vertices[t.v0], l0.vertices[t.v1], l0.vertices[t.v2], tt) && tt < tHit) {
                    tHit = tt; hit = true;
                }
            }
        }
        if (!hit) {
            for (const auto& e : l0.edges) {
                float ax, ay, bx, by;
                Vec3 p0 = l0.vertices[e.v0] + node.offset, p1 = l0.vertices[e.v1] + node.offset;
                if (!WorldToScreen(fr, p0, ax, ay) || !WorldToScreen(fr, p1, bx, by)) continue;
                if (DistPointSegment2(fx, fy, ax, ay, bx, by) <= pick2) {
                    float tt = ((p0 + p1) * 0.5f - o).dot(d);
                    if (tt < tHit) { tHit = tt; hit = true; }
                }
            }
        }
        if (!hit && l0.edges.empty() && l0.triangles.empty()) { tHit = tBox; hit = true; }
        if (hit && tHit < bestT) { bestT = tHit; bestIdx = i; }
    }
    return bestIdx;
}

// Loi chung OdGsView::select: index node thoa man mode
std::vector<int32_t> CollectSelection(GsViewContext* ctx, const std::vector<P2>& pts, int32_t mode) {
    std::vector<int32_t> out;
    GsModel* model = ctx->mainModel;
    if (!model || !model->selectable || pts.empty()) return out;

    if (mode == GS_SELECT_AUTO) {
        if (pts.size() < 2 || (std::fabs(pts[1].x - pts[0].x) <= 3 && std::fabs(pts[1].y - pts[0].y) <= 3))
            mode = GS_SELECT_POINT;
        else
            mode = (pts[1].x < pts[0].x) ? GS_SELECT_CROSSING : GS_SELECT_WINDOW;
    }
    if (mode == GS_SELECT_POINT || mode == GS_SELECT_POINT_LAST) {
        int32_t idx = PickNodeAt(ctx, pts[0].x, pts[0].y);
        if (idx >= 0) out.push_back(idx);
        return out;
    }

    GsFrame fr = ComputeFrame(ctx);
    auto& nodes = model->nodes;
    const int32_t n = static_cast<int32_t>(nodes.size());
    if (mode == GS_SELECT_WINDOW || mode == GS_SELECT_CROSSING) {
        if (pts.size() < 2) return out;
        float x0 = std::min(pts[0].x, pts[1].x), x1 = std::max(pts[0].x, pts[1].x);
        float y0 = std::min(pts[0].y, pts[1].y), y1 = std::max(pts[0].y, pts[1].y);
        for (int32_t i = 0; i < n; ++i)
            if (!nodes[i]->hidden && NodeInRect(fr, *nodes[i], x0, y0, x1, y1, mode == GS_SELECT_CROSSING)) out.push_back(i);
    } else if (mode == GS_SELECT_FENCE) {
        if (pts.size() < 2) return out;
        for (int32_t i = 0; i < n; ++i)
            if (!nodes[i]->hidden && NodeCrossesFence(fr, *nodes[i], pts)) out.push_back(i);
    } else if (mode == GS_SELECT_WPOLY || mode == GS_SELECT_CPOLY) {
        if (pts.size() < 3) return out;
        for (int32_t i = 0; i < n; ++i)
            if (!nodes[i]->hidden && NodeInPolygon(fr, *nodes[i], pts, mode == GS_SELECT_CPOLY)) out.push_back(i);
    }
    return out;
}

std::vector<P2> ToPoints(const int32_t* xy, int32_t n) {
    std::vector<P2> pts;
    if (!xy || n <= 0) return pts;
    pts.reserve(n);
    for (int32_t i = 0; i < n; ++i) pts.push_back({ static_cast<float>(xy[2 * i]), static_cast<float>(xy[2 * i + 1]) });
    return pts;
}

int32_t SelectAndHighlight(GsViewContext* ctx, const std::vector<P2>& pts, int32_t mode, bool append, bool remove = false) {
    GsModel* model = ctx->mainModel;
    if (!model) return 0;
    std::vector<int32_t> hits = CollectSelection(ctx, pts, mode);
    if (remove) {
        for (int32_t i : hits) model->nodes[i]->highlighted = false;
    } else {
        if (!append) for (auto& n : model->nodes) n->highlighted = false;
        for (int32_t i : hits) model->nodes[i]->highlighted = true;
    }
    model->NotifySelectionChanged();
    return static_cast<int32_t>(hits.size());
}

void FinishPolySelection(GsViewContext* ctx, bool remove) {
    if (!ctx || !ctx->polySelecting) return;
    std::vector<P2> pts;
    pts.reserve(ctx->selPoly.size());
    for (const auto& pt : ctx->selPoly)
        pts.push_back({ static_cast<float>(pt.x), static_cast<float>(pt.y) });
    int32_t mode = GS_SELECT_WPOLY;
    if (ctx->selectTool == GS_SELTOOL_FENCE) mode = GS_SELECT_FENCE;
    else if (ctx->selectTool == GS_SELTOOL_CPOLY) mode = GS_SELECT_CPOLY;
    else if (ctx->selectTool == GS_SELTOOL_LASSO || ctx->selectTool == GS_SELTOOL_AUTO) {
        mode = (!ctx->selPoly.empty() && ctx->selPoly.back().x < ctx->selPoly.front().x)
            ? GS_SELECT_CPOLY : GS_SELECT_WPOLY;
    }
    ctx->polySelecting = false;
    ctx->selPoly.clear();
    if ((mode == GS_SELECT_FENCE && pts.size() >= 2) || pts.size() >= 3) {
        SelectAndHighlight(ctx, pts, mode, true, remove);
    }
}

// ----------------------------------------------------------------------------
// Cursor & OSNAP
// ----------------------------------------------------------------------------
void UpdateCursorAndSnap(GsViewContext* ctx, int mx, int my) {
    GsFrame fr = ComputeFrame(ctx);
    const float fx = static_cast<float>(mx), fy = static_cast<float>(my);
    Vec3 o, d;
    ScreenRay(fr, fx, fy, o, d);
    bool useGroundPlane = (std::fabs(fr.b.f.z) >= 0.25f) && (std::fabs(d.z) > 0.15f);
    float tGround = useGroundPlane ? (-o.z / d.z) : -1.0f;
    if (tGround > 0.0f && tGround < fr.D * 5.0f) ctx->cursorWorld = o + d * tGround;
    else ctx->cursorWorld = ScreenToTargetPlane(fr, ctx->cam, fx, fy);

    ctx->snapType = 0;
    if (!ctx->mainModel || !ctx->mainModel->selectable) return;
    const size_t nodeCount = ctx->mainModel->nodes.size();
    if (nodeCount == 0) return;

    // Tranh treo chuot khi mo canh lon (nhieu node hoac nhieu canh trong it mesh)
    if (nodeCount > 1000 || ctx->mainModel->batch.edges.size() > 8000) return;

    float best = kOsnapAperturePx * kOsnapAperturePx;
    int checkedEdges = 0;

    auto consider = [&](const Vec3& p, int type) {
        float sx, sy;
        if (!WorldToScreen(fr, p, sx, sy)) return;
        float d2 = (sx - fx) * (sx - fx) + (sy - fy) * (sy - fy);
        // Endpoint (type 1) uu tien hon Midpoint (type 2) trong vung 14px
        bool preferEndpoint = (type == 1 && ctx->snapType == 2 && d2 < 14.0f * 14.0f);
        if (d2 < best || preferEndpoint) {
            best = d2; ctx->snapType = type; ctx->snapWorld = p;
            ctx->snapScreen = { static_cast<LONG>(std::lround(sx)), static_cast<LONG>(std::lround(sy)) };
        }
    };
    if (ctx->jig.rubberBand) {
        consider(ctx->jig.basePoint, 1);
    }
    for (const auto& up : ctx->mainModel->nodes) {
        const GsNode& node = *up;
        if (node.hidden) continue;
        float x0, y0, x1, y1;
        if (ProjectBounds(fr, node.boundsMin, node.boundsMax, x0, y0, x1, y1) &&
            (fx < x0 - kOsnapAperturePx || fx > x1 + kOsnapAperturePx ||
             fy < y0 - kOsnapAperturePx || fy > y1 + kOsnapAperturePx)) continue;
        const GsMeshLevel& lvl = node.lods[0];
        for (const auto& e : lvl.edges) {
            Vec3 p0 = lvl.vertices[e.v0] + node.offset;
            Vec3 p1 = lvl.vertices[e.v1] + node.offset;
            consider(p0, 1);
            consider(p1, 1);
            consider((p0 + p1) * 0.5f, 2);
            if (++checkedEdges > 16384) break;
        }
        if (checkedEdges > 16384) break;
    }
    if (ctx->snapType != 0) ctx->cursorWorld = ctx->snapWorld;
}

// ----------------------------------------------------------------------------
// Dieu huong camera
// ----------------------------------------------------------------------------
// Perspective: dat position tai diem nhin (target - f*focal) de get_view nhat quan
void SnapPositionToFocal(GsViewContext* ctx) {
    if (!ctx->cam.perspective) return;
    GsFrame fr = ComputeFrame(ctx);
    ctx->cam.position = ctx->cam.target - fr.b.f * fr.focal;
}

// OdGsView::zoom: field / factor (focal co theo field)
void ZoomAbout(GsViewContext* ctx, const Vec3& pivot, float factor) {
    if (!(factor > 0.0f) || !std::isfinite(factor)) return;
    GsCamera& c = ctx->cam;
    float newH = c.fieldH / factor;
    if (newH < 1e-5f || newH > 1e9f) return;
    GsBasis b = CameraBasis(c);
    Vec3 newTarget = pivot + (c.target - pivot) * (1.0f / factor);
    float newDist = c.perspective ? b.dist / factor : b.dist;
    c.fieldW /= factor;
    c.fieldH = newH;
    c.target = newTarget;
    c.position = newTarget - b.f * newDist;
}

void PanPixels(GsViewContext* ctx, int dx, int dy) {
    GsFrame fr = ComputeFrame(ctx);
    float wpp = 2.0f * fr.halfH / fr.h;
    Vec3 delta = fr.b.r * (-dx * wpp) + fr.b.u * (dy * wpp);
    ctx->cam.target = ctx->cam.target + delta;
    ctx->cam.position = ctx->cam.position + delta;
}

// OdGsView::zoomExtents(minPt, maxPt): giu huong nhin, vua khit hop vao frustum
void ZoomExtentsBox(GsViewContext* ctx, const Vec3& mn, const Vec3& mx) {
    GsCamera& c = ctx->cam;
    GsBasis b = CameraBasis(c);
    float aspect = Aspect(ctx);
    Vec3 center = (mn + mx) * 0.5f;
    float hx = 0.0f, hy = 0.0f, hz = 0.0f;
    for (int i = 0; i < 8; ++i) {
        Vec3 p((i & 1) ? mx.x : mn.x, (i & 2) ? mx.y : mn.y, (i & 4) ? mx.z : mn.z);
        Vec3 d = p - center;
        hx = std::max(hx, std::fabs(d.dot(b.r)));
        hy = std::max(hy, std::fabs(d.dot(b.u)));
        hz = std::max(hz, std::fabs(d.dot(b.f)));
    }
    float boxHalf = std::max({hy, hx / aspect, 1e-3f});
    c.target = center;
    if (c.perspective) {
        // focal = k*halfH; phan gan nhat (truoc target hz) phai lot khung: halfH >= boxHalf + hz/k
        float k = FocalPerHalfHeight(c.lensLength, aspect);
        float halfH = (boxHalf + hz / k) * 1.08f;
        c.fieldH = 2.0f * halfH;
        c.fieldW = c.fieldH * aspect;
        c.position = center - b.f * (k * halfH);
    } else {
        c.fieldH = 2.0f * boxHalf * 1.08f;
        c.fieldW = c.fieldH * aspect;
        c.position = center - b.f * std::max(b.dist, hz * 2.0f + 1.0f);
    }
}

void ZoomExtentsImpl(GsViewContext* ctx) {
    Vec3 mn, mx;
    if (SceneExtents(ctx, mn, mx)) { ZoomExtentsBox(ctx, mn, mx); return; }
    GsCamera& c = ctx->cam;
    GsBasis b = CameraBasis(c);
    c.target = Vec3(0, 0, 0);
    c.fieldH = 200.0f;
    c.fieldW = c.fieldH * Aspect(ctx);
    c.position = c.target - b.f * 220.0f;
    SnapPositionToFocal(ctx);
}

void ZoomWindowPixels(GsViewContext* ctx, float x0, float y0, float x1, float y1) {
    float rw = std::fabs(x1 - x0), rh = std::fabs(y1 - y0);
    if (rw < 2 || rh < 2) return;
    GsFrame fr = ComputeFrame(ctx);
    float wpp = 2.0f * fr.halfH / fr.h;
    Vec3 center = ScreenToTargetPlane(fr, ctx->cam, (x0 + x1) * 0.5f, (y0 + y1) * 0.5f);
    float aspect = static_cast<float>(fr.w) / static_cast<float>(fr.h);
    float newH = std::max(rh * wpp, rw * wpp / aspect);
    Vec3 delta = center - ctx->cam.target;
    ctx->cam.target = center;
    ctx->cam.position = ctx->cam.position + delta;
    ZoomAbout(ctx, center, (2.0f * fr.halfH) / newH);
}

void InitDefaultCamera(GsViewContext* ctx) {
    GsCamera& c = ctx->cam;
    c = GsCamera{};
    c.position = Vec3(0, 0, 220.0f);
    CameraFromYawPitch(c, -45.0f, 35.264f);   // SE Isometric (1,-1,1) nhu AutoCAD
    c.fieldH = 160.0f;
    c.fieldW = c.fieldH * Aspect(ctx);
    SnapPositionToFocal(ctx);
}

// ----------------------------------------------------------------------------
// WndProc
// ----------------------------------------------------------------------------
LRESULT CALLBACK GsViewWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    auto* ctx = reinterpret_cast<GsViewContext*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
    switch (msg) {
        case WM_PAINT: {
            PAINTSTRUCT ps;
            BeginPaint(hwnd, &ps);
            RenderContext(ctx);
            EndPaint(hwnd, &ps);
            return 0;
        }
        case WM_ERASEBKGND:
            return 1;
        case WM_SIZE:
            if (ctx) {
                ctx->width = std::max(1, static_cast<int>(LOWORD(lParam)));
                ctx->height = std::max(1, static_cast<int>(HIWORD(lParam)));
                InvalidateView(ctx);
            }
            return 0;
        case WM_LBUTTONDOWN:
            if (ctx) {
                if (ctx->pickMode) {
                    int mx = static_cast<short>(LOWORD(lParam));
                    int my = static_cast<short>(HIWORD(lParam));
                    ctx->lastMouse.x = mx;
                    ctx->lastMouse.y = my;
                    UpdateCursorAndSnap(ctx, mx, my);
                    ctx->pendingPickWorld = ctx->cursorWorld;
                    ctx->hasPendingPick = true;
                    InvalidateOverlay(ctx);
                    return 0;
                }
                SetFocus(hwnd);
                SetCapture(hwnd);
                ctx->pressMouse.x = static_cast<short>(LOWORD(lParam));
                ctx->pressMouse.y = static_cast<short>(HIWORD(lParam));
                ctx->lastMouse = ctx->pressMouse;
                ctx->movedDuringPress = false;

                bool shift = (wParam & MK_SHIFT) != 0;
                bool alt = (GetKeyState(VK_MENU) & 0x8000) != 0;

                if (ctx->selectTool == GS_SELTOOL_ORBIT || (!ctx->selectionMode && !shift)) {
                    ctx->orbiting = true;
                } else if (ctx->impliedWindow) {
                    std::vector<P2> pts = {
                        P2{ static_cast<float>(ctx->selStart.x), static_cast<float>(ctx->selStart.y) },
                        P2{ static_cast<float>(ctx->pressMouse.x), static_cast<float>(ctx->pressMouse.y) }
                    };
                    int32_t mode = (ctx->selectTool == GS_SELTOOL_WINDOW) ? GS_SELECT_WINDOW
                                 : (ctx->selectTool == GS_SELTOOL_CROSSING) ? GS_SELECT_CROSSING
                                 : GS_SELECT_AUTO;
                    ctx->impliedWindow = false;
                    ReleaseCapture();
                    SelectAndHighlight(ctx, pts, mode, true, shift);
                    InvalidateView(ctx);
                } else if (ctx->selectTool == GS_SELTOOL_WPOLY ||
                           ctx->selectTool == GS_SELTOOL_CPOLY ||
                           ctx->selectTool == GS_SELTOOL_FENCE) {
                    ctx->polySelecting = true;
                    ctx->selPoly.push_back(ctx->pressMouse);
                    ReleaseCapture();
                    InvalidateView(ctx);
                } else if (ctx->selectTool == GS_SELTOOL_LASSO || alt) {
                    ctx->polySelecting = true;
                    ctx->selPoly.clear();
                    ctx->selPoly.push_back(ctx->pressMouse);
                } else {
                    ctx->selecting = true;
                    ctx->selStart = ctx->lastMouse;
                    ctx->selEnd = ctx->lastMouse;
                }
            }
            return 0;
        case WM_RBUTTONDOWN:
            if (ctx) {
                SetFocus(hwnd);
                ctx->pressMouse.x = static_cast<short>(LOWORD(lParam));
                ctx->pressMouse.y = static_cast<short>(HIWORD(lParam));
                ctx->lastMouse = ctx->pressMouse;
                ctx->movedDuringPress = false;
                if (ctx->polySelecting) {
                    FinishPolySelection(ctx, (wParam & MK_SHIFT) != 0);
                    InvalidateView(ctx);
                } else if (ctx->impliedWindow) {
                    ctx->impliedWindow = false;
                    InvalidateView(ctx);
                } else {
                    SetCapture(hwnd);
                    ctx->orbiting = true;
                }
            }
            return 0;
        case WM_RBUTTONUP:
            if (ctx && ctx->orbiting) {
                ctx->orbiting = false;
                ReleaseCapture();
                InvalidateView(ctx);
            }
            return 0;
        case WM_MBUTTONDOWN:
            if (ctx) {
                SetFocus(hwnd);
                SetCapture(hwnd);
                ctx->lastMouse.x = static_cast<short>(LOWORD(lParam));
                ctx->lastMouse.y = static_cast<short>(HIWORD(lParam));
                if (wParam & MK_SHIFT) ctx->orbiting = true;   // Shift + chuot giua = 3DORBIT
                else ctx->panning = true;
            }
            return 0;
        case WM_MBUTTONDBLCLK:
            if (ctx) { ZoomExtentsImpl(ctx); InvalidateView(ctx); }
            return 0;
        case WM_MOUSEMOVE:
            if (ctx) {
                int mx = static_cast<short>(LOWORD(lParam));
                int my = static_cast<short>(HIWORD(lParam));
                if (!ctx->mouseInside) {
                    ctx->mouseInside = true;
                    TRACKMOUSEEVENT tme{sizeof(TRACKMOUSEEVENT), TME_LEAVE, hwnd, 0};
                    TrackMouseEvent(&tme);
                }
                int dx = mx - ctx->lastMouse.x;
                int dy = my - ctx->lastMouse.y;
                if (std::abs(mx - ctx->pressMouse.x) > 3 || std::abs(my - ctx->pressMouse.y) > 3)
                    ctx->movedDuringPress = true;
                ctx->lastMouse.x = mx;
                ctx->lastMouse.y = my;
                if (ctx->selecting || ctx->impliedWindow) {
                    ctx->selEnd.x = mx;
                    ctx->selEnd.y = my;
                } else if (ctx->polySelecting &&
                           (ctx->selectTool == GS_SELTOOL_LASSO || (GetKeyState(VK_MENU) & 0x8000))) {
                    if (!ctx->selPoly.empty()) {
                        int lx = mx - ctx->selPoly.back().x, ly = my - ctx->selPoly.back().y;
                        if (lx * lx + ly * ly >= 36) ctx->selPoly.push_back(POINT{mx, my});
                    }
                } else if (ctx->orbiting) {
                    float yaw, pitch;
                    CameraToYawPitch(ctx->cam, yaw, pitch);
                    CameraFromYawPitch(ctx->cam, yaw - dx * 0.45f, pitch + dy * 0.45f);
                } else if (ctx->panning) {
                    PanPixels(ctx, dx, dy);
                }
                if (!ctx->orbiting && !ctx->panning) {
                    UpdateCursorAndSnap(ctx, mx, my);
                    InvalidateOverlay(ctx);
                } else {
                    InvalidateView(ctx);
                }
            }
            return 0;
        case WM_MOUSELEAVE:
            if (ctx) {
                ctx->mouseInside = false;
                ctx->snapType = 0;
                InvalidateOverlay(ctx);
            }
            return 0;
        case WM_LBUTTONUP:
            if (ctx && (ctx->orbiting || ctx->selecting || ctx->polySelecting)) {
                bool wasClick = !ctx->movedDuringPress;
                bool wasSelecting = ctx->selecting;
                bool wasLasso = ctx->polySelecting &&
                    (ctx->selectTool == GS_SELTOOL_LASSO || (GetKeyState(VK_MENU) & 0x8000));
                ctx->orbiting = false;
                ctx->selecting = false;
                ReleaseCapture();
                bool shift = (wParam & MK_SHIFT) != 0;
                float ux = static_cast<short>(LOWORD(lParam)), uy = static_cast<short>(HIWORD(lParam));
                if (wasLasso) {
                    FinishPolySelection(ctx, shift);
                } else if (wasClick && wasSelecting) {
                    int32_t hit = PickNodeAt(ctx, ux, uy);
                    if (hit >= 0) {
                        SelectAndHighlight(ctx, { P2{ux, uy} }, GS_SELECT_POINT, true, shift);
                    } else {
                        ctx->impliedWindow = true;
                        ctx->selStart = ctx->pressMouse;
                        ctx->selEnd = ctx->pressMouse;
                    }
                } else if (wasSelecting) {
                    std::vector<P2> pts = { P2{ static_cast<float>(ctx->selStart.x), static_cast<float>(ctx->selStart.y) }, P2{ ux, uy } };
                    int32_t mode = (ctx->selectTool == GS_SELTOOL_WINDOW) ? GS_SELECT_WINDOW
                                 : (ctx->selectTool == GS_SELTOOL_CROSSING) ? GS_SELECT_CROSSING
                                 : GS_SELECT_AUTO;
                    SelectAndHighlight(ctx, pts, mode, true, shift);
                }
                InvalidateView(ctx);
            }
            return 0;
        case WM_KEYDOWN:
            if (ctx) {
                if (wParam == VK_ESCAPE) {
                    ctx->selecting = false;
                    ctx->impliedWindow = false;
                    ctx->polySelecting = false;
                    ctx->selPoly.clear();
                    ctx->selectTool = GS_SELTOOL_AUTO;
                    gs_view_clear_selection(ctx);
                    InvalidateView(ctx);
                    return 0;
                }
                if (wParam == VK_RETURN && ctx->polySelecting) {
                    FinishPolySelection(ctx, (GetKeyState(VK_SHIFT) & 0x8000) != 0);
                    InvalidateView(ctx);
                    return 0;
                }
                if (wParam == 'A' && (GetKeyState(VK_CONTROL) & 0x8000)) {
                    gs_view_select_all(ctx);
                    return 0;
                }
            }
            break;
        case WM_MBUTTONUP:
            if (ctx && (ctx->panning || ctx->orbiting)) {
                ctx->panning = false;
                ctx->orbiting = false;
                ReleaseCapture();
                InvalidateView(ctx);
            }
            return 0;
        case WM_MOUSEWHEEL:
            if (ctx) {
                POINT pt{ static_cast<short>(LOWORD(lParam)), static_cast<short>(HIWORD(lParam)) };
                ScreenToClient(hwnd, &pt);   // lParam cua WM_MOUSEWHEEL la toa do man hinh
                short delta = GET_WHEEL_DELTA_WPARAM(wParam);
                float factor = delta > 0 ? 1.136f : 0.88f;
                GsFrame fr = ComputeFrame(ctx);
                ZoomAbout(ctx, ScreenToTargetPlane(fr, ctx->cam, static_cast<float>(pt.x), static_cast<float>(pt.y)), factor);
                InvalidateView(ctx);
            }
            return 0;
        case WM_CAPTURECHANGED:
            if (ctx && reinterpret_cast<HWND>(lParam) != hwnd) {
                ctx->orbiting = ctx->panning = ctx->selecting = false;
            }
            return 0;
    }
    return DefWindowProcW(hwnd, msg, wParam, lParam);
}

void RegisterGsViewClass() {
    static bool registered = false;
    if (registered) return;
    WNDCLASSEXW wc{};
    wc.cbSize = sizeof(wc);
    wc.style = CS_OWNDC | CS_HREDRAW | CS_VREDRAW | CS_DBLCLKS;
    wc.lpfnWndProc = GsViewWndProc;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hCursor = LoadCursorW(nullptr, reinterpret_cast<LPCWSTR>(IDC_ARROW));
    wc.lpszClassName = L"MyCAD_GsView_OpenGL";
    RegisterClassExW(&wc);
    registered = true;
}

inline GsViewContext* Ctx(void* raw) { return reinterpret_cast<GsViewContext*>(raw); }
inline GsModel* Mdl(void* raw) { return reinterpret_cast<GsModel*>(raw); }
inline Vec3 V3(const float* p) { return Vec3(p[0], p[1], p[2]); }

} // namespace

// ============================================================================
// C API
// ============================================================================
extern "C" {

// ---------------------------------------------------------------- Device/View
CAD_API void* gs_view_create(void* parent_hwnd, int32_t width, int32_t height) {
    RegisterGsViewClass();
    auto* ctx = new GsViewContext();
    ctx->width = std::max(1, width);
    ctx->height = std::max(1, height);
    EnsureMainModel(ctx);
    InitDefaultCamera(ctx);

    DWORD style = parent_hwnd
        ? (WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS | WS_CLIPCHILDREN)
        : WS_OVERLAPPEDWINDOW;

    ctx->hwnd = CreateWindowExW(0, L"MyCAD_GsView_OpenGL", L"", style,
                                0, 0, ctx->width, ctx->height,
                                reinterpret_cast<HWND>(parent_hwnd), nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!ctx->hwnd) {
        ViewSetMainModel(ctx, nullptr);
        delete ctx;
        return nullptr;
    }

    SetWindowLongPtrW(ctx->hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(ctx));
    ctx->hdc = GetDC(ctx->hwnd);

    PIXELFORMATDESCRIPTOR pfd{};
    pfd.nSize = sizeof(pfd);
    pfd.nVersion = 1;
    pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
    pfd.iPixelType = PFD_TYPE_RGBA;
    pfd.cColorBits = 32;
    pfd.cDepthBits = 24;
    pfd.iLayerType = PFD_MAIN_PLANE;

    int fmt = ChoosePixelFormat(ctx->hdc, &pfd);
    if (fmt != 0 && SetPixelFormat(ctx->hdc, fmt, &pfd)) {
        ctx->hglrc = wglCreateContext(ctx->hdc);
    }
    RenderContext(ctx);
    return ctx;
}

CAD_API void gs_view_destroy(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    // Giong ReleaseGsViewCaches(): go view khoi moi model truoc khi huy device
    ViewSetMainModel(ctx, nullptr);
    std::vector<GsModel*> extras;
    extras.swap(ctx->extraModels);
    for (auto* m : extras) { m->DetachView(ctx); m->Release(); }

    if (ctx->hwnd) SetWindowLongPtrW(ctx->hwnd, GWLP_USERDATA, 0);
    if (ctx->hglrc) {
        if (ctx->hdc && (ctx->sceneFbo || ctx->sceneColorRb || ctx->sceneDepthRb)) {
            wglMakeCurrent(ctx->hdc, ctx->hglrc);
            auto& fbo = FboApi();
            if (fbo.ok) {
                if (ctx->sceneFbo) fbo.delFbo(1, &ctx->sceneFbo);
                if (ctx->sceneColorRb) fbo.delRb(1, &ctx->sceneColorRb);
                if (ctx->sceneDepthRb) fbo.delRb(1, &ctx->sceneDepthRb);
            }
        }
        if (wglGetCurrentContext() == ctx->hglrc) wglMakeCurrent(nullptr, nullptr);
        wglDeleteContext(ctx->hglrc);
    }
    if (ctx->hdc && ctx->hwnd) ReleaseDC(ctx->hwnd, ctx->hdc);
    if (ctx->hwnd) DestroyWindow(ctx->hwnd);
    delete ctx;
}

CAD_API void* gs_view_get_hwnd(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->hwnd : nullptr;
}

CAD_API void gs_view_resize(void* raw, int32_t width, int32_t height) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->hwnd) return;
    ctx->width = std::max(1, width);
    ctx->height = std::max(1, height);
    ctx->cam.fieldW = ctx->cam.fieldH * Aspect(ctx);
    SetWindowPos(ctx->hwnd, nullptr, 0, 0, ctx->width, ctx->height, SWP_NOZORDER | SWP_NOMOVE);
    InvalidateView(ctx);
}

CAD_API void gs_view_render(void* raw) { RenderContext(Ctx(raw)); }
CAD_API void gs_view_invalidate(void* raw) { InvalidateView(Ctx(raw)); }

CAD_API void gs_view_set_background_color(void* raw, uint32_t rgb) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->background = rgb & 0xFFFFFF;
    InvalidateView(ctx);
}

CAD_API uint32_t gs_view_get_background_color(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->background : 0x16181D;
}

CAD_API void gs_view_set_grid_visible(void* raw, int32_t visible) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->gridVisible = visible != 0;
    InvalidateView(ctx);
}

// ------------------------------------------------------- Mesh (API cu -> model)
CAD_API void gs_view_clear(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    EnsureMainModel(ctx)->Clear();
    ctx->lodCounts[0] = ctx->lodCounts[1] = ctx->lodCounts[2] = ctx->lodCounts[3] = 0;
    ctx->snapType = 0;
}

CAD_API void gs_view_set_mesh(
    void* raw,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count)
{
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    EnsureMainModel(ctx)->Clear();
    gs_view_add_mesh(raw, vertices, vert_count, normals, triangles, tri_count, edges, edge_count, 0, 0, 0);
}

CAD_API void gs_view_add_mesh(
    void* raw,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz)
{
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    if (gs_model_add_mesh(EnsureMainModel(ctx), vertices, vert_count, normals,
                          triangles, tri_count, edges, edge_count, ox, oy, oz) >= 0) {
        ZoomExtentsImpl(ctx);   // giu hanh vi cu
        InvalidateView(ctx);
    }
}

// --------------------------------------------------------------- Render mode
CAD_API void gs_view_set_visual_style(void* raw, int32_t style) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->visualStyle = std::max(0, std::min(9, style));
    ctx->renderMode = StyleToRenderMode(ctx->visualStyle);
    InvalidateView(ctx);
}

CAD_API int32_t gs_view_get_visual_style(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->visualStyle : 5;
}

CAD_API void gs_view_set_render_mode(void* raw, int32_t mode) {
    auto* ctx = Ctx(raw);
    if (!ctx || mode < GS_RM_2D_OPTIMIZED || mode > GS_RM_GOURAUD_SHADED_WITH_WIRE) return;
    ctx->renderMode = mode;
    ctx->visualStyle = RenderModeToStyle(mode);
    InvalidateView(ctx);
}

CAD_API int32_t gs_view_get_render_mode(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->renderMode : GS_RM_GOURAUD_SHADED_WITH_WIRE;
}

// ----------------------------------------------------------------- Selection
CAD_API void gs_view_set_selection_mode(void* raw, int32_t enabled) {
    auto* ctx = Ctx(raw);
    if (ctx) ctx->selectionMode = (enabled != 0);
}

CAD_API void gs_view_set_pick_mode(void* raw, int32_t enabled) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->pickMode = (enabled != 0);
    if (!ctx->pickMode) ctx->hasPendingPick = false;
    if (ctx->pickMode) {
        ctx->selecting = false;
        ctx->impliedWindow = false;
        ctx->polySelecting = false;
        ctx->orbiting = false;
        InvalidateOverlay(ctx);
    }
}

CAD_API int32_t gs_view_pop_pending_pick(void* raw, float* out_x, float* out_y, float* out_z) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->hasPendingPick) return 0;
    ctx->hasPendingPick = false;
    if (out_x) *out_x = ctx->pendingPickWorld.x;
    if (out_y) *out_y = ctx->pendingPickWorld.y;
    if (out_z) *out_z = ctx->pendingPickWorld.z;
    return 1;
}

CAD_API void gs_view_set_jig_rubberband(void* raw, int32_t active, Vec3 base_pt, int32_t ortho, uint32_t rgb) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->jig.rubberBand = (active != 0);
    ctx->jig.basePoint = base_pt;
    ctx->jig.ortho = (ortho != 0);
    ctx->jig.rgb = rgb;
    if (ctx->jig.rubberBand) ctx->jig.segmentPairs.clear();
    InvalidateOverlay(ctx);
}

CAD_API void gs_view_set_jig_segments(void* raw, const Vec3* pts, int32_t point_count, uint32_t rgb) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->jig.rubberBand = false;
    ctx->jig.rgb = rgb;
    ctx->jig.segmentPairs.clear();
    if (pts && point_count >= 2) {
        ctx->jig.segmentPairs.assign(pts, pts + point_count);
    }
    InvalidateOverlay(ctx);
}

CAD_API void gs_view_clear_jig(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    if (!ctx->jig.rubberBand && ctx->jig.segmentPairs.empty()) return;
    ctx->jig.rubberBand = false;
    ctx->jig.segmentPairs.clear();
    InvalidateOverlay(ctx);
}

CAD_API int32_t gs_view_get_selected_index(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->mainModel) return -1;
    auto& nodes = ctx->mainModel->nodes;
    for (int32_t i = 0; i < static_cast<int32_t>(nodes.size()); ++i)
        if (nodes[i]->highlighted) return i;
    return -1;
}

CAD_API void gs_view_set_selected_index(void* raw, int32_t index) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->mainModel) return;
    auto& nodes = ctx->mainModel->nodes;
    for (int32_t i = 0; i < static_cast<int32_t>(nodes.size()); ++i) nodes[i]->highlighted = (i == index);
    ctx->mainModel->NotifySelectionChanged();
}

CAD_API int32_t gs_view_pick_at(void* raw, int32_t screen_x, int32_t screen_y) {
    auto* ctx = Ctx(raw);
    if (!ctx) return -1;
    SelectAndHighlight(ctx, { P2{ static_cast<float>(screen_x), static_cast<float>(screen_y) } }, GS_SELECT_POINT, false);
    return gs_view_get_selected_index(raw);
}

CAD_API int32_t gs_view_select(void* raw, int32_t x0, int32_t y0, int32_t x1, int32_t y1, int32_t mode, int32_t append) {
    auto* ctx = Ctx(raw);
    if (!ctx) return 0;
    int32_t xy[4] = { x0, y0, x1, y1 };
    int32_t n = (mode == GS_SELECT_POINT || mode == GS_SELECT_POINT_LAST) ? 1 : 2;
    return SelectAndHighlight(ctx, ToPoints(xy, n), mode, append != 0);
}

CAD_API int32_t gs_view_select_points(void* raw, const int32_t* xy, int32_t n_points, int32_t mode, int32_t append) {
    auto* ctx = Ctx(raw);
    return ctx ? SelectAndHighlight(ctx, ToPoints(xy, n_points), mode, append != 0) : 0;
}

CAD_API int32_t gs_view_select_reactor(void* raw, const int32_t* xy, int32_t n_points, int32_t mode,
                                       GsSelectionReactorFn reactor, void* user) {
    auto* ctx = Ctx(raw);
    if (!ctx || !reactor) return 0;
    int32_t reported = 0;
    for (int32_t idx : CollectSelection(ctx, ToPoints(xy, n_points), mode)) {
        int32_t r = reactor(user, idx);
        if (r == GS_SEL_SKIP) continue;
        ++reported;
        if (r == GS_SEL_BREAK) break;
    }
    return reported;
}

CAD_API int32_t gs_view_get_selected_count(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->mainModel) return 0;
    int32_t n = 0;
    for (const auto& node : ctx->mainModel->nodes) if (node->highlighted) ++n;
    return n;
}

CAD_API int32_t gs_view_get_selected_indices(void* raw, int32_t* out_indices, int32_t max_count) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->mainModel || !out_indices || max_count <= 0) return 0;
    int32_t n = 0;
    auto& nodes = ctx->mainModel->nodes;
    for (int32_t i = 0; i < static_cast<int32_t>(nodes.size()) && n < max_count; ++i)
        if (nodes[i]->highlighted) out_indices[n++] = i;
    return n;
}

CAD_API void gs_view_clear_selection(void* raw) { gs_view_set_selected_index(raw, -1); }

CAD_API void gs_view_set_select_tool(void* raw, int32_t tool) {
    if (auto* ctx = Ctx(raw)) {
        ctx->selectTool = tool;
        ctx->selecting = false;
        ctx->impliedWindow = false;
        ctx->polySelecting = false;
        ctx->selPoly.clear();
        ctx->selectionMode = (tool != GS_SELTOOL_ORBIT);
        InvalidateView(ctx);
    }
}

CAD_API int32_t gs_view_get_select_tool(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->selectTool : GS_SELTOOL_AUTO;
}

CAD_API int32_t gs_view_select_all(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx || !ctx->mainModel) return 0;
    std::lock_guard<std::recursive_mutex> lk(ctx->mainModel->mtx);
    int32_t cnt = 0;
    for (auto& n : ctx->mainModel->nodes) {
        if (!n->hidden) { n->highlighted = true; ++cnt; }
    }
    ctx->mainModel->NotifySelectionChanged();
    return cnt;
}

// ----------------------------------------------------------------------- LOD
CAD_API void gs_view_set_auto_lod(void* raw, int32_t enabled) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->autoLod = (enabled != 0);
    InvalidateView(ctx);
}

CAD_API void gs_view_set_lod_debug_colors(void* raw, int32_t enabled) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->lodDebugColors = (enabled != 0);
    InvalidateView(ctx);
}

CAD_API void gs_view_get_lod_stats(void* raw, int32_t* out_lod0, int32_t* out_lod1, int32_t* out_lod2, int32_t* out_lod3) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ComputeLodStats(ctx, ComputeFrame(ctx));
    if (out_lod0) *out_lod0 = ctx->lodCounts[0];
    if (out_lod1) *out_lod1 = ctx->lodCounts[1];
    if (out_lod2) *out_lod2 = ctx->lodCounts[2];
    if (out_lod3) *out_lod3 = ctx->lodCounts[3];
}

CAD_API void gs_view_get_cursor_info(
    void* raw,
    int32_t* out_screen_x, int32_t* out_screen_y,
    float* out_world_x, float* out_world_y, float* out_world_z,
    int32_t* out_snap_type,
    float* out_snap_x, float* out_snap_y, float* out_snap_z)
{
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    if (out_screen_x) *out_screen_x = ctx->lastMouse.x;
    if (out_screen_y) *out_screen_y = ctx->lastMouse.y;
    if (out_world_x) *out_world_x = ctx->cursorWorld.x;
    if (out_world_y) *out_world_y = ctx->cursorWorld.y;
    if (out_world_z) *out_world_z = ctx->cursorWorld.z;
    if (out_snap_type) *out_snap_type = ctx->snapType;
    if (out_snap_x) *out_snap_x = ctx->snapWorld.x;
    if (out_snap_y) *out_snap_y = ctx->snapWorld.y;
    if (out_snap_z) *out_snap_z = ctx->snapWorld.z;
}

// -------------------------------------------------------------------- Camera
CAD_API void gs_view_set_camera(void* raw, float yaw_deg, float pitch_deg) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    CameraFromYawPitch(ctx->cam, yaw_deg, pitch_deg);
    InvalidateView(ctx);
}

CAD_API void gs_view_get_camera(void* raw, float* out_yaw_deg, float* out_pitch_deg) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    float y, p;
    CameraToYawPitch(ctx->cam, y, p);
    if (out_yaw_deg) *out_yaw_deg = y;
    if (out_pitch_deg) *out_pitch_deg = p;
}

CAD_API void gs_view_set_view_preset(void* raw, int32_t preset) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    switch (preset) {
        case 1: CameraFromYawPitch(ctx->cam, -90.0f, 90.0f); break;   // Top
        case 2: CameraFromYawPitch(ctx->cam, -90.0f, 0.0f); break;    // Front
        case 3: CameraFromYawPitch(ctx->cam, 0.0f, 0.0f); break;      // Right
        case 4: CameraFromYawPitch(ctx->cam, 90.0f, 0.0f); break;     // Back
        case 5: CameraFromYawPitch(ctx->cam, 180.0f, 0.0f); break;    // Left
        case 6: CameraFromYawPitch(ctx->cam, -90.0f, -90.0f); break;  // Bottom
        default: CameraFromYawPitch(ctx->cam, -45.0f, 35.264f); break; // SE Iso (1,-1,1)
    }
    InvalidateView(ctx);
}

CAD_API void gs_view_set_view(void* raw, const float* pos, const float* target, const float* up,
                              float field_w, float field_h, int32_t perspective) {
    auto* ctx = Ctx(raw);
    if (!ctx || !pos || !target || !up) return;
    GsCamera c = ctx->cam;                 // giu lens/clip
    c.position = V3(pos);
    c.target = V3(target);
    c.up = V3(up);
    if (!IsFinite(c.position) || !IsFinite(c.target) || !IsFinite(c.up)) return;
    if ((c.target - c.position).length_sq() < 1e-20f) return;
    if (!std::isfinite(field_w) || !std::isfinite(field_h)) return;
    c.fieldW = std::max(1e-5f, std::fabs(field_w));
    c.fieldH = std::max(1e-5f, std::fabs(field_h));
    c.perspective = perspective != 0;
    c.up = CameraBasis(c).u;
    ctx->cam = c;
    if (ctx->hdc && ctx->hglrc) RenderContext(ctx);
    else InvalidateView(ctx);
}

CAD_API void gs_view_get_view(void* raw, float* out_pos, float* out_target, float* out_up,
                              float* out_field_w, float* out_field_h, int32_t* out_perspective) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    const GsCamera& c = ctx->cam;
    if (out_pos)    { out_pos[0] = c.position.x; out_pos[1] = c.position.y; out_pos[2] = c.position.z; }
    if (out_target) { out_target[0] = c.target.x; out_target[1] = c.target.y; out_target[2] = c.target.z; }
    if (out_up)     { out_up[0] = c.up.x; out_up[1] = c.up.y; out_up[2] = c.up.z; }
    if (out_field_w) *out_field_w = c.fieldW;
    if (out_field_h) *out_field_h = c.fieldH;
    if (out_perspective) *out_perspective = c.perspective ? 1 : 0;
}

CAD_API void gs_view_set_perspective(void* raw, int32_t perspective) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    bool p = perspective != 0;
    if (p == ctx->cam.perspective) return;
    ctx->cam.perspective = p;
    SnapPositionToFocal(ctx);
    InvalidateView(ctx);
}

CAD_API int32_t gs_view_is_perspective(void* raw) {
    auto* ctx = Ctx(raw);
    return (ctx && ctx->cam.perspective) ? 1 : 0;
}

CAD_API void gs_view_set_lens_length(void* raw, float lens_mm) {
    auto* ctx = Ctx(raw);
    if (!ctx || !(lens_mm > 0.0f) || !std::isfinite(lens_mm)) return;
    ctx->cam.lensLength = lens_mm;
    SnapPositionToFocal(ctx);
    InvalidateView(ctx);
}

CAD_API float gs_view_get_lens_length(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ctx->cam.lensLength : kDefaultLensMm;
}

CAD_API float gs_view_get_focal_length(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? ComputeFrame(ctx).focal : 0.0f;
}

CAD_API void gs_view_set_front_clip(void* raw, int32_t enable, float distance) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->cam.frontClipOn = enable != 0;
    if (std::isfinite(distance)) ctx->cam.frontClip = distance;
    InvalidateView(ctx);
}

CAD_API void gs_view_set_back_clip(void* raw, int32_t enable, float distance) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ctx->cam.backClipOn = enable != 0;
    if (std::isfinite(distance)) ctx->cam.backClip = distance;
    InvalidateView(ctx);
}

CAD_API void gs_view_get_clip(void* raw, int32_t* out_front_on, float* out_front, int32_t* out_back_on, float* out_back) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    if (out_front_on) *out_front_on = ctx->cam.frontClipOn ? 1 : 0;
    if (out_front) *out_front = ctx->cam.frontClip;
    if (out_back_on) *out_back_on = ctx->cam.backClipOn ? 1 : 0;
    if (out_back) *out_back = ctx->cam.backClip;
}

CAD_API void gs_view_zoom(void* raw, float factor) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ZoomAbout(ctx, ctx->cam.target, factor);
    InvalidateView(ctx);
}

CAD_API void gs_view_zoom_at(void* raw, int32_t screen_x, int32_t screen_y, float factor) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    GsFrame fr = ComputeFrame(ctx);
    ZoomAbout(ctx, ScreenToTargetPlane(fr, ctx->cam, static_cast<float>(screen_x), static_cast<float>(screen_y)), factor);
    InvalidateView(ctx);
}

CAD_API void gs_view_zoom_window(void* raw, int32_t x0, int32_t y0, int32_t x1, int32_t y1) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ZoomWindowPixels(ctx, static_cast<float>(x0), static_cast<float>(y0), static_cast<float>(x1), static_cast<float>(y1));
    InvalidateView(ctx);
}

CAD_API void gs_view_zoom_window_ndc(void* raw, float ll_x, float ll_y, float ur_x, float ur_y) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    float w = static_cast<float>(ctx->width), h = static_cast<float>(ctx->height);
    ZoomWindowPixels(ctx, ll_x * w, (1.0f - ll_y) * h, ur_x * w, (1.0f - ur_y) * h);   // NDC y len -> pixel y xuong
    InvalidateView(ctx);
}

CAD_API void gs_view_zoom_extents_box(void* raw, const float* min3, const float* max3) {
    auto* ctx = Ctx(raw);
    if (!ctx || !min3 || !max3) return;
    Vec3 a = V3(min3), b = V3(max3);
    if (!IsFinite(a) || !IsFinite(b)) return;
    ZoomExtentsBox(ctx, MinV(a, b), MaxV(a, b));
    InvalidateView(ctx);
}

CAD_API void gs_view_pan_pixels(void* raw, int32_t dx, int32_t dy) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    PanPixels(ctx, dx, dy);
    InvalidateView(ctx);
}

CAD_API void gs_view_dolly(void* raw, float eye_dx, float eye_dy, float eye_dz) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    // He Eye ODA: X = xVector, Y = up, Z = eyeVector (target -> camera)
    GsBasis b = CameraBasis(ctx->cam);
    Vec3 v = b.r * eye_dx + b.u * eye_dy - b.f * eye_dz;
    ctx->cam.position = ctx->cam.position + v;
    ctx->cam.target = ctx->cam.target + v;
    InvalidateView(ctx);
}

CAD_API void gs_view_orbit(void* raw, float yaw_delta_deg, float pitch_delta_deg) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    float y, p;
    CameraToYawPitch(ctx->cam, y, p);
    CameraFromYawPitch(ctx->cam, y + yaw_delta_deg, p + pitch_delta_deg);
    InvalidateView(ctx);
}

CAD_API void gs_view_orbit_camera(void* raw, float x_orbit_rad, float y_orbit_rad) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    // OdGsView::orbit: camera chay tren mat cau tam target; quay quanh truc X roi truc Y
    GsCamera& c = ctx->cam;
    GsBasis b = CameraBasis(c);
    Vec3 off = c.position - c.target;
    Vec3 up = b.u;
    off = RotateAroundAxis(off, b.r, x_orbit_rad);
    up = RotateAroundAxis(up, b.r, x_orbit_rad).normalized();
    off = RotateAroundAxis(off, up, y_orbit_rad);
    c.position = c.target + off;
    c.up = up;
    InvalidateView(ctx);
}

CAD_API void gs_view_pan_camera(void* raw, float x_pan_rad, float y_pan_rad) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    // OdGsView::pan: TARGET chay tren mat cau tam camera (nhin quanh)
    GsCamera& c = ctx->cam;
    GsBasis b = CameraBasis(c);
    Vec3 off = c.target - c.position;
    Vec3 up = b.u;
    off = RotateAroundAxis(off, b.r, x_pan_rad);
    up = RotateAroundAxis(up, b.r, x_pan_rad).normalized();
    off = RotateAroundAxis(off, up, y_pan_rad);
    c.target = c.position + off;
    c.up = up;
    InvalidateView(ctx);
}

CAD_API void gs_view_roll_rad(void* raw, float roll_rad) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    // CCW nhin tu camera ve target = up quay theo chieu kim dong ho (dung mo ta ODA)
    GsBasis b = CameraBasis(ctx->cam);
    ctx->cam.up = RotateAroundAxis(b.u, b.f, roll_rad).normalized();
    InvalidateView(ctx);
}

CAD_API void gs_view_roll(void* raw, float angle_deg) { gs_view_roll_rad(raw, angle_deg * kDeg2Rad); }

CAD_API void gs_view_zoom_extents(void* raw) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    ZoomExtentsImpl(ctx);
    InvalidateView(ctx);
}

CAD_API int32_t gs_view_point_in_view(void* raw, float x, float y, float z) {
    auto* ctx = Ctx(raw);
    if (!ctx) return 0;
    return SphereVisible(ComputeFrame(ctx), Vec3(x, y, z), 0.0f) ? 1 : 0;
}

CAD_API int32_t gs_view_extents_in_view(void* raw, const float* min3, const float* max3) {
    auto* ctx = Ctx(raw);
    if (!ctx || !min3 || !max3) return 0;
    Vec3 a = V3(min3), b = V3(max3);
    return SphereVisible(ComputeFrame(ctx), (a + b) * 0.5f, (b - a).length() * 0.5f) ? 1 : 0;
}

CAD_API void gs_view_get_num_pixels_in_unit_square(void* raw, float x, float y, float z, float* out_px, float* out_py) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    GsFrame fr = ComputeFrame(ctx);
    float depth = (Vec3(x, y, z) - fr.eye).dot(fr.b.f);
    float ppu = PixelsPerUnit(fr, fr.perspective ? depth : fr.D);
    if (out_px) *out_px = ppu;
    if (out_py) *out_py = ppu;
}

// ------------------------------------------------------------------- Matrix
CAD_API void gs_view_get_matrix(void* raw, int32_t kind, float* out16) {
    auto* ctx = Ctx(raw);
    if (!ctx || !out16) return;
    GsFrame fr = ComputeFrame(ctx);
    const Mat4* m = &fr.worldToDevice;
    switch (kind) {
        case GS_MATRIX_VIEWING: m = &fr.viewing; break;
        case GS_MATRIX_PROJECTION: m = &fr.projection; break;
        case GS_MATRIX_SCREEN: m = &fr.screen; break;
        default: break;
    }
    std::memcpy(out16, m->m, sizeof(float) * 16);
}

CAD_API int32_t gs_view_world_to_screen(void* raw, float x, float y, float z, float* out_sx, float* out_sy) {
    auto* ctx = Ctx(raw);
    if (!ctx) return 0;
    GsFrame fr = ComputeFrame(ctx);
    float sx = 0, sy = 0;
    bool ok = WorldToScreen(fr, Vec3(x, y, z), sx, sy);
    if (out_sx) *out_sx = sx;
    if (out_sy) *out_sy = sy;
    return ok ? 1 : 0;
}

CAD_API void gs_view_screen_to_world_ray(void* raw, int32_t screen_x, int32_t screen_y, float* out_origin3, float* out_dir3) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    GsFrame fr = ComputeFrame(ctx);
    Vec3 o, d;
    ScreenRay(fr, static_cast<float>(screen_x), static_cast<float>(screen_y), o, d);
    if (out_origin3) { out_origin3[0] = o.x; out_origin3[1] = o.y; out_origin3[2] = o.z; }
    if (out_dir3)    { out_dir3[0] = d.x; out_dir3[1] = d.y; out_dir3[2] = d.z; }
}

// -------------------------------------------------------------------- Model
CAD_API void* gs_model_create(int32_t render_type) {
    auto* m = new GsModel();
    m->renderType = std::max<int32_t>(GS_RENDER_USER_BG1, std::min<int32_t>(GS_RENDER_USER_FG3, render_type));
    return m;
}

CAD_API void gs_model_release(void* raw) {
    if (auto* m = Mdl(raw)) m->Release();
}

CAD_API int32_t gs_model_add_mesh(
    void* raw,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz)
{
    auto* m = Mdl(raw);
    if (!m) return -1;
    auto node = std::make_unique<GsNode>();
    if (!BuildNode(*node, vertices, vert_count, normals, triangles, tri_count, edges, edge_count, ox, oy, oz))
        return -1;
    return m->Add(std::move(node));
}

CAD_API void gs_model_add_meshes_batch(
    void* raw, const GsMeshDesc* items, int32_t count, int32_t* out_indices)
{
    auto* m = Mdl(raw);
    if (!m || !items || count <= 0) return;

    std::vector<std::unique_ptr<GsNode>> built(static_cast<size_t>(count));
    const size_t n = static_cast<size_t>(count);

    auto buildRange = [&](size_t beg, size_t end) {
        for (size_t i = beg; i < end; ++i) {
            const GsMeshDesc& d = items[i];
            auto node = std::make_unique<GsNode>();
            if (BuildNode(*node, d.vertices, d.vert_count, d.normals,
                          d.triangles, d.tri_count, d.edges, d.edge_count,
                          d.ox, d.oy, d.oz)) {
                if (d.has_color) {
                    node->color = d.color_rgb & 0xFFFFFFu;
                    node->hasColor = true;
                }
                built[i] = std::move(node);
            }
        }
    };

    if (n >= 8) {
        const size_t hw = std::min<size_t>(std::max<unsigned>(2, std::thread::hardware_concurrency()), 8);
        const size_t workers = std::min(hw, n);
        std::vector<std::thread> threads;
        threads.reserve(workers > 1 ? workers - 1 : 0);
        for (size_t t = 1; t < workers; ++t) {
            threads.emplace_back(buildRange, (n * t) / workers, (n * (t + 1)) / workers);
        }
        buildRange(0, n / workers);
        for (auto& th : threads) th.join();
    } else {
        buildRange(0, n);
    }

    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        for (size_t i = 0; i < n; ++i) {
            if (!built[i]) {
                if (out_indices) out_indices[i] = -1;
                continue;
            }
            if (m->extentsValid) m->UnionExtents(*built[i]);
            m->nodes.push_back(std::move(built[i]));
            if (out_indices) out_indices[i] = static_cast<int32_t>(m->nodes.size()) - 1;
        }
        m->batch.Invalidate();
    }
    m->NotifyViews();
}

CAD_API int32_t gs_view_get_extents(void* raw, float* out_min3, float* out_max3) {
    auto* ctx = Ctx(raw);
    if (!ctx || !out_min3 || !out_max3) return 0;
    Vec3 mn, mx;
    if (!SceneExtents(ctx, mn, mx)) return 0;
    out_min3[0] = mn.x; out_min3[1] = mn.y; out_min3[2] = mn.z;
    out_max3[0] = mx.x; out_max3[1] = mx.y; out_max3[2] = mx.z;
    return 1;
}

CAD_API int32_t gs_model_update_mesh(
    void* raw, int32_t index,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz)
{
    auto* m = Mdl(raw);
    if (!m) return 0;
    auto node = std::make_unique<GsNode>();
    if (!BuildNode(*node, vertices, vert_count, normals, triangles, tri_count, edges, edge_count, ox, oy, oz))
        return 0;
    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        GsNode* old = m->NodeAt(index);
        if (!old) return 0;
        node->highlighted = old->highlighted;
        node->hidden = old->hidden;
        node->color = old->color;
        node->hasColor = old->hasColor;
        m->nodes[index] = std::move(node);
        m->InvalidateExtents();
        m->batch.Invalidate();
    }
    m->NotifyViews();
    return 1;
}

CAD_API int32_t gs_model_erase(void* raw, int32_t index) {
    auto* m = Mdl(raw);
    if (!m) return 0;
    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        if (!m->NodeAt(index)) return 0;
        m->nodes.erase(m->nodes.begin() + index);
        m->InvalidateExtents();
        m->batch.Invalidate();
    }
    m->NotifyViews();
    return 1;
}

CAD_API void gs_model_clear(void* raw) {
    if (auto* m = Mdl(raw)) m->Clear();
}

CAD_API int32_t gs_model_get_count(void* raw) {
    auto* m = Mdl(raw);
    return m ? static_cast<int32_t>(m->nodes.size()) : 0;
}

CAD_API int32_t gs_model_get_extents(void* raw, float* out_min3, float* out_max3) {
    auto* m = Mdl(raw);
    Vec3 a, b;
    if (!m || !m->GetExtents(a, b)) return 0;
    if (out_min3) { out_min3[0] = a.x; out_min3[1] = a.y; out_min3[2] = a.z; }
    if (out_max3) { out_max3[0] = b.x; out_max3[1] = b.y; out_max3[2] = b.z; }
    return 1;
}

CAD_API void gs_model_highlight(void* raw, int32_t index, int32_t on) {
    auto* m = Mdl(raw);
    GsNode* n = m ? m->NodeAt(index) : nullptr;
    if (!n) return;
    n->highlighted = on != 0;
    m->NotifySelectionChanged();
}

CAD_API void gs_model_hide(void* raw, int32_t index, int32_t hide) {
    auto* m = Mdl(raw);
    if (!m) return;
    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        GsNode* n = m->NodeAt(index);
        if (!n || !n->SetHidden(hide != 0)) return;
        m->InvalidateVisibility();
    }
    m->NotifyViews();
}

CAD_API int32_t gs_model_apply_hidden_mask(void* raw, const uint8_t* mask, int32_t count) {
    auto* m = Mdl(raw);
    if (!m || !mask || count <= 0) return 0;
    int32_t changes = 0;
    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        const auto limit = std::min(static_cast<size_t>(count), m->nodes.size());
        for (size_t i = 0; i < limit; ++i)
            if (m->nodes[i]->SetHidden(mask[i] != 0)) ++changes;
        if (changes != 0) m->InvalidateVisibility();
    }
    if (changes != 0) m->NotifyViews();
    return changes;
}

CAD_API void gs_model_invalidate(void* raw) {
    auto* m = Mdl(raw);
    if (!m) return;
    for (auto& n : m->nodes) for (auto& f : n->flat) f.reset();   // kInvalidateAll: bo cache phu
    m->InvalidateExtents();
    m->NotifyViews();
}

CAD_API int32_t gs_model_get_render_type(void* raw) {
    auto* m = Mdl(raw);
    return m ? m->renderType : GS_RENDER_MAIN;
}

CAD_API void gs_model_set_render_type(void* raw, int32_t render_type) {
    auto* m = Mdl(raw);
    if (!m) return;
    m->renderType = std::max<int32_t>(GS_RENDER_USER_BG1, std::min<int32_t>(GS_RENDER_USER_FG3, render_type));
    m->NotifyViews();
}

CAD_API void gs_model_set_selectable(void* raw, int32_t selectable) {
    if (auto* m = Mdl(raw)) m->selectable = selectable != 0;
}

CAD_API int32_t gs_model_is_selectable(void* raw) {
    auto* m = Mdl(raw);
    return (m && m->selectable) ? 1 : 0;
}

CAD_API void gs_model_set_view_extents_calculation(void* raw, int32_t enable) {
    auto* m = Mdl(raw);
    if (!m) return;
    m->viewExtentsCalc = enable != 0;
    m->NotifyViews();
}

CAD_API void gs_model_set_render_mode_override(void* raw, int32_t mode) {
    auto* m = Mdl(raw);
    if (!m) return;
    m->renderModeOverride = (mode >= GS_RM_2D_OPTIMIZED && mode <= GS_RM_GOURAUD_SHADED_WITH_WIRE) ? mode : GS_RM_NONE;
    m->NotifyViews();
}

CAD_API int32_t gs_model_get_render_mode_override(void* raw) {
    auto* m = Mdl(raw);
    return m ? m->renderModeOverride : GS_RM_NONE;
}

CAD_API void gs_model_set_node_color(void* raw, int32_t index, uint32_t rgb, int32_t use_color) {
    auto* m = Mdl(raw);
    GsNode* n = m ? m->NodeAt(index) : nullptr;
    if (!n) return;
    n->color = rgb & 0xFFFFFF;
    n->hasColor = use_color != 0;
    m->batch.Invalidate();
    m->NotifyViews();
}

CAD_API void gs_model_set_mesh_annotations(void* raw, const int32_t* indices, int32_t count, int32_t enabled) {
    auto* m = Mdl(raw);
    if (!m || !indices || count <= 0) return;
    bool changed = false;
    {
        std::lock_guard<std::recursive_mutex> lk(m->mtx);
        const bool annotation = enabled != 0;
        for (int32_t i = 0; i < count; ++i) {
            GsNode* node = m->NodeAt(indices[i]);
            if (!node || node->isAnnotation == annotation) continue;
            node->isAnnotation = annotation;
            changed = true;
        }
        if (changed) m->batch.Invalidate();
    }
    if (changed) m->NotifyViews();
}

CAD_API void gs_view_set_model(void* raw, void* model) {
    auto* ctx = Ctx(raw);
    if (!ctx) return;
    if (auto* m = Mdl(model)) {
        auto it = std::find(ctx->extraModels.begin(), ctx->extraModels.end(), m);
        if (it != ctx->extraModels.end()) { ctx->extraModels.erase(it); m->DetachView(ctx); m->Release(); }
    }
    ViewSetMainModel(ctx, Mdl(model));
    if (!ctx->mainModel) EnsureMainModel(ctx);
    ctx->snapType = 0;
}

CAD_API void* gs_view_get_model(void* raw) {
    auto* ctx = Ctx(raw);
    return ctx ? EnsureMainModel(ctx) : nullptr;
}

CAD_API void gs_view_add_model(void* raw, void* model) {
    auto* ctx = Ctx(raw);
    auto* m = Mdl(model);
    if (!ctx || !m || m == ctx->mainModel) return;
    if (std::find(ctx->extraModels.begin(), ctx->extraModels.end(), m) != ctx->extraModels.end()) return;
    m->AddRef();
    m->AttachView(ctx);
    ctx->extraModels.push_back(m);
    InvalidateViewExtents(ctx);
}

CAD_API void gs_view_erase_model(void* raw, void* model) {
    auto* ctx = Ctx(raw);
    auto* m = Mdl(model);
    if (!ctx || !m) return;
    auto it = std::find(ctx->extraModels.begin(), ctx->extraModels.end(), m);
    if (it == ctx->extraModels.end()) return;
    ctx->extraModels.erase(it);
    m->DetachView(ctx);
    m->Release();
    InvalidateViewExtents(ctx);
}

} // extern "C"
