#pragma once
#include <cstdint>

namespace MyCAD { namespace Commands {

class ScaleTransformBuilder {
public:
    static void ScaleVertices3D(
        float* vertices, int32_t float_count,
        float offset_x, float offset_y, float offset_z,
        float base_x, float base_y, float base_z,
        float factor);
};

}} // namespace MyCAD::Commands
