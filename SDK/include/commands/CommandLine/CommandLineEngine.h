#pragma once

#include <string>

namespace MyCAD { namespace Commands {

class CommandLineEngine {
public:
    static std::string ResolveAlias(const std::string& raw);

    static void ApplyOrtho(
        float base_x, float base_y, float base_z,
        float raw_x, float raw_y, float raw_z,
        float* out_x, float* out_y, float* out_z);

    static bool TryParsePoint(
        const std::string& input,
        float* out_x, float* out_y, float* out_z);

    static bool TryResolvePointInput(
        const std::string& input,
        bool has_base,
        float base_x, float base_y, float base_z,
        float cursor_x, float cursor_y, float cursor_z,
        bool ortho_enabled,
        float* out_x, float* out_y, float* out_z);

    static bool TryLineIntersection2D(
        float ax1, float ay1, float ax2, float ay2,
        float bx1, float by1, float bx2, float by2,
        float* out_ix, float* out_iy, double* out_ta, double* out_tb);
};

}} // namespace MyCAD::Commands
