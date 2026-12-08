#include "../../../include/commands/Rotate/RotateTransformBuilder.h"
#include <cmath>

namespace MyCAD { namespace Commands {

void RotateTransformBuilder::RotateVerticesXY(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y,
    float base_x, float base_y,
    double angle_deg)
{
    if (!vertices || float_count < 3) return;
    constexpr double kPi = 3.14159265358979323846;
    double rad = angle_deg * kPi / 180.0;
    float cos_a = static_cast<float>(std::cos(rad));
    float sin_a = static_cast<float>(std::sin(rad));

    for (int32_t i = 0; i + 2 < float_count; i += 3) {
        float wx = vertices[i] + offset_x - base_x;
        float wy = vertices[i + 1] + offset_y - base_y;
        vertices[i]     = base_x + (wx * cos_a - wy * sin_a) - offset_x;
        vertices[i + 1] = base_y + (wx * sin_a + wy * cos_a) - offset_y;
    }
}

}} // namespace MyCAD::Commands
