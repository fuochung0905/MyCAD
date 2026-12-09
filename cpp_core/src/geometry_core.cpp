// -*- coding: utf-8 -*-
#include "geometry_core.h"
#include <cmath>
#include <algorithm>
#include <map>

namespace MyCAD {

static const float PI = 3.14159265358979323846f;

void GeometryCore::GenerateBox(float dx, float dy, float dz,
                               std::vector<Vec3>& out_vertices,
                               std::vector<Vec3>& out_normals,
                               std::vector<TriIndices>& out_triangles,
                               std::vector<EdgeIndices>& out_edges,
                               AABB& out_aabb) {
    float x0 = -dx * 0.5f, x1 = dx * 0.5f;
    float y0 = -dy * 0.5f, y1 = dy * 0.5f;
    float z0 = -dz * 0.5f, z1 = dz * 0.5f;

    out_vertices.clear();
    out_normals.clear();
    out_triangles.clear();
    out_edges.clear();

    out_vertices.reserve(24);
    out_normals.reserve(24);
    out_triangles.reserve(12);

    struct QuadFace {
        Vec3 pts[4];
        Vec3 norm;
    };

    QuadFace faces[6] = {
        // Front (+Z)
        { { Vec3(x0, y0, z1), Vec3(x1, y0, z1), Vec3(x1, y1, z1), Vec3(x0, y1, z1) }, Vec3(0, 0, 1) },
        // Back (-Z)
        { { Vec3(x1, y0, z0), Vec3(x0, y0, z0), Vec3(x0, y1, z0), Vec3(x1, y1, z0) }, Vec3(0, 0, -1) },
        // Top (+Y)
        { { Vec3(x0, y1, z0), Vec3(x0, y1, z1), Vec3(x1, y1, z1), Vec3(x1, y1, z0) }, Vec3(0, 1, 0) },
        // Bottom (-Y)
        { { Vec3(x0, y0, z1), Vec3(x0, y0, z0), Vec3(x1, y0, z0), Vec3(x1, y0, z1) }, Vec3(0, -1, 0) },
        // Right (+X)
        { { Vec3(x1, y0, z1), Vec3(x1, y0, z0), Vec3(x1, y1, z0), Vec3(x1, y1, z1) }, Vec3(1, 0, 0) },
        // Left (-X)
        { { Vec3(x0, y0, z0), Vec3(x0, y0, z1), Vec3(x0, y1, z1), Vec3(x0, y1, z0) }, Vec3(-1, 0, 0) }
    };

    int32_t vert_offset = 0;
    for (int f = 0; f < 6; ++f) {
        for (int p = 0; p < 4; ++p) {
            out_vertices.push_back(faces[f].pts[p]);
            out_normals.push_back(faces[f].norm);
        }
        out_triangles.push_back({ vert_offset, vert_offset + 1, vert_offset + 2 });
        out_triangles.push_back({ vert_offset, vert_offset + 2, vert_offset + 3 });
        vert_offset += 4;
    }

    // 12 boundary edges indexing into faces[0] (+Z: 0..3) and faces[1] (-Z: 4..7)
    // faces[0]: 0=(x0,y0,z1), 1=(x1,y0,z1), 2=(x1,y1,z1), 3=(x0,y1,z1)
    // faces[1]: 4=(x1,y0,z0), 5=(x0,y0,z0), 6=(x0,y1,z0), 7=(x1,y1,z0)
    out_edges.reserve(12);
    int edge_pairs[12][2] = {
        {0,1}, {1,2}, {2,3}, {3,0}, // top (+Z)
        {4,5}, {5,6}, {6,7}, {7,4}, // bottom (-Z)
        {0,5}, {1,4}, {2,7}, {3,6}  // verticals
    };
    for (int i = 0; i < 12; ++i) {
        out_edges.push_back({ edge_pairs[i][0], edge_pairs[i][1] });
    }

    out_aabb = ComputeAABB(out_vertices.data(), (int)out_vertices.size(), Vec3(0, 0, 0));
}

void GeometryCore::GenerateCylinder(float radius, float height, int segments,
                                    std::vector<Vec3>& out_vertices,
                                    std::vector<Vec3>& out_normals,
                                    std::vector<TriIndices>& out_triangles,
                                    std::vector<EdgeIndices>& out_edges,
                                    AABB& out_aabb) {
    if (segments < 3) segments = 36;
    float y0 = -height * 0.5f;
    float y1 = height * 0.5f;

    out_vertices.clear();
    out_normals.clear();
    out_triangles.clear();
    out_edges.clear();

    std::vector<float> angles(segments);
    for (int i = 0; i < segments; ++i) {
        angles[i] = 2.0f * PI * (float)i / (float)segments;
    }

    std::vector<Vec3> top_rim(segments);
    std::vector<Vec3> bot_rim(segments);
    for (int i = 0; i < segments; ++i) {
        float nx = std::cos(angles[i]);
        float nz = std::sin(angles[i]);
        top_rim[i] = Vec3(radius * nx, y1, radius * nz);
        bot_rim[i] = Vec3(radius * nx, y0, radius * nz);
    }

    // Side Quads
    for (int i = 0; i < segments; ++i) {
        int next_i = (i + 1) % segments;
        float a0 = angles[i];
        float a1 = angles[next_i];
        float n0x = std::cos(a0), n0z = std::sin(a0);
        float n1x = std::cos(a1), n1z = std::sin(a1);

        Vec3 p0(radius * n0x, y0, radius * n0z);
        Vec3 p1(radius * n1x, y0, radius * n1z);
        Vec3 p2(radius * n1x, y1, radius * n1z);
        Vec3 p3(radius * n0x, y1, radius * n0z);

        int32_t idx = (int32_t)out_vertices.size();
        out_vertices.push_back(p0);
        out_vertices.push_back(p1);
        out_vertices.push_back(p2);
        out_vertices.push_back(p3);

        out_normals.push_back(Vec3(n0x, 0.0f, n0z));
        out_normals.push_back(Vec3(n1x, 0.0f, n1z));
        out_normals.push_back(Vec3(n1x, 0.0f, n1z));
        out_normals.push_back(Vec3(n0x, 0.0f, n0z));

        out_triangles.push_back({ idx, idx + 1, idx + 2 });
        out_triangles.push_back({ idx, idx + 2, idx + 3 });
    }

    // Top Cap (+Y)
    int32_t top_center_idx = (int32_t)out_vertices.size();
    out_vertices.push_back(Vec3(0.0f, y1, 0.0f));
    out_normals.push_back(Vec3(0.0f, 1.0f, 0.0f));

    int32_t cap_top_idx = (int32_t)out_vertices.size();
    for (int i = 0; i < segments; ++i) {
        out_vertices.push_back(top_rim[i]);
        out_normals.push_back(Vec3(0.0f, 1.0f, 0.0f));
    }
    for (int i = 0; i < segments; ++i) {
        out_triangles.push_back({ top_center_idx, cap_top_idx + i, cap_top_idx + ((i + 1) % segments) });
    }

    // Bottom Cap (-Y)
    int32_t bot_center_idx = (int32_t)out_vertices.size();
    out_vertices.push_back(Vec3(0.0f, y0, 0.0f));
    out_normals.push_back(Vec3(0.0f, -1.0f, 0.0f));

    int32_t cap_bot_idx = (int32_t)out_vertices.size();
    for (int i = 0; i < segments; ++i) {
        out_vertices.push_back(bot_rim[i]);
        out_normals.push_back(Vec3(0.0f, -1.0f, 0.0f));
    }
    for (int i = 0; i < segments; ++i) {
        out_triangles.push_back({ bot_center_idx, cap_bot_idx + ((i + 1) % segments), cap_bot_idx + i });
    }

    // Edges
    for (int i = 0; i < segments; ++i) {
        out_edges.push_back({ cap_top_idx + i, cap_top_idx + ((i + 1) % segments) });
        out_edges.push_back({ cap_bot_idx + i, cap_bot_idx + ((i + 1) % segments) });
    }
    int quarter = segments / 4;
    for (int q = 0; q < 4; ++q) {
        int idx_pillar = q * quarter;
        out_edges.push_back({ cap_bot_idx + idx_pillar, cap_top_idx + idx_pillar });
    }

    out_aabb = ComputeAABB(out_vertices.data(), (int)out_vertices.size(), Vec3(0, 0, 0));
}

void GeometryCore::GenerateSphere(float radius, int rings, int sectors,
                                  std::vector<Vec3>& out_vertices,
                                  std::vector<Vec3>& out_normals,
                                  std::vector<TriIndices>& out_triangles,
                                  std::vector<EdgeIndices>& out_edges,
                                  AABB& out_aabb) {
    if (rings < 4) rings = 18;
    if (sectors < 4) sectors = 36;

    out_vertices.clear();
    out_normals.clear();
    out_triangles.clear();
    out_edges.clear();

    for (int i = 0; i <= rings; ++i) {
        float v = (float)i / (float)rings;
        float phi = v * PI;
        float sin_phi = std::sin(phi);
        float cos_phi = std::cos(phi);

        for (int j = 0; j <= sectors; ++j) {
            float u = (float)j / (float)sectors;
            float theta = u * 2.0f * PI;
            float sin_theta = std::sin(theta);
            float cos_theta = std::cos(theta);

            float nx = sin_phi * cos_theta;
            float ny = sin_phi * sin_theta;
            float nz = cos_phi;

            out_vertices.push_back(Vec3(radius * nx, radius * ny, radius * nz));
            out_normals.push_back(Vec3(nx, ny, nz));
        }
    }

    int stride = sectors + 1;
    for (int i = 0; i < rings; ++i) {
        for (int j = 0; j < sectors; ++j) {
            int32_t p1 = i * stride + j;
            int32_t p2 = p1 + stride;
            out_triangles.push_back({ p1, p2, p1 + 1 });
            out_triangles.push_back({ p1 + 1, p2, p2 + 1 });
        }
    }

    // Equator ring
    int eq_ring = rings / 2;
    for (int j = 0; j < sectors; ++j) {
        int32_t p1 = eq_ring * stride + j;
        int32_t p2 = eq_ring * stride + (j + 1);
        out_edges.push_back({ p1, p2 });
    }

    out_aabb = ComputeAABB(out_vertices.data(), (int)out_vertices.size(), Vec3(0, 0, 0));
}

void GeometryCore::CalculateNormals(const Vec3* vertices, int vertex_count,
                                    const TriIndices* triangles, int triangle_count,
                                    Vec3* out_normals) {
    if (!vertices || !triangles || !out_normals || vertex_count <= 0 || triangle_count <= 0) return;

    for (int i = 0; i < vertex_count; ++i) {
        out_normals[i] = Vec3(0.0f, 0.0f, 0.0f);
    }

    for (int t = 0; t < triangle_count; ++t) {
        int32_t i0 = triangles[t].v0;
        int32_t i1 = triangles[t].v1;
        int32_t i2 = triangles[t].v2;

        if (i0 < 0 || i0 >= vertex_count || i1 < 0 || i1 >= vertex_count || i2 < 0 || i2 >= vertex_count)
            continue;

        Vec3 e1 = vertices[i1] - vertices[i0];
        Vec3 e2 = vertices[i2] - vertices[i0];
        Vec3 fn = e1.cross(e2);

        out_normals[i0] += fn;
        out_normals[i1] += fn;
        out_normals[i2] += fn;
    }

    for (int i = 0; i < vertex_count; ++i) {
        out_normals[i] = out_normals[i].normalized();
    }
}

void GeometryCore::ExtractSharpEdges(const Vec3* vertices, int vertex_count,
                                     const TriIndices* triangles, int triangle_count,
                                     float feature_angle_deg,
                                     std::vector<EdgeIndices>& out_edges) {
    out_edges.clear();
    if (!vertices || !triangles || vertex_count <= 0 || triangle_count <= 0) return;

    // Edge key: pair(min(v0, v1), max(v0, v1)) -> list of triangle faces
    struct EdgeInfo {
        int tri[2];
        int count;
    };
    std::map<std::pair<int32_t, int32_t>, EdgeInfo> edge_map;

    std::vector<Vec3> face_normals(triangle_count);
    for (int t = 0; t < triangle_count; ++t) {
        int32_t i0 = triangles[t].v0;
        int32_t i1 = triangles[t].v1;
        int32_t i2 = triangles[t].v2;
        Vec3 e1 = vertices[i1] - vertices[i0];
        Vec3 e2 = vertices[i2] - vertices[i0];
        face_normals[t] = e1.cross(e2).normalized();

        int32_t pairs[3][2] = { {i0, i1}, {i1, i2}, {i2, i0} };
        for (int p = 0; p < 3; ++p) {
            int32_t va = std::min(pairs[p][0], pairs[p][1]);
            int32_t vb = std::max(pairs[p][0], pairs[p][1]);
            auto key = std::make_pair(va, vb);
            auto it = edge_map.find(key);
            if (it == edge_map.end()) {
                EdgeInfo info;
                info.tri[0] = t;
                info.tri[1] = -1;
                info.count = 1;
                edge_map[key] = info;
            } else {
                if (it->second.count < 2) {
                    it->second.tri[it->second.count] = t;
                }
                it->second.count++;
            }
        }
    }

    float cos_thresh = std::cos(feature_angle_deg * PI / 180.0f);
    for (const auto& pair : edge_map) {
        const EdgeInfo& info = pair.second;
        if (info.count == 1) {
            // Boundary edge
            out_edges.push_back({ pair.first.first, pair.first.second });
        } else if (info.count == 2) {
            float d = face_normals[info.tri[0]].dot(face_normals[info.tri[1]]);
            if (d < cos_thresh) {
                out_edges.push_back({ pair.first.first, pair.first.second });
            }
        }
    }
}

AABB GeometryCore::ComputeAABB(const Vec3* vertices, int vertex_count, const Vec3& position) {
    AABB aabb;
    if (!vertices || vertex_count <= 0) {
        aabb.min_pt = position;
        aabb.max_pt = position;
        aabb.center = position;
        aabb.size = Vec3(0, 0, 0);
        aabb.radius = 0.0f;
        return aabb;
    }

    Vec3 min_pt = vertices[0];
    Vec3 max_pt = vertices[0];

    for (int i = 1; i < vertex_count; ++i) {
        const Vec3& v = vertices[i];
        if (v.x < min_pt.x) min_pt.x = v.x;
        if (v.y < min_pt.y) min_pt.y = v.y;
        if (v.z < min_pt.z) min_pt.z = v.z;

        if (v.x > max_pt.x) max_pt.x = v.x;
        if (v.y > max_pt.y) max_pt.y = v.y;
        if (v.z > max_pt.z) max_pt.z = v.z;
    }

    aabb.min_pt = min_pt + position;
    aabb.max_pt = max_pt + position;
    aabb.size = aabb.max_pt - aabb.min_pt;
    aabb.center = (aabb.min_pt + aabb.max_pt) * 0.5f;
    aabb.radius = aabb.size.length() * 0.5f;

    return aabb;
}

} // namespace MyCAD
