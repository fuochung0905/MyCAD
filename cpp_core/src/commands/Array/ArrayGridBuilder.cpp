#include "../../../include/commands/Array/ArrayGridBuilder.h"

namespace MyCAD { namespace Commands {

int32_t ArrayGridBuilder::ComputeRectangularOffsets(
    int32_t rows, int32_t cols,
    float row_spacing, float col_spacing,
    float* out_dx, float* out_dy, int32_t max_count)
{
    if (!out_dx || !out_dy || rows < 1 || cols < 1 || max_count <= 0) return 0;
    int32_t idx = 0;
    for (int32_t r = 0; r < rows && idx < max_count; ++r) {
        for (int32_t c = 0; c < cols && idx < max_count; ++c) {
            if (r == 0 && c == 0) continue; // skip source position
            out_dx[idx] = static_cast<float>(c) * col_spacing;
            out_dy[idx] = static_cast<float>(r) * row_spacing;
            ++idx;
        }
    }
    return idx;
}

}} // namespace MyCAD::Commands
