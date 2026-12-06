#include "gs_view.h"
#include "lod_core.h"

#include <windows.h>
#include <gl/GL.h>
#include <algorithm>
#include <cmath>
#include <vector>

namespace {

constexpr float kPi = 3.14159265358979323846f;

struct GsMeshLevel {
    std::vector<Vec3> vertices;
    std::vector<Vec3> normals;
    std::vector<TriIndices> triangles;
    std::vector<EdgeIndices> edges;
};

struct GsSceneObject {
    GsMeshLevel lods[4]; // 0=High, 1=Medium, 2=Low, 3=Proxy (12-tri bounding box)
    Vec3 offset{0.0f, 0.0f, 0.0f};
    Vec3 boundsMin{0.0f, 0.0f, 0.0f};
    Vec3 boundsMax{0.0f, 0.0f, 0.0f};
    Vec3 center{0.0f, 0.0f, 0.0f};
    float radius = 10.0f;
    int32_t activeLod = 0;
    bool selected = false;
};

struct GsViewContext {
    HWND hwnd = nullptr;
    HDC hdc = nullptr;
    HGLRC hglrc = nullptr;
    int width = 800;
    int height = 600;

    // Camera (spherical orbit around target)
    float yawDeg = 45.0f;
    float pitchDeg = 35.264f;
    float distance = 220.0f;
    Vec3 target{0.0f, 0.0f, 0.0f};
    int32_t visualStyle = 5; // 0=2DWire, 1=Wire, 2=Hidden, 3=Conceptual, 4=Shaded, 5=ShadedEdges, 6=ShadesOfGray, 7=Sketchy, 8=XRay, 9=Realistic

    // LOD Engine state
    bool autoLod = true;
    bool lodDebugColors = false;
    int32_t lodCounts[4] = {0, 0, 0, 0};

    // Mouse interaction state
    bool orbiting = false;
    bool panning = false;
    bool selecting = false;
    bool selectionMode = false;
    bool mouseInside = false;
    bool movedDuringPress = false;
    POINT pressMouse{0, 0};
    POINT selStart{0, 0};
    POINT selEnd{0, 0};
    POINT lastMouse{0, 0};

    // Live Cursor & OSNAP state
    Vec3 cursorWorld{0.0f, 0.0f, 0.0f};
    int32_t snapType = 0; // 0=None, 1=Endpoint, 2=Midpoint
    Vec3 snapWorld{0.0f, 0.0f, 0.0f};
    POINT snapScreen{0, 0};

    // Multi-object scene
    std::vector<GsSceneObject> objects;
    Vec3 sceneMin{0.0f, 0.0f, 0.0f};
    Vec3 sceneMax{0.0f, 0.0f, 0.0f};
};

static GsMeshLevel BuildBoundingProxy(const Vec3& bmin, const Vec3& bmax) {
    GsMeshLevel proxy;
    proxy.vertices = {
        {bmin.x, bmin.y, bmin.z}, {bmax.x, bmin.y, bmin.z},
        {bmax.x, bmax.y, bmin.z}, {bmin.x, bmax.y, bmin.z},
        {bmin.x, bmin.y, bmax.z}, {bmax.x, bmin.y, bmax.z},
        {bmax.x, bmax.y, bmax.z}, {bmin.x, bmax.y, bmax.z}
    };
    proxy.normals.assign(8, Vec3(0, 0, 1));
    proxy.triangles = {
        {0,2,1},{0,3,2}, {4,5,6},{4,6,7},
        {0,1,5},{0,5,4}, {2,3,7},{2,7,6},
        {0,4,7},{0,7,3}, {1,2,6},{1,6,5}
    };
    proxy.edges = {
        {0,1},{1,2},{2,3},{3,0},
        {4,5},{5,6},{6,7},{7,4},
        {0,4},{1,5},{2,6},{3,7}
    };
    return proxy;
}

static void SetPerspectiveMatrix(float fovYDeg, float aspect, float zNear, float zFar) {
    float fH = std::tan(fovYDeg * kPi / 360.0f) * zNear;
    float fW = fH * aspect;
    glFrustum(-fW, fW, -fH, fH, zNear, zFar);
}

static void SetLookAtMatrix(const Vec3& eye, const Vec3& center, const Vec3& up) {
    Vec3 f = (center - eye).normalized();
    Vec3 s = f.cross(up).normalized();
    Vec3 u = s.cross(f);

    float m[16] = {
         s.x,  u.x, -f.x, 0.0f,
         s.y,  u.y, -f.y, 0.0f,
         s.z,  u.z, -f.z, 0.0f,
        -s.dot(eye), -u.dot(eye), f.dot(eye), 1.0f
    };
    glMultMatrixf(m);
}

static void RenderContext(GsViewContext* ctx) {
    if (!ctx || !ctx->hdc || !ctx->hglrc) return;
    wglMakeCurrent(ctx->hdc, ctx->hglrc);

    int w = std::max(1, ctx->width);
    int h = std::max(1, ctx->height);
    glViewport(0, 0, w, h);

    glClearColor(0.086f, 0.094f, 0.114f, 1.0f); // #16181D
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);

    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    SetPerspectiveMatrix(40.0f, static_cast<float>(w) / static_cast<float>(h), 0.5f, 50000.0f);

    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    float yaw = ctx->yawDeg * kPi / 180.0f;
    float pitch = ctx->pitchDeg * kPi / 180.0f;
    float cp = std::cos(pitch);
    Vec3 camOffset(
        ctx->distance * cp * std::cos(yaw),
        ctx->distance * cp * std::sin(yaw),
        ctx->distance * std::sin(pitch)
    );
    Vec3 eye = ctx->target + camOffset;
    SetLookAtMatrix(eye, ctx->target, Vec3(0.0f, 0.0f, 1.0f));

