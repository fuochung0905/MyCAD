#pragma once
#include <cstdint>

namespace MyCAD { namespace Commands {

class RotateTransformBuilder {
public:
    static void RotateVerticesXY(
        float* vertices, int32_t float_count,
        float offset_x, float offset_y,
        float base_x, float base_y,
        double angle_deg);
};

}} // namespace MyCAD::Commands
