#pragma once
#include <cstdint>

namespace MyCAD { namespace Commands {

class MirrorTransformBuilder {
public:
    static bool MirrorVerticesXY(
        const float* src_vertices, float* dst_vertices, int32_t float_count,
        float offset_x, float offset_y,
        float p1_x, float p1_y, float p2_x, float p2_y);
};

}} // namespace MyCAD::Commands
