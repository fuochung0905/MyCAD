// -*- coding: utf-8 -*-
#include "cad_math_core.h"
#include <cmath>
#include <algorithm>
#include <cctype>
#include <sstream>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

namespace MyCAD {

bool CadMathCore::IntersectLineLine(const Vec3& p1, const Vec3& p2,
                                    const Vec3& p3, const Vec3& p4,
                                    bool segment_only,
                                    Vec3& out_intersection,
                                    float tolerance)
{
    float d1x = p2.x - p1.x;
    float d1y = p2.y - p1.y;
    float d2x = p4.x - p3.x;
    float d2y = p4.y - p3.y;

    float det = d1x * d2y - d1y * d2x;
    if (std::fabs(det) < tolerance) {
        return false; // Parallel or collinear lines
    }

    float dx = p3.x - p1.x;
    float dy = p3.y - p1.y;

    float t1 = (dx * d2y - dy * d2x) / det;
    float t2 = (dx * d1y - dy * d1x) / det;

    if (segment_only) {
        if (t1 < -tolerance || t1 > 1.0f + tolerance ||
            t2 < -tolerance || t2 > 1.0f + tolerance) {
            return false;
        }
    }

    out_intersection.x = p1.x + t1 * d1x;
    out_intersection.y = p1.y + t1 * d1y;
    out_intersection.z = (p1.z + t1 * (p2.z - p1.z) + p3.z + t2 * (p4.z - p3.z)) * 0.5f;
    return true;
}

int CadMathCore::IntersectLineCircle(const Vec3& p1, const Vec3& p2,
                                     const Vec3& center, float radius,
                                     bool segment_only,
                                     Vec3& out_pt1, Vec3& out_pt2,
                                     float tolerance)
{
    float dx = p2.x - p1.x;
    float dy = p2.y - p1.y;
    float fx = p1.x - center.x;
    float fy = p1.y - center.y;

    float a = dx * dx + dy * dy;
    if (a < 1e-8f) return 0;

    float b = 2.0f * (fx * dx + fy * dy);
    float c = (fx * fx + fy * fy) - radius * radius;

    float discriminant = b * b - 4.0f * a * c;
    if (discriminant < -tolerance) {
        return 0; // No intersection
    }

    if (discriminant < tolerance) {
        // Tangent touch (1 point)
        float t = -b / (2.0f * a);
        if (segment_only && (t < -tolerance || t > 1.0f + tolerance)) return 0;
        out_pt1.x = p1.x + t * dx;
        out_pt1.y = p1.y + t * dy;
        out_pt1.z = p1.z + t * (p2.z - p1.z);
        return 1;
    }

    float sqrt_disc = std::sqrt(discriminant);
    float t1 = (-b - sqrt_disc) / (2.0f * a);
    float t2 = (-b + sqrt_disc) / (2.0f * a);

    int count = 0;
    if (!segment_only || (t1 >= -tolerance && t1 <= 1.0f + tolerance)) {
        out_pt1.x = p1.x + t1 * dx;
        out_pt1.y = p1.y + t1 * dy;
        out_pt1.z = p1.z + t1 * (p2.z - p1.z);
        count++;
    }
    if (!segment_only || (t2 >= -tolerance && t2 <= 1.0f + tolerance)) {
        Vec3 pt(p1.x + t2 * dx, p1.y + t2 * dy, p1.z + t2 * (p2.z - p1.z));
        if (count == 0) {
            out_pt1 = pt;
        } else {
            out_pt2 = pt;
        }
        count++;
    }
    return count;
}

int CadMathCore::IntersectCircleCircle(const Vec3& c1, float r1,
                                       const Vec3& c2, float r2,
                                       Vec3& out_pt1, Vec3& out_pt2,
                                       float tolerance)
{
    float dx = c2.x - c1.x;
    float dy = c2.y - c1.y;
    float d = std::sqrt(dx * dx + dy * dy);

    if (d < tolerance || d > (r1 + r2 + tolerance) || d < std::fabs(r1 - r2) - tolerance) {
        return 0; // Separate, concentric, or contained
    }

    float a = (r1 * r1 - r2 * r2 + d * d) / (2.0f * d);
    float h_sq = r1 * r1 - a * a;
    float h = h_sq > 0.0f ? std::sqrt(h_sq) : 0.0f;

    float px = c1.x + a * (dx / d);
    float py = c1.y + a * (dy / d);

    if (h < tolerance) {
        out_pt1.x = px;
        out_pt1.y = py;
        out_pt1.z = (c1.z + c2.z) * 0.5f;
        return 1;
    }

    float rx = -dy * (h / d);
    float ry = dx * (h / d);

    out_pt1.x = px + rx;
    out_pt1.y = py + ry;
    out_pt1.z = (c1.z + c2.z) * 0.5f;

    out_pt2.x = px - rx;
    out_pt2.y = py - ry;
    out_pt2.z = (c1.z + c2.z) * 0.5f;
    return 2;
}

Vec3 CadMathCore::NearestPointOnLine(const Vec3& pt, const Vec3& l1, const Vec3& l2,
                                     bool clamp_to_segment, float* out_dist_sq)
{
    Vec3 ab = l2 - l1;
    float len_sq = ab.length_sq();
    if (len_sq < 1e-8f) {
        if (out_dist_sq) *out_dist_sq = (pt - l1).length_sq();
        return l1;
    }

    float t = (pt - l1).dot(ab) / len_sq;
    if (clamp_to_segment) {
        t = std::max(0.0f, std::min(1.0f, t));
    }

    Vec3 proj = l1 + ab * t;
    if (out_dist_sq) {
        *out_dist_sq = (pt - proj).length_sq();
    }
    return proj;
}

Vec3 CadMathCore::PerpendicularPoint(const Vec3& pt, const Vec3& l1, const Vec3& l2)
{
    return NearestPointOnLine(pt, l1, l2, false);
}

FilletResult CadMathCore::CalculateFillet(const Vec3& l1_p1, const Vec3& l1_p2,
                                          const Vec3& l2_p1, const Vec3& l2_p2,
                                          float radius)
{
    FilletResult res = {};
    if (radius <= 1e-4f) return res;

    Vec3 inter;
    if (!IntersectLineLine(l1_p1, l1_p2, l2_p1, l2_p2, false, inter)) {
        return res; // Parallel lines
    }

    Vec3 v1 = (l1_p2 - l1_p1).normalized();
    Vec3 v2 = (l2_p2 - l2_p1).normalized();

    // Orient rays pointing away from intersection along the segments
    if ((l1_p1 - inter).length_sq() > (l1_p2 - inter).length_sq()) v1 = v1 * -1.0f;
    if ((l2_p1 - inter).length_sq() > (l2_p2 - inter).length_sq()) v2 = v2 * -1.0f;

    float dot_val = std::max(-1.0f, std::min(1.0f, v1.dot(v2)));
    float theta = std::acos(dot_val);
    if (theta < 0.02f || theta > 3.12f) return res; // Too sharp or parallel

    float half_theta = theta * 0.5f;
    float dist_tan = radius / std::tan(half_theta);
    float dist_center = radius / std::sin(half_theta);

    Vec3 bisector = (v1 + v2).normalized();
    Vec3 center = inter + bisector * dist_center;

    Vec3 t1 = inter + v1 * dist_tan;
    Vec3 t2 = inter + v2 * dist_tan;

    float ang1 = std::atan2(t1.y - center.y, t1.x - center.x) * 180.0f / (float)M_PI;
    float ang2 = std::atan2(t2.y - center.y, t2.x - center.x) * 180.0f / (float)M_PI;

    res.success = 1;
    res.arc_center = center;
    res.radius = radius;
    res.tangent_pt1 = t1;
    res.tangent_pt2 = t2;
    res.start_angle_deg = ang1;
    res.end_angle_deg = ang2;
    return res;
}

ChamferResult CadMathCore::CalculateChamfer(const Vec3& l1_p1, const Vec3& l1_p2,
                                            const Vec3& l2_p1, const Vec3& l2_p2,
                                            float dist1, float dist2)
{
    ChamferResult res = {};
    Vec3 inter;
    if (!IntersectLineLine(l1_p1, l1_p2, l2_p1, l2_p2, false, inter)) {
        return res;
    }

    Vec3 v1 = (l1_p2 - l1_p1).normalized();
    Vec3 v2 = (l2_p2 - l2_p1).normalized();
    if ((l1_p1 - inter).length_sq() > (l1_p2 - inter).length_sq()) v1 = v1 * -1.0f;
    if ((l2_p1 - inter).length_sq() > (l2_p2 - inter).length_sq()) v2 = v2 * -1.0f;

    res.success = 1;
    res.chamfer_pt1 = inter + v1 * dist1;
    res.chamfer_pt2 = inter + v2 * dist2;
    return res;
}

// --- Formula Parser (Recursive Descent) ---
class ExprParser {
    const std::string& str;
    size_t pos = 0;
    bool ok = true;

