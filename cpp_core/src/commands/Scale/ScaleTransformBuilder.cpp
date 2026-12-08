#include "../../../include/commands/Scale/ScaleTransformBuilder.h"

namespace MyCAD { namespace Commands {

void ScaleTransformBuilder::ScaleVertices3D(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y, float offset_z,
    float base_x, float base_y, float base_z,
    float factor)
{
    if (!vertices || float_count < 3) return;
    for (int32_t i = 0; i + 2 < float_count; i += 3) {
        vertices[i]     = base_x + (vertices[i] + offset_x - base_x) * factor - offset_x;
        vertices[i + 1] = base_y + (vertices[i + 1] + offset_y - base_y) * factor - offset_y;
        vertices[i + 2] = base_z + (vertices[i + 2] + offset_z - base_z) * factor - offset_z;
    }
}

}} // namespace MyCAD::Commands
