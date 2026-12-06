// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <string>
#include <vector>
#include <memory>
#include <cmath>
#include <algorithm>
#include <utility>
#include <cstdint>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

namespace MyCAD {

struct Vec4 {
    float r, g, b, a;
    Vec4() : r(1.0f), g(1.0f), b(1.0f), a(1.0f) {}
    Vec4(float _r, float _g, float _b, float _a = 1.0f) : r(_r), g(_g), b(_b), a(_a) {}
};

struct CppMeshData {
    std::vector<float> vertices;    // Flattened (N * 3): [x0, y0, z0, x1, y1, z1, ...]
    std::vector<float> normals;     // Flattened (N * 3): [nx0, ny0, nz0, ...]
    std::vector<int32_t> triangles; // Flattened (M * 3): [i0, i1, i2, ...]
    std::vector<float> edges;       // Flattened (K * 6): [p0.x, p0.y, p0.z, p1.x, p1.y, p1.z, ...]

    size_t num_vertices() const { return vertices.size() / 3; }
    size_t num_triangles() const { return triangles.size() / 3; }
    size_t num_edges() const { return edges.size() / 6; }
};

} // namespace MyCAD