    // Ground grid on XY plane + full Red X / Green Y / Blue Z axes (matching Python CADViewport)
    glDisable(GL_LIGHTING);
    glLineWidth(1.0f);
    glBegin(GL_LINES);
    for (int i = -10; i <= 10; ++i) {
        if (i == 0) continue;
        glColor3f(0.20f, 0.22f, 0.25f);
        float p = i * 20.0f;
        glVertex3f(-200.0f, p, 0.0f); glVertex3f(200.0f, p, 0.0f);
        glVertex3f(p, -200.0f, 0.0f); glVertex3f(p, 200.0f, 0.0f);
    }
    // Major axes
    glColor3f(0.85f, 0.22f, 0.22f); glVertex3f(-200.0f, 0.0f, 0.0f); glVertex3f(200.0f, 0.0f, 0.0f);
    glColor3f(0.22f, 0.78f, 0.30f); glVertex3f(0.0f, -200.0f, 0.0f); glVertex3f(0.0f, 200.0f, 0.0f);
    glColor3f(0.25f, 0.55f, 0.98f); glVertex3f(0.0f, 0.0f, 0.0f); glVertex3f(0.0f, 0.0f, 120.0f);
    glEnd();

    // Reset LOD stats
    ctx->lodCounts[0] = ctx->lodCounts[1] = ctx->lodCounts[2] = ctx->lodCounts[3] = 0;

    int st = ctx->visualStyle;
    static const float kLodColors[4][3] = {
        { 0.28f, 0.70f, 0.95f }, // LOD 0: Steel/Cyan
        { 0.25f, 0.85f, 0.35f }, // LOD 1: Bright Green
        { 0.95f, 0.85f, 0.20f }, // LOD 2: Golden Yellow
        { 0.95f, 0.35f, 0.20f }  // LOD 3: Coral Red
    };

    for (auto& obj : ctx->objects) {
        // Screen-space projective LOD selection (mirrors core/infrastructure/lod.py)
        int lod = 0;
        if (ctx->autoLod && !obj.selected) {
            float dist = std::max(1.0f, (obj.center - eye).length());
            float screenSizePx = (obj.radius * 2.0f / dist) * (static_cast<float>(h) * 1.15f);
            if (screenSizePx >= 150.0f) lod = 0;
            else if (screenSizePx >= 65.0f) lod = 1;
            else if (screenSizePx >= 24.0f) lod = 2;
            else lod = 3;
        }
        obj.activeLod = lod;
        ctx->lodCounts[lod]++;

        const GsMeshLevel& lvl = obj.lods[lod].vertices.empty() ? obj.lods[0] : obj.lods[lod];
        if (lvl.vertices.empty()) continue;

        glPushMatrix();
        glTranslatef(obj.offset.x, obj.offset.y, obj.offset.z);

        bool drawFaces = (st >= 2 && st != 7) && !lvl.triangles.empty();
        bool drawEdges = (st != 4) && !lvl.edges.empty();

        if (drawFaces) {
            if (st == 2) {
                glDisable(GL_LIGHTING);
                glColor3f(0.086f, 0.094f, 0.114f);
            } else {
                glEnable(GL_LIGHTING);
                glEnable(GL_LIGHT0);
                glEnable(GL_COLOR_MATERIAL);

                float lightPos[] = { 200.0f, 300.0f, 500.0f, 0.0f };
                float ambient[] = { 0.35f, 0.38f, 0.42f, 1.0f };
                float diffuse[] = { 0.85f, 0.85f, 0.85f, 1.0f };
                glLightfv(GL_LIGHT0, GL_POSITION, lightPos);
                glLightfv(GL_LIGHT0, GL_AMBIENT, ambient);
                glLightfv(GL_LIGHT0, GL_DIFFUSE, diffuse);

                if (st == 9) {
                    float spec[] = { 0.7f, 0.7f, 0.7f, 1.0f };
                    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, spec);
                    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 48.0f);
                }

                if (obj.selected) {
                    glColor4f(0.15f, 0.75f, 1.0f, st == 8 ? 0.55f : 1.0f); // Selected bright cyan
                } else if (ctx->lodDebugColors) {
                    glColor4f(kLodColors[lod][0], kLodColors[lod][1], kLodColors[lod][2], st == 8 ? 0.45f : 1.0f);
                } else if (st == 6) {
                    glColor4f(0.62f, 0.64f, 0.68f, 1.0f);
                } else if (st == 3) {
                    glColor4f(0.32f, 0.66f, 0.92f, 1.0f);
                } else {
                    glColor4f(0.28f, 0.58f, 0.88f, st == 8 ? 0.42f : 1.0f);
                }

                if (st == 8) {
                    glEnable(GL_BLEND);
                    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
                    glDepthMask(GL_FALSE);
                }
            }

