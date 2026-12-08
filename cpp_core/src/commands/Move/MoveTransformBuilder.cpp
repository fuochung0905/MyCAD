#include "../../../include/commands/Move/MoveTransformBuilder.h"

namespace MyCAD { namespace Commands {

void MoveTransformBuilder::ComputeDisplacement(
    float base_x, float base_y, float base_z,
    float target_x, float target_y, float target_z,
    float* out_dx, float* out_dy, float* out_dz)
{
    if (out_dx) *out_dx = target_x - base_x;
    if (out_dy) *out_dy = target_y - base_y;
    if (out_dz) *out_dz = target_z - base_z;
}

}} // namespace MyCAD::Commands
