// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <vector>

namespace MyCAD {

class GeometryCore {
public:
    static void GenerateBox(float dx, float dy, float dz,
                           std::vector<Vec3>& out_vertices,
                           std::vector<Vec3>& out_normals,
                           std::vector<TriIndices>& out_triangles,
                           std::vector<EdgeIndices>& out_edges,
                           AABB& out_aabb);

    static void GenerateCylinder(float radius, float height, int segments,
                                std::vector<Vec3>& out_vertices,
                                std::vector<Vec3>& out_normals,
                                std::vector<TriIndices>& out_triangles,
                                std::vector<EdgeIndices>& out_edges,
                                AABB& out_aabb);

    static void GenerateSphere(float radius, int rings, int sectors,
                              std::vector<Vec3>& out_vertices,
                              std::vector<Vec3>& out_normals,
                              std::vector<TriIndices>& out_triangles,
                              std::vector<EdgeIndices>& out_edges,
                              AABB& out_aabb);

    static void CalculateNormals(const Vec3* vertices, int vertex_count,
                                 const TriIndices* triangles, int triangle_count,
                                 Vec3* out_normals);

    static void ExtractSharpEdges(const Vec3* vertices, int vertex_count,
                                 const TriIndices* triangles, int triangle_count,
                                 float feature_angle_deg,
                                 std::vector<EdgeIndices>& out_edges);

    static AABB ComputeAABB(const Vec3* vertices, int vertex_count, const Vec3& position);
};

} // namespace MyCAD