            glEnable(GL_POLYGON_OFFSET_FILL);
            glPolygonOffset(1.0f, 1.0f);

            glBegin(GL_TRIANGLES);
            bool hasNorms = lvl.normals.size() == lvl.vertices.size();
            for (const auto& tri : lvl.triangles) {
                int idx[3] = { tri.v0, tri.v1, tri.v2 };
                for (int k = 0; k < 3; ++k) {
                    int vi = idx[k];
                    if (vi < 0 || vi >= static_cast<int>(lvl.vertices.size())) continue;
                    if (hasNorms) {
                        const auto& n = lvl.normals[vi];
                        glNormal3f(n.x, n.y, n.z);
                    }
                    const auto& v = lvl.vertices[vi];
                    glVertex3f(v.x, v.y, v.z);
                }
            }
            glEnd();

            if (st == 8) {
                glDepthMask(GL_TRUE);
                glDisable(GL_BLEND);
            }
            glDisable(GL_POLYGON_OFFSET_FILL);
            glDisable(GL_LIGHTING);
        }

        if (drawEdges) {
            if (obj.selected) {
                glColor3f(0.25f, 0.88f, 1.0f); // Selected highlight edge
            } else if (ctx->lodDebugColors && !drawFaces) {
                glColor3f(kLodColors[lod][0], kLodColors[lod][1], kLodColors[lod][2]);
            } else if (st == 7) {
                glColor3f(0.95f, 0.92f, 0.78f);
            } else if (st == 9) {
                glColor3f(0.60f, 0.72f, 0.86f);
            } else {
                glColor3f(0.85f, 0.92f, 1.0f);
            }
            glLineWidth(obj.selected ? 2.2f : (st == 7 ? 1.6f : 1.2f));
            glBegin(GL_LINES);
            for (const auto& e : lvl.edges) {
                if (e.v0 < 0 || e.v1 < 0 ||
                    e.v0 >= static_cast<int>(lvl.vertices.size()) ||
                    e.v1 >= static_cast<int>(lvl.vertices.size()))
                    continue;
                const auto& p0 = lvl.vertices[e.v0];
                const auto& p1 = lvl.vertices[e.v1];
                glVertex3f(p0.x, p0.y, p0.z);
                glVertex3f(p1.x, p1.y, p1.z);
            }
            glEnd();
        }

        glPopMatrix();
    }

    // 2D Screen-space Overlay: Bottom-Left 3D UCSICON Triad + AutoCAD Selection Box
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_LIGHTING);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0, w, h, 0, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();

    // Bottom-Left UCS Triad
    {
        float ux = 44.0f;
        float uy = static_cast<float>(h) - 44.0f;
        float arm = 26.0f;
        float yawRad = ctx->yawDeg * kPi / 180.0f;
        float pitchRad = ctx->pitchDeg * kPi / 180.0f;
        float cp2 = std::cos(pitchRad), sp2 = std::sin(pitchRad);
        float cy2 = std::cos(yawRad), sy2 = std::sin(yawRad);

        auto projAxis = [&](float ax, float ay, float az) -> std::pair<float, float> {
            float rx = -sy2, ry = cy2, rz = 0.0f;
            float fx = -cp2 * cy2, fy = -cp2 * sy2, fz = -sp2;
            float u_x = ry * fz - rz * fy;
            float u_y = rz * fx - rx * fz;
            float u_z = rx * fy - ry * fx;
            float sx = ax * rx + ay * ry + az * rz;
            float sy3 = ax * u_x + ay * u_y + az * u_z;
            return { ux + sx * arm, uy - sy3 * arm };
        };

        auto [xx, xy] = projAxis(1, 0, 0);
        auto [yx, yy] = projAxis(0, 1, 0);
        auto [zx, zy] = projAxis(0, 0, 1);

        glLineWidth(2.0f);
        glBegin(GL_LINES);
        glColor3f(0.95f, 0.28f, 0.28f); glVertex2f(ux, uy); glVertex2f(xx, xy);
        glColor3f(0.28f, 0.90f, 0.38f); glVertex2f(ux, uy); glVertex2f(yx, yy);
        glColor3f(0.28f, 0.58f, 0.98f); glVertex2f(ux, uy); glVertex2f(zx, zy);
        glEnd();
    }

    // AutoCAD Crosshair Cursor + Center Pickbox + Green OSNAP Marker
    if (ctx->mouseInside) {
        float mx = static_cast<float>(ctx->lastMouse.x);
        float my = static_cast<float>(ctx->lastMouse.y);

        // Full-viewport crosshair lines
        glColor3f(0.75f, 0.78f, 0.82f);
        glLineWidth(1.0f);
        glBegin(GL_LINES);
        glVertex2f(0.0f, my); glVertex2f(static_cast<float>(w), my);
        glVertex2f(mx, 0.0f); glVertex2f(mx, static_cast<float>(h));
        glEnd();

        // Center Pickbox (8x8)
        glBegin(GL_LINE_LOOP);
        glVertex2f(mx - 4.0f, my - 4.0f); glVertex2f(mx + 4.0f, my - 4.0f);
        glVertex2f(mx + 4.0f, my + 4.0f); glVertex2f(mx - 4.0f, my + 4.0f);
        glEnd();

        // Green OSNAP marker (1=Endpoint square, 2=Midpoint triangle)
        if (ctx->snapType != 0) {
            float sx = static_cast<float>(ctx->snapScreen.x);
            float sy = static_cast<float>(ctx->snapScreen.y);
            glColor3f(0.25f, 0.95f, 0.42f);
            glLineWidth(2.0f);
            if (ctx->snapType == 1) {
                glBegin(GL_LINE_LOOP);
                glVertex2f(sx - 6, sy - 6); glVertex2f(sx + 6, sy - 6);
                glVertex2f(sx + 6, sy + 6); glVertex2f(sx - 6, sy + 6);
                glEnd();
            } else {
                glBegin(GL_LINE_LOOP);
                glVertex2f(sx, sy - 7); glVertex2f(sx - 6, sy + 5); glVertex2f(sx + 6, sy + 5);
                glEnd();
            }
        }
    }

    // AutoCAD Selection Box (Blue Window L->R, Green Crossing R->L)
    if (ctx->selecting) {
        float x0 = static_cast<float>(ctx->selStart.x);
        float y0 = static_cast<float>(ctx->selStart.y);
        float x1 = static_cast<float>(ctx->selEnd.x);
        float y1 = static_cast<float>(ctx->selEnd.y);
        bool isCrossing = (x1 < x0);

        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        if (isCrossing) glColor4f(0.15f, 0.78f, 0.35f, 0.22f);
        else            glColor4f(0.15f, 0.52f, 0.95f, 0.22f);

        glBegin(GL_QUADS);
        glVertex2f(x0, y0); glVertex2f(x1, y0);
        glVertex2f(x1, y1); glVertex2f(x0, y1);
        glEnd();
        glDisable(GL_BLEND);

        if (isCrossing) {
            glEnable(GL_LINE_STIPPLE);
            glLineStipple(2, 0xAAAA);
            glColor3f(0.25f, 0.90f, 0.45f);
        } else {
            glColor3f(0.30f, 0.68f, 1.0f);
        }
        glLineWidth(1.5f);
        glBegin(GL_LINE_LOOP);
        glVertex2f(x0, y0); glVertex2f(x1, y0);
        glVertex2f(x1, y1); glVertex2f(x0, y1);
        glEnd();
        if (isCrossing) glDisable(GL_LINE_STIPPLE);
    }

    glPopMatrix();
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);

    SwapBuffers(ctx->hdc);
}

