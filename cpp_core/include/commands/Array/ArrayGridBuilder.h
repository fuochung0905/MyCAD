#pragma once
#include <cstdint>

namespace MyCAD { namespace Commands {

class ArrayGridBuilder {
public:
    static int32_t ComputeRectangularOffsets(
        int32_t rows, int32_t cols,
        float row_spacing, float col_spacing,
        float* out_dx, float* out_dy, int32_t max_count);
};

}} // namespace MyCAD::Commands