    char peek() {
        while (pos < str.size() && std::isspace(static_cast<unsigned char>(str[pos]))) pos++;
        return pos < str.size() ? str[pos] : '\0';
    }
    char get() {
        char c = peek();
        if (c != '\0') pos++;
        return c;
    }

public:
    ExprParser(const std::string& s) : str(s) {}

    double parse() {
        double res = parse_add_sub();
        if (peek() != '\0') ok = false;
        return res;
    }
    bool isValid() const { return ok; }

private:
    double parse_add_sub() {
        double val = parse_mul_div();
        while (ok) {
            char op = peek();
            if (op == '+' || op == '-') {
                get();
                double rhs = parse_mul_div();
                if (op == '+') val += rhs;
                else val -= rhs;
            } else break;
        }
        return val;
    }

    double parse_mul_div() {
        double val = parse_power();
        while (ok) {
            char op = peek();
            if (op == '*' || op == '/') {
                get();
                double rhs = parse_power();
                if (op == '*') val *= rhs;
                else {
                    if (std::fabs(rhs) < 1e-12) { ok = false; return 0.0; }
                    val /= rhs;
                }
            } else break;
        }
        return val;
    }

    double parse_power() {
        double val = parse_unary();
        while (ok && peek() == '^') {
            get();
            double rhs = parse_power(); // right associative
            val = std::pow(val, rhs);
        }
        return val;
    }

