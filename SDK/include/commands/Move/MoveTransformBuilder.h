#pragma once

namespace MyCAD { namespace Commands {

class MoveTransformBuilder {
public:
    static void ComputeDisplacement(
        float base_x, float base_y, float base_z,
        float target_x, float target_y, float target_z,
        float* out_dx, float* out_dy, float* out_dz);
};

}} // namespace MyCAD::Commands