static void UpdateCursorAndSnap(GsViewContext* ctx, int mx, int my) {
    if (!ctx) return;
    int w = std::max(1, ctx->width);
    int h = std::max(1, ctx->height);

    float yaw = ctx->yawDeg * kPi / 180.0f;
    float pitch = ctx->pitchDeg * kPi / 180.0f;
    float cp = std::cos(pitch);
    Vec3 camOffset(
        ctx->distance * cp * std::cos(yaw),
        ctx->distance * cp * std::sin(yaw),
        ctx->distance * std::sin(pitch)
    );
    Vec3 eye = ctx->target + camOffset;
    Vec3 f = (ctx->target - eye).normalized();
    Vec3 r = f.cross(Vec3(0, 0, 1)).normalized();
    Vec3 u = r.cross(f);

    float aspect = static_cast<float>(w) / static_cast<float>(h);
    float tanHalfFov = std::tan(20.0f * kPi / 180.0f);
    float ndcX = (2.0f * mx / w) - 1.0f;
    float ndcY = 1.0f - (2.0f * my / h);
    Vec3 rayDir = (f + r * (ndcX * aspect * tanHalfFov) + u * (ndcY * tanHalfFov)).normalized();

    if (std::abs(rayDir.z) > 1e-5f) {
        float t = -eye.z / rayDir.z;
        if (t > 0.0f) ctx->cursorWorld = eye + rayDir * t;
    }

    // Project scene edge endpoints & midpoints for OSNAP (18px aperture)
    ctx->snapType = 0;
    float bestDistSq = 18.0f * 18.0f;
    auto projectPt = [&](const Vec3& p, int& sx, int& sy) -> bool {
        Vec3 v = p - eye;
        float zCam = v.dot(f);
        if (zCam <= 0.5f) return false;
        float xCam = v.dot(r);
        float yCam = v.dot(u);
        float nx = xCam / (zCam * aspect * tanHalfFov);
        float ny = yCam / (zCam * tanHalfFov);
        sx = static_cast<int>((nx + 1.0f) * 0.5f * w);
        sy = static_cast<int>((1.0f - ny) * 0.5f * h);
        return true;
    };

    for (const auto& obj : ctx->objects) {
        const auto& lvl = obj.lods[0];
        for (const auto& e : lvl.edges) {
            if (e.v0 < 0 || e.v1 < 0 ||
                e.v0 >= static_cast<int>(lvl.vertices.size()) ||
                e.v1 >= static_cast<int>(lvl.vertices.size())) continue;
            Vec3 p0 = lvl.vertices[e.v0] + obj.offset;
            Vec3 p1 = lvl.vertices[e.v1] + obj.offset;
            Vec3 mid = (p0 + p1) * 0.5f;

            int sx, sy;
            if (projectPt(p0, sx, sy)) {
                float d2 = static_cast<float>((sx - mx) * (sx - mx) + (sy - my) * (sy - my));
                if (d2 < bestDistSq) { bestDistSq = d2; ctx->snapType = 1; ctx->snapWorld = p0; ctx->snapScreen = {sx, sy}; }
            }
            if (projectPt(p1, sx, sy)) {
                float d2 = static_cast<float>((sx - mx) * (sx - mx) + (sy - my) * (sy - my));
                if (d2 < bestDistSq) { bestDistSq = d2; ctx->snapType = 1; ctx->snapWorld = p1; ctx->snapScreen = {sx, sy}; }
            }
            if (projectPt(mid, sx, sy)) {
                float d2 = static_cast<float>((sx - mx) * (sx - mx) + (sy - my) * (sy - my));
                if (d2 < bestDistSq) { bestDistSq = d2; ctx->snapType = 2; ctx->snapWorld = mid; ctx->snapScreen = {sx, sy}; }
            }
        }
    }
    if (ctx->snapType != 0) ctx->cursorWorld = ctx->snapWorld;
}

