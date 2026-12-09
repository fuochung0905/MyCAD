#include "commands/Polyline/PolylineBuilder.h"
#include <algorithm>
#include <cmath>

namespace MyCAD { namespace Commands {

namespace {
constexpr double kPi = 3.14159265358979323846;

double WrapPi(double a) {
    while (a <= -kPi) a += 2.0 * kPi;
    while (a > kPi) a -= 2.0 * kPi;
    return a;
}
} // namespace

double PolylineBuilder::ComputeTangentBulge(
    bool has_prev_segment,
    float prev_x, float prev_y,
    float start_x, float start_y,
    float end_x, float end_y,
    bool reverse_direction)
{
    double tx = 1.0, ty = 0.0;
    if (has_prev_segment) {
        double pdx = static_cast<double>(start_x) - prev_x;
        double pdy = static_cast<double>(start_y) - prev_y;
        double plen = std::sqrt(pdx * pdx + pdy * pdy);
        if (plen > 1e-6) {
            tx = pdx / plen;
            ty = pdy / plen;
        }
    }
    return ComputeBulgeFromDirection(
        start_x, start_y,
        static_cast<float>(start_x + tx), static_cast<float>(start_y + ty),
        end_x, end_y,
        reverse_direction);
}

double PolylineBuilder::ComputeBulgeFromAngle(double included_angle_deg) {
    double rad = included_angle_deg * kPi / 180.0;
    return std::tan(rad * 0.25);
}

double PolylineBuilder::ComputeBulgeFromDirection(
    float start_x, float start_y,
    float dir_x, float dir_y,
    float end_x, float end_y,
    bool reverse_direction)
{
    double dx = static_cast<double>(end_x) - start_x;
    double dy = static_cast<double>(end_y) - start_y;
    if (std::sqrt(dx * dx + dy * dy) < 1e-4) return 0.0;

    double tx = static_cast<double>(dir_x) - start_x;
    double ty = static_cast<double>(dir_y) - start_y;
    if (std::sqrt(tx * tx + ty * ty) < 1e-6) { tx = 1.0; ty = 0.0; }

    double delta = WrapPi(std::atan2(dy, dx) - std::atan2(ty, tx));
    if (reverse_direction) {
        delta = (delta >= 0.0) ? (delta - kPi) : (delta + kPi);
    }
    return std::tan(delta * 0.5);
}

double PolylineBuilder::ComputeBulgeFromRadius(
    float start_x, float start_y,
    float end_x, float end_y,
    double radius,
    bool reverse_direction)
{
    if (radius <= 1e-6) return 0.0;
    double dx = static_cast<double>(end_x) - start_x;
    double dy = static_cast<double>(end_y) - start_y;
    double chord = std::sqrt(dx * dx + dy * dy);
    if (chord < 1e-4) return 0.0;

    double halfRatio = std::clamp(chord / (2.0 * radius), 0.0, 0.999999);
    double halfTheta = std::asin(halfRatio); // theta/2 in (0, pi/2)
    double bulge = std::tan(halfTheta * 0.5);
    return reverse_direction ? -bulge : bulge;
}

double PolylineBuilder::ComputeBulgeFromSecondPoint(
    float start_x, float start_y,
    float second_x, float second_y,
    float end_x, float end_y)
{
    double ax = start_x, ay = start_y;
    double bx = second_x, by = second_y;
    double cx = end_x, cy = end_y;

    double d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
    if (std::abs(d) < 1e-6) return 0.0;

    double a2 = ax * ax + ay * ay;
    double b2 = bx * bx + by * by;
    double c2 = cx * cx + cy * cy;
    double ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d;
    double uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d;

    double angA = std::atan2(ay - uy, ax - ux);
    double angB = std::atan2(by - uy, bx - ux);
    double angC = std::atan2(cy - uy, cx - ux);

    double sweepAC = WrapPi(angC - angA);
    double sweepAB = WrapPi(angB - angA);
    if ((sweepAC > 0 && (sweepAB < 0 || sweepAB > sweepAC)) ||
        (sweepAC < 0 && (sweepAB > 0 || sweepAB < sweepAC))) {
        sweepAC = (sweepAC >= 0) ? (sweepAC - 2.0 * kPi) : (sweepAC + 2.0 * kPi);
    }
    return std::tan(sweepAC * 0.25);
}

double PolylineBuilder::ComputeBulgeFromCenter(
    float start_x, float start_y,
    float center_x, float center_y,
    float end_x, float end_y,
    bool reverse_direction)
{
    double angStart = std::atan2(static_cast<double>(start_y) - center_y, static_cast<double>(start_x) - center_x);
    double angEnd = std::atan2(static_cast<double>(end_y) - center_y, static_cast<double>(end_x) - center_x);
    double sweep = angEnd - angStart;
    if (!reverse_direction) {
        // CCW: always [0, 2*PI) so sweeping past 180 deg never flips side
        while (sweep < 0.0) sweep += 2.0 * kPi;
        while (sweep >= 2.0 * kPi) sweep -= 2.0 * kPi;
    } else {
        // CW (Ctrl held): always (-2*PI, 0]
        while (sweep > 0.0) sweep -= 2.0 * kPi;
        while (sweep <= -2.0 * kPi) sweep += 2.0 * kPi;
    }
    return std::tan(sweep * 0.25);
}

void PolylineBuilder::ComputeCenterArcEndpoint(
    float start_x, float start_y,
    float center_x, float center_y,
    float cursor_x, float cursor_y, float z,
    float* out_x, float* out_y, float* out_z)
{
    double r = std::hypot(static_cast<double>(start_x) - center_x, static_cast<double>(start_y) - center_y);
    double dx = static_cast<double>(cursor_x) - center_x;
    double dy = static_cast<double>(cursor_y) - center_y;
    double d = std::hypot(dx, dy);
    if (d < 1e-6 || r < 1e-6) {
        *out_x = start_x;
        *out_y = start_y;
        *out_z = z;
        return;
    }
    *out_x = static_cast<float>(center_x + (dx / d) * r);
    *out_y = static_cast<float>(center_y + (dy / d) * r);
    *out_z = z;
}

void PolylineBuilder::ComputeLengthContinuation(
    bool has_prev_segment,
    float prev_x, float prev_y,
    float last_x, float last_y, float last_z,
    double length,
    float* out_x, float* out_y, float* out_z)
{
    double dx = 1.0, dy = 0.0;
    if (has_prev_segment) {
        double pdx = static_cast<double>(last_x) - prev_x;
        double pdy = static_cast<double>(last_y) - prev_y;
        double plen = std::sqrt(pdx * pdx + pdy * pdy);
        if (plen > 1e-6) {
            dx = pdx / plen;
            dy = pdy / plen;
        }
    }
    *out_x = static_cast<float>(last_x + dx * length);
    *out_y = static_cast<float>(last_y + dy * length);
    *out_z = last_z;
}

}} // namespace MyCAD::Commands
