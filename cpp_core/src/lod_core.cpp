// -*- coding: utf-8 -*-
#include "lod_core.h"
#include "geometry_core.h"
#include <unordered_map>
#include <cmath>
#include <algorithm>

namespace MyCAD {

void LODCore::ClusterMesh(const Vec3* in_vertices, int in_vert_count,
                          const TriIndices* in_triangles, int in_tri_count,
                          float grid_size,
                          std::vector<Vec3>& out_vertices,
                          std::vector<Vec3>& out_normals,
                          std::vector<TriIndices>& out_triangles,
                          std::vector<EdgeIndices>& out_edges) {
    out_vertices.clear();
    out_normals.clear();
    out_triangles.clear();
    out_edges.clear();

    if (!in_vertices || !in_triangles || in_vert_count < 4 || in_tri_count < 2 || grid_size <= 1e-6f) {
        if (in_vertices && in_vert_count > 0) {
            out_vertices.assign(in_vertices, in_vertices + in_vert_count);
            out_normals.resize(in_vert_count);
            GeometryCore::CalculateNormals(in_vertices, in_vert_count, in_triangles, in_tri_count, out_normals.data());
        }
        if (in_triangles && in_tri_count > 0) {
            out_triangles.assign(in_triangles, in_triangles + in_tri_count);
        }
        return;
    }

    // 1. Compute bounding box
    Vec3 bmin = in_vertices[0];
    Vec3 bmax = in_vertices[0];
    for (int i = 1; i < in_vert_count; ++i) {
        const Vec3& v = in_vertices[i];
        if (v.x < bmin.x) bmin.x = v.x;
        if (v.y < bmin.y) bmin.y = v.y;
        if (v.z < bmin.z) bmin.z = v.z;
        if (v.x > bmax.x) bmax.x = v.x;
        if (v.y > bmax.y) bmax.y = v.y;
        if (v.z > bmax.z) bmax.z = v.z;
    }

    // 2. Hash map for voxel clustering
    struct ClusterAccum {
        Vec3 pos_sum;
        Vec3 norm_sum;
        int count;
        int32_t new_index;
    };

    std::unordered_map<uint64_t, ClusterAccum> cell_map;
    std::vector<int32_t> remap(in_vert_count, -1);

    // Initial normal calculation for accurate normal averaging
    std::vector<Vec3> temp_normals(in_vert_count);
    GeometryCore::CalculateNormals(in_vertices, in_vert_count, in_triangles, in_tri_count, temp_normals.data());

    float inv_grid = 1.0f / grid_size;
    int32_t next_cluster_idx = 0;

    for (int i = 0; i < in_vert_count; ++i) {
        const Vec3& v = in_vertices[i];
        int64_t cx = (int64_t)std::floor((v.x - bmin.x) * inv_grid);
        int64_t cy = (int64_t)std::floor((v.y - bmin.y) * inv_grid);
        int64_t cz = (int64_t)std::floor((v.z - bmin.z) * inv_grid);

        uint64_t key = (uint64_t)(cx & 0x1FFFFF) |
                       ((uint64_t)(cy & 0x1FFFFF) << 21) |
                       ((uint64_t)(cz & 0x1FFFFF) << 42);

        auto it = cell_map.find(key);
        if (it == cell_map.end()) {
            ClusterAccum accum;
            accum.pos_sum = v;
            accum.norm_sum = temp_normals[i];
            accum.count = 1;
            accum.new_index = next_cluster_idx++;
            cell_map[key] = accum;
            remap[i] = accum.new_index;
        } else {
            it->second.pos_sum += v;
            it->second.norm_sum += temp_normals[i];
            it->second.count++;
            remap[i] = it->second.new_index;
        }
    }

    out_vertices.resize(next_cluster_idx);
    out_normals.resize(next_cluster_idx);

    for (const auto& pair : cell_map) {
        const ClusterAccum& c = pair.second;
        float inv_c = 1.0f / (float)c.count;
        out_vertices[c.new_index] = c.pos_sum * inv_c;
        out_normals[c.new_index] = c.norm_sum.normalized();
    }

    // 3. Remap triangles & filter degenerate ones
    out_triangles.reserve(in_tri_count);
    for (int t = 0; t < in_tri_count; ++t) {
        int32_t i0 = in_triangles[t].v0;
        int32_t i1 = in_triangles[t].v1;
        int32_t i2 = in_triangles[t].v2;

        if (i0 < 0 || i0 >= in_vert_count || i1 < 0 || i1 >= in_vert_count || i2 < 0 || i2 >= in_vert_count) {
            continue;
        }

        int32_t r0 = remap[i0];
        int32_t r1 = remap[i1];
        int32_t r2 = remap[i2];

        if (r0 != r1 && r1 != r2 && r2 != r0) {
            out_triangles.push_back({ r0, r1, r2 });
        }
    }

    // 4. Extract wireframe edges
    if (!out_triangles.empty() && !out_vertices.empty()) {
        GeometryCore::ExtractSharpEdges(out_vertices.data(), (int)out_vertices.size(),
                                       out_triangles.data(), (int)out_triangles.size(),
                                       30.0f, out_edges);
    }
}

} // namespace MyCAD