static bool RayIntersectAabb(const Vec3& orig, const Vec3& dir, const Vec3& bmin, const Vec3& bmax, float& tOut) {
    float tmin = -1e30f, tmax = 1e30f;
    float o[3] = {orig.x, orig.y, orig.z};
    float d[3] = {dir.x, dir.y, dir.z};
    float mn[3] = {bmin.x, bmin.y, bmin.z};
    float mx[3] = {bmax.x, bmax.y, bmax.z};
    for (int i = 0; i < 3; ++i) {
        if (std::abs(d[i]) < 1e-7f) {
            if (o[i] < mn[i] || o[i] > mx[i]) return false;
        } else {
            float inv = 1.0f / d[i];
            float t1 = (mn[i] - o[i]) * inv;
            float t2 = (mx[i] - o[i]) * inv;
            if (t1 > t2) std::swap(t1, t2);
            tmin = std::max(tmin, t1);
            tmax = std::min(tmax, t2);
            if (tmin > tmax) return false;
        }
    }
    if (tmax < 0.0f) return false;
    tOut = tmin >= 0.0f ? tmin : tmax;
    return true;
}

static int32_t PickObjectAt(GsViewContext* ctx, int mx, int my, bool multiSelect) {
    if (!ctx) return -1;
    int w = std::max(1, ctx->width);
    int h = std::max(1, ctx->height);

    float yaw = ctx->yawDeg * kPi / 180.0f;
    float pitch = ctx->pitchDeg * kPi / 180.0f;
    float cp = std::cos(pitch);
    Vec3 eye = ctx->target + Vec3(ctx->distance * cp * std::cos(yaw), ctx->distance * cp * std::sin(yaw), ctx->distance * std::sin(pitch));
    Vec3 f = (ctx->target - eye).normalized();
    Vec3 r = f.cross(Vec3(0, 0, 1)).normalized();
    Vec3 u = r.cross(f);

    float aspect = static_cast<float>(w) / static_cast<float>(h);
    float tanHalfFov = std::tan(20.0f * kPi / 180.0f);
    float ndcX = (2.0f * mx / w) - 1.0f;
    float ndcY = 1.0f - (2.0f * my / h);
    Vec3 rayDir = (f + r * (ndcX * aspect * tanHalfFov) + u * (ndcY * tanHalfFov)).normalized();

    int32_t bestIdx = -1;
    float bestT = 1e30f;
    for (int32_t i = 0; i < static_cast<int32_t>(ctx->objects.size()); ++i) {
        const auto& o = ctx->objects[i];
        float tHit = 0.0f;
        Vec3 pad(1.5f, 1.5f, 1.5f);
        if (RayIntersectAabb(eye, rayDir, o.boundsMin - pad, o.boundsMax + pad, tHit)) {
            if (tHit < bestT) {
                bestT = tHit;
                bestIdx = i;
            }
        }
    }

    if (!multiSelect) {
        for (auto& o : ctx->objects) o.selected = false;
    }
    if (bestIdx >= 0) {
        ctx->objects[bestIdx].selected = true;
    }
    RenderContext(ctx);
    return bestIdx;
}