    double parse_unary() {
        char c = peek();
        if (c == '+') { get(); return parse_unary(); }
        if (c == '-') { get(); return -parse_unary(); }
        return parse_primary();
    }

    double parse_primary() {
        char c = peek();
        if (c == '(') {
            get();
            double v = parse_add_sub();
            if (get() != ')') ok = false;
            return v;
        }

        // Functions and constants
        if (std::isalpha(static_cast<unsigned char>(c))) {
            std::string ident;
            while (std::isalpha(static_cast<unsigned char>(peek())) || peek() == '_') {
                ident += static_cast<char>(std::tolower(static_cast<unsigned char>(get())));
            }
            if (ident == "pi") return M_PI;
            if (ident == "e") return 2.718281828459045;

            if (get() != '(') { ok = false; return 0.0; }
            double arg = parse_add_sub();
            if (get() != ')') { ok = false; return 0.0; }

            if (ident == "sin") return std::sin(arg);
            if (ident == "cos") return std::cos(arg);
            if (ident == "tan") return std::tan(arg);
            if (ident == "asin") return std::asin(arg);
            if (ident == "acos") return std::acos(arg);
            if (ident == "atan") return std::atan(arg);
            if (ident == "sqrt") return arg >= 0 ? std::sqrt(arg) : (ok = false, 0.0);
            if (ident == "abs") return std::fabs(arg);
            if (ident == "log") return arg > 0 ? std::log(arg) : (ok = false, 0.0);
            if (ident == "rad") return arg * M_PI / 180.0;
            if (ident == "deg") return arg * 180.0 / M_PI;

            ok = false;
            return 0.0;
        }

        // Number
        if (std::isdigit(static_cast<unsigned char>(c)) || c == '.') {
            size_t start = pos;
            while (std::isdigit(static_cast<unsigned char>(peek())) || peek() == '.') get();
            try {
                return std::stod(str.substr(start, pos - start));
            } catch (...) {
                ok = false;
                return 0.0;
            }
        }

        ok = false;
        return 0.0;
    }
};

double CadMathCore::EvaluateExpression(const std::string& expression, bool* out_ok)
{
    ExprParser parser(expression);
    double res = parser.parse();
    if (out_ok) *out_ok = parser.isValid();
    return parser.isValid() ? res : 0.0;
}

} // namespace MyCAD
