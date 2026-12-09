#pragma once
#include "../../cad_math_core.h"

namespace MyCAD { namespace Commands {

struct BoxBoundsResult {
    bool is_valid;
    bool is_3d;
    float min_x;
    float min_y;
    float min_z;
    float max_x;
    float max_y;
    float max_z;
    float center_x;
    float center_y;
    float center_z;
    float dx;
    float dy;
    float dz;
};

class BoxGeometryBuilder {
public:
    static BoxBoundsResult ComputeBaseBounds(const Vec3& p0, const Vec3& p1_or_cursor, bool center_mode, bool cube_mode);
    static BoxBoundsResult ComputeBoxFromCursor(const Vec3& p0, const Vec3& p1, const Vec3& height_cursor, bool center_mode);
    static BoxBoundsResult ComputeBoxFromHeight(const Vec3& p0, const Vec3& p1, double height, bool center_mode);
    static BoxBoundsResult ComputeCube(const Vec3& p0, double side, bool center_mode);
    static float ComputeHeightFromRay(const Vec3& anchor_xy, float base_z, const Vec3& ray_origin, const Vec3& ray_dir);
};

}} // namespace MyCAD::Commands