static LRESULT CALLBACK GsViewWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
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
                ctx->width = LOWORD(lParam);
                ctx->height = HIWORD(lParam);
                RenderContext(ctx);
            }
            return 0;
        case WM_LBUTTONDOWN:
            if (ctx) {
                SetFocus(hwnd);
                SetCapture(hwnd);
                ctx->pressMouse.x = static_cast<short>(LOWORD(lParam));
                ctx->pressMouse.y = static_cast<short>(HIWORD(lParam));
                ctx->lastMouse = ctx->pressMouse;
                ctx->movedDuringPress = false;
                if (ctx->selectionMode || (wParam & MK_SHIFT)) {
                    ctx->selecting = true;
                    ctx->selStart = ctx->lastMouse;
                    ctx->selEnd = ctx->lastMouse;
                } else {
                    ctx->orbiting = true;
                }
            }
            return 0;
        case WM_MBUTTONDOWN:
            if (ctx) {
                SetFocus(hwnd);
                SetCapture(hwnd);
                ctx->panning = true;
                ctx->lastMouse.x = static_cast<short>(LOWORD(lParam));
                ctx->lastMouse.y = static_cast<short>(HIWORD(lParam));
            }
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
                if (ctx->selecting) {
                    ctx->selEnd.x = mx;
                    ctx->selEnd.y = my;
                } else if (ctx->orbiting) {
                    ctx->yawDeg -= dx * 0.45f;
                    ctx->pitchDeg = std::max(-89.0f, std::min(89.0f, ctx->pitchDeg + dy * 0.45f));
                } else if (ctx->panning) {
                    float scale = ctx->distance * 0.0015f;
                    float yaw = ctx->yawDeg * kPi / 180.0f;
                    Vec3 right(-std::sin(yaw), std::cos(yaw), 0.0f);
                    ctx->target = ctx->target - right * (dx * scale);
                    ctx->target.z += dy * scale;
                }
                UpdateCursorAndSnap(ctx, mx, my);
                RenderContext(ctx);
            }
            return 0;
        case WM_MOUSELEAVE:
            if (ctx) {
                ctx->mouseInside = false;
                ctx->snapType = 0;
                RenderContext(ctx);
            }
            return 0;
        case WM_LBUTTONUP:
            if (ctx && (ctx->orbiting || ctx->selecting)) {
                bool wasClick = !ctx->movedDuringPress;
                ctx->orbiting = false;
                ctx->selecting = false;
                ReleaseCapture();
                if (wasClick) {
                    PickObjectAt(ctx, static_cast<short>(LOWORD(lParam)), static_cast<short>(HIWORD(lParam)), (wParam & MK_CONTROL) != 0);
                } else {
                    RenderContext(ctx);
                }
            }
            return 0;
        case WM_MBUTTONUP:
            if (ctx && ctx->panning) {
                ctx->panning = false;
                ReleaseCapture();
            }
            return 0;
        case WM_MOUSEWHEEL:
            if (ctx) {
                short delta = GET_WHEEL_DELTA_WPARAM(wParam);
                float factor = delta > 0 ? 0.88f : 1.136f;
                ctx->distance = std::max(5.0f, std::min(20000.0f, ctx->distance * factor));
                RenderContext(ctx);
            }
            return 0;
    }
    return DefWindowProcW(hwnd, msg, wParam, lParam);
}

static void RegisterGsViewClass() {
    static bool registered = false;
    if (registered) return;
    WNDCLASSEXW wc{};
    wc.cbSize = sizeof(wc);
    wc.style = CS_OWNDC | CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = GsViewWndProc;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hCursor = LoadCursorW(nullptr, reinterpret_cast<LPCWSTR>(IDC_ARROW));
    wc.lpszClassName = L"MyCAD_GsView_OpenGL";
    RegisterClassExW(&wc);
    registered = true;
}

