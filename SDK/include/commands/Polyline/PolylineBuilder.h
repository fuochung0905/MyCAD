#pragma once

namespace MyCAD { namespace Commands {

class PolylineBuilder {
public:
    static double ComputeTangentBulge(
        bool has_prev_segment,
        float prev_x, float prev_y,
        float start_x, float start_y,
        float end_x, float end_y,
        bool reverse_direction = false);

    static double ComputeBulgeFromAngle(double included_angle_deg);

    static double ComputeBulgeFromDirection(
        float start_x, float start_y,
        float dir_x, float dir_y,
        float end_x, float end_y,
        bool reverse_direction = false);

    static double ComputeBulgeFromRadius(
        float start_x, float start_y,
        float end_x, float end_y,
        double radius,
        bool reverse_direction = false);

    static double ComputeBulgeFromSecondPoint(
        float start_x, float start_y,
        float second_x, float second_y,
        float end_x, float end_y);

    static double ComputeBulgeFromCenter(
        float start_x, float start_y,
        float center_x, float center_y,
        float end_x, float end_y,
        bool reverse_direction = false);

    static void ComputeCenterArcEndpoint(
        float start_x, float start_y,
        float center_x, float center_y,
        float cursor_x, float cursor_y, float z,
        float* out_x, float* out_y, float* out_z);

    static void ComputeLengthContinuation(
        bool has_prev_segment,
        float prev_x, float prev_y,
        float last_x, float last_y, float last_z,
        double length,
        float* out_x, float* out_y, float* out_z);

    static int BuildRectangleVertices(
        float x0, float y0, float x1, float y1,
        double fillet_radius, double chamfer_d1, double chamfer_d2,
        float* out_x, float* out_y, double* out_bulge, int max_count);
};

}} // namespace MyCAD::Commands
