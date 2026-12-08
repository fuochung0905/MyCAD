#include "../../../include/commands/Mirror/MirrorTransformBuilder.h"

namespace MyCAD { namespace Commands {

bool MirrorTransformBuilder::MirrorVerticesXY(
    const float* src_vertices, float* dst_vertices, int32_t float_count,
    float offset_x, float offset_y,
    float p1_x, float p1_y, float p2_x, float p2_y)
{
    if (!src_vertices || !dst_vertices || float_count < 3) return false;
    float dx = p2_x - p1_x;
    float dy = p2_y - p1_y;
    float len_sq = dx * dx + dy * dy;
    if (len_sq < 1e-6f) return false;

    for (int32_t i = 0; i + 2 < float_count; i += 3) {
        float wx = src_vertices[i] + offset_x - p1_x;
        float wy = src_vertices[i + 1] + offset_y - p1_y;
        float dot = (wx * dx + wy * dy) / len_sq;
        float px = 2.0f * (p1_x + dot * dx) - (src_vertices[i] + offset_x);
        float py = 2.0f * (p1_y + dot * dy) - (src_vertices[i + 1] + offset_y);
        dst_vertices[i]     = px - offset_x;
        dst_vertices[i + 1] = py - offset_y;
        dst_vertices[i + 2] = src_vertices[i + 2];
    }
    return true;
}

}} // namespace MyCAD::Commands