static void RecomputeSceneBounds(GsViewContext* ctx) {
    if (!ctx || ctx->objects.empty()) return;
    ctx->sceneMin = ctx->objects[0].boundsMin;
    ctx->sceneMax = ctx->objects[0].boundsMax;
    for (const auto& o : ctx->objects) {
        ctx->sceneMin.x = std::min(ctx->sceneMin.x, o.boundsMin.x);
        ctx->sceneMin.y = std::min(ctx->sceneMin.y, o.boundsMin.y);
        ctx->sceneMin.z = std::min(ctx->sceneMin.z, o.boundsMin.z);
        ctx->sceneMax.x = std::max(ctx->sceneMax.x, o.boundsMax.x);
        ctx->sceneMax.y = std::max(ctx->sceneMax.y, o.boundsMax.y);
        ctx->sceneMax.z = std::max(ctx->sceneMax.z, o.boundsMax.z);
    }
}

} // namespace

extern "C" {

CAD_API void* gs_view_create(void* parent_hwnd, int32_t width, int32_t height) {
    RegisterGsViewClass();
    auto* ctx = new GsViewContext();
    ctx->width = std::max(1, width);
    ctx->height = std::max(1, height);

    DWORD style = parent_hwnd
        ? (WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS | WS_CLIPCHILDREN)
        : WS_OVERLAPPEDWINDOW;

    ctx->hwnd = CreateWindowExW(
        0,
        L"MyCAD_GsView_OpenGL",
        L"",
        style,
        0, 0, ctx->width, ctx->height,
        reinterpret_cast<HWND>(parent_hwnd),
        nullptr,
        GetModuleHandleW(nullptr),
        nullptr);

    if (!ctx->hwnd) {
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
    SetPixelFormat(ctx->hdc, fmt, &pfd);
    ctx->hglrc = wglCreateContext(ctx->hdc);
    RenderContext(ctx);
    return ctx;
}

CAD_API void gs_view_destroy(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    if (ctx->hglrc) {
        wglMakeCurrent(nullptr, nullptr);
        wglDeleteContext(ctx->hglrc);
    }
    if (ctx->hdc && ctx->hwnd) ReleaseDC(ctx->hwnd, ctx->hdc);
    if (ctx->hwnd) DestroyWindow(ctx->hwnd);
    delete ctx;
}

CAD_API void* gs_view_get_hwnd(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    return ctx ? ctx->hwnd : nullptr;
}

CAD_API void gs_view_resize(void* raw, int32_t width, int32_t height) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx || !ctx->hwnd) return;
    ctx->width = std::max(1, width);
    ctx->height = std::max(1, height);
    SetWindowPos(ctx->hwnd, nullptr, 0, 0, ctx->width, ctx->height, SWP_NOZORDER | SWP_NOMOVE);
    RenderContext(ctx);
}

CAD_API void gs_view_clear(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->objects.clear();
    ctx->lodCounts[0] = ctx->lodCounts[1] = ctx->lodCounts[2] = ctx->lodCounts[3] = 0;
    RenderContext(ctx);
}

CAD_API void gs_view_set_mesh(
    void* raw,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count)
{
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->objects.clear();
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
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx || !vertices || vert_count <= 0) return;

    GsSceneObject obj;
    obj.offset = Vec3(ox, oy, oz);
    obj.lods[0].vertices.assign(vertices, vertices + vert_count);
    if (normals) obj.lods[0].normals.assign(normals, normals + vert_count);
    if (triangles && tri_count > 0) obj.lods[0].triangles.assign(triangles, triangles + tri_count);
    if (edges && edge_count > 0) obj.lods[0].edges.assign(edges, edges + edge_count);

    Vec3 lmin = obj.lods[0].vertices[0];
    Vec3 lmax = obj.lods[0].vertices[0];
    for (const auto& v : obj.lods[0].vertices) {
        lmin.x = std::min(lmin.x, v.x); lmin.y = std::min(lmin.y, v.y); lmin.z = std::min(lmin.z, v.z);
        lmax.x = std::max(lmax.x, v.x); lmax.y = std::max(lmax.y, v.y); lmax.z = std::max(lmax.z, v.z);
    }
    obj.boundsMin = lmin + obj.offset;
    obj.boundsMax = lmax + obj.offset;
    obj.center = (obj.boundsMin + obj.boundsMax) * 0.5f;
    obj.radius = std::max(1.0f, (lmax - lmin).length() * 0.5f);

    // Build LOD 1, LOD 2 via C++ MyCAD::LODCore::ClusterMesh, and LOD 3 via 12-tri bounding proxy
    if (tri_count > 12) {
        float diag = std::max(1.0f, (lmax - lmin).length());
        MyCAD::LODCore::ClusterMesh(
            obj.lods[0].vertices.data(), vert_count,
            obj.lods[0].triangles.data(), tri_count,
            diag * 0.08f,
            obj.lods[1].vertices, obj.lods[1].normals, obj.lods[1].triangles, obj.lods[1].edges);
        MyCAD::LODCore::ClusterMesh(
            obj.lods[0].vertices.data(), vert_count,
            obj.lods[0].triangles.data(), tri_count,
            diag * 0.18f,
            obj.lods[2].vertices, obj.lods[2].normals, obj.lods[2].triangles, obj.lods[2].edges);
    } else {
        obj.lods[1] = obj.lods[0];
        obj.lods[2] = obj.lods[0];
    }
    obj.lods[3] = BuildBoundingProxy(lmin, lmax);

    ctx->objects.push_back(std::move(obj));
    RecomputeSceneBounds(ctx);
    gs_view_zoom_extents(ctx);
}

