// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"

namespace MyCAD {

class CommandCore {
public:
    static void BatchTranslate(Vec3* vertices, int vertex_count, float dx, float dy, float dz);

    static void BatchRotateAroundAxis(Vec3* vertices, int vertex_count,
                                      const Vec3& pivot, const Vec3& axis, float angle_rad);

    static void BatchScale(Vec3* vertices, int vertex_count,
                           const Vec3& pivot, float sx, float sy, float sz);

    static void BatchTransform4x4(Vec3* vertices, int vertex_count, const float* mat4x4_col_major);
};

} // namespace MyCAD
