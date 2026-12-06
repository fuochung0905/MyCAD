// -*- coding: utf-8 -*-
#include "command_core.h"
#include <cmath>

namespace MyCAD {

void CommandCore::BatchTranslate(Vec3* vertices, int vertex_count, float dx, float dy, float dz) {
    if (!vertices || vertex_count <= 0) return;
    Vec3 delta(dx, dy, dz);
    for (int i = 0; i < vertex_count; ++i) {
        vertices[i] += delta;
    }
}

void CommandCore::BatchRotateAroundAxis(Vec3* vertices, int vertex_count,
                                       const Vec3& pivot, const Vec3& axis, float angle_rad) {
    if (!vertices || vertex_count <= 0) return;

    Vec3 k = axis.normalized();
    float cos_a = std::cos(angle_rad);
    float sin_a = std::sin(angle_rad);

    // Rodrigues' rotation formula:
    // v_rot = v * cos_a + (k x v) * sin_a + k * (k . v) * (1 - cos_a)
    for (int i = 0; i < vertex_count; ++i) {
        Vec3 v = vertices[i] - pivot;
        Vec3 v_rot = v * cos_a + k.cross(v) * sin_a + k * (k.dot(v) * (1.0f - cos_a));
        vertices[i] = v_rot + pivot;
    }
}

void CommandCore::BatchScale(Vec3* vertices, int vertex_count,
                            const Vec3& pivot, float sx, float sy, float sz) {
    if (!vertices || vertex_count <= 0) return;
    for (int i = 0; i < vertex_count; ++i) {
        Vec3 v = vertices[i] - pivot;
        v.x *= sx;
        v.y *= sy;
        v.z *= sz;
        vertices[i] = v + pivot;
    }
}

void CommandCore::BatchTransform4x4(Vec3* vertices, int vertex_count, const float* mat4x4_col_major) {
    if (!vertices || vertex_count <= 0 || !mat4x4_col_major) return;

    // OpenGL column-major matrix:
    // m[0..3] = col 0, m[4..7] = col 1, m[8..11] = col 2, m[12..15] = col 3
    const float* m = mat4x4_col_major;
    for (int i = 0; i < vertex_count; ++i) {
        float x = vertices[i].x;
        float y = vertices[i].y;
        float z = vertices[i].z;

        float nx = m[0] * x + m[4] * y + m[8] * z + m[12];
        float ny = m[1] * x + m[5] * y + m[9] * z + m[13];
        float nz = m[2] * x + m[6] * y + m[10] * z + m[14];
        float nw = m[3] * x + m[7] * y + m[11] * z + m[15];

        if (std::abs(nw) > 1e-7f && std::abs(nw - 1.0f) > 1e-7f) {
            float inv_w = 1.0f / nw;
            nx *= inv_w;
            ny *= inv_w;
            nz *= inv_w;
        }

        vertices[i] = Vec3(nx, ny, nz);
    }
}

} // namespace MyCAD