CAD_API void gs_view_set_visual_style(void* raw, int32_t style) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->visualStyle = style;
    RenderContext(ctx);
}

CAD_API int32_t gs_view_get_visual_style(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    return ctx ? ctx->visualStyle : 5;
}

CAD_API void gs_view_set_selection_mode(void* raw, int32_t enabled) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->selectionMode = (enabled != 0);
}

CAD_API int32_t gs_view_get_selected_index(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return -1;
    for (int32_t i = 0; i < static_cast<int32_t>(ctx->objects.size()); ++i) {
        if (ctx->objects[i].selected) return i;
    }
    return -1;
}

CAD_API void gs_view_set_selected_index(void* raw, int32_t index) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    for (int32_t i = 0; i < static_cast<int32_t>(ctx->objects.size()); ++i) {
        ctx->objects[i].selected = (i == index);
    }
    RenderContext(ctx);
}

CAD_API int32_t gs_view_pick_at(void* raw, int32_t screen_x, int32_t screen_y) {
    return PickObjectAt(reinterpret_cast<GsViewContext*>(raw), screen_x, screen_y, false);
}

CAD_API void gs_view_set_auto_lod(void* raw, int32_t enabled) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->autoLod = (enabled != 0);
    RenderContext(ctx);
}

CAD_API void gs_view_set_lod_debug_colors(void* raw, int32_t enabled) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->lodDebugColors = (enabled != 0);
    RenderContext(ctx);
}

CAD_API void gs_view_get_lod_stats(void* raw, int32_t* out_lod0, int32_t* out_lod1, int32_t* out_lod2, int32_t* out_lod3) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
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
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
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

CAD_API void gs_view_set_camera(void* raw, float yaw_deg, float pitch_deg) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    ctx->yawDeg = yaw_deg;
    ctx->pitchDeg = std::max(-89.0f, std::min(89.0f, pitch_deg));
    RenderContext(ctx);
}

CAD_API void gs_view_get_camera(void* raw, float* out_yaw_deg, float* out_pitch_deg) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    if (out_yaw_deg) *out_yaw_deg = ctx->yawDeg;
    if (out_pitch_deg) *out_pitch_deg = ctx->pitchDeg;
}

CAD_API void gs_view_set_view_preset(void* raw, int32_t preset) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    switch (preset) {
        case 1: ctx->yawDeg = -90.0f; ctx->pitchDeg = 89.0f; break;
        case 2: ctx->yawDeg = -90.0f; ctx->pitchDeg = 0.0f; break;
        case 3: ctx->yawDeg = 0.0f;   ctx->pitchDeg = 0.0f; break;
        case 4: ctx->yawDeg = 90.0f;  ctx->pitchDeg = 0.0f; break;
        case 5: ctx->yawDeg = 180.0f; ctx->pitchDeg = 0.0f; break;
        case 6: ctx->yawDeg = -90.0f; ctx->pitchDeg = -89.0f; break;
        default: ctx->yawDeg = 45.0f; ctx->pitchDeg = 35.264f; break;
    }
    RenderContext(ctx);
}

CAD_API void gs_view_zoom_extents(void* raw) {
    auto* ctx = reinterpret_cast<GsViewContext*>(raw);
    if (!ctx) return;
    if (!ctx->objects.empty()) {
        ctx->target = (ctx->sceneMin + ctx->sceneMax) * 0.5f;
        float diag = (ctx->sceneMax - ctx->sceneMin).length();
        ctx->distance = std::max(25.0f, diag * 1.6f);
    } else {
        ctx->target = Vec3(0.0f, 0.0f, 0.0f);
        ctx->distance = 220.0f;
    }
    RenderContext(ctx);
}

CAD_API void gs_view_render(void* raw) {
    RenderContext(reinterpret_cast<GsViewContext*>(raw));
}

} // extern "C"
