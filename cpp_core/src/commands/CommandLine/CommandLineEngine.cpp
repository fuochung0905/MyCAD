#include "commands/CommandLine/CommandLineEngine.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <unordered_map>

namespace MyCAD { namespace Commands {

namespace {

std::string Trim(const std::string& s) {
    size_t start = 0;
    while (start < s.size() && std::isspace(static_cast<unsigned char>(s[start]))) ++start;
    size_t end = s.size();
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) --end;
    return s.substr(start, end - start);
}

std::string ToUpper(std::string s) {
    for (char& c : s) c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    return s;
}

bool TryParseDouble(const std::string& s, double* out_val) {
    std::string t = Trim(s);
    if (t.empty()) return false;
    char* endptr = nullptr;
    double v = std::strtod(t.c_str(), &endptr);
    if (endptr == t.c_str() || *endptr != '\0') return false;
    *out_val = v;
    return std::isfinite(v);
}

} // namespace

std::string CommandLineEngine::ResolveAlias(const std::string& raw) {
    static const std::unordered_map<std::string, std::string> kAliases = {
        {"L", "LINE"},
        {"LA", "LAYER"},
        {"PL", "PLINE"},
        {"C", "CIRCLE"},
        {"A", "ARC"},
        {"REC", "RECT"},
        {"RECTANG", "RECT"},
        {"BOX", "BOX"},
        {"POL", "POLYGON"},
        {"EL", "ELLIPSE"},
        {"H", "HATCH"},
        {"M", "MOVE"},
        {"CO", "COPY"},
        {"CP", "COPY"},
        {"RO", "ROTATE"},
        {"MI", "MIRROR"},
        {"AR", "ARRAY"},
        {"ARRAYRECT", "ARRAY"},
        {"SC", "SCALE"},
        {"O", "OFFSET"},
        {"TR", "TRIM"},
        {"EX", "EXTEND"},
        {"F", "FILLET"},
        {"CHA", "CHAMFER"},
        {"X", "EXPLODE"},
        {"MA", "MATCHPROP"},
        {"E", "ERASE"},
        {"U", "UNDO"},
        {"P", "PAN"},
        {"Z", "ZOOM"},
        {"ZE", "ZOOM"},
        {"3DO", "ORBIT"},
        {"PR", "PROPERTIES"},
        {"CH", "PROPERTIES"},
        {"MO", "PROPERTIES"},
        {"D", "DIMSTYLE"},
        {"DLI", "DIMLINEAR"},
        {"DAL", "DIMALIGNED"},
        {"DRA", "DIMRADIUS"},
        {"MT", "MTEXT"},
        {"T", "MTEXT"},
        {"DT", "TEXT"},
        {"B", "BLOCK"},
        {"I", "INSERT"},
        {"W", "WBLOCK"},
        {"XR", "XREF"},
        {"PU", "PURGE"},
        {"UN", "UNITS"},
        {"OP", "OPTIONS"},
        {"VS", "VSCURRENT"},
        {"HI", "HIDEOBJECTS"},
        {"ISO", "ISOLATEOBJECTS"},
        {"UNISO", "UNISOLATEOBJECTS"},
        {"QS", "QSELECT"},
        {"RE", "REGEN"}
    };

    std::string cmd = ToUpper(Trim(raw));
    if (cmd.empty()) return "";
    auto it = kAliases.find(cmd);
    return it != kAliases.end() ? it->second : cmd;
}

void CommandLineEngine::ApplyOrtho(
    float base_x, float base_y, float base_z,
    float raw_x, float raw_y, float raw_z,
    float* out_x, float* out_y, float* out_z)
{
    (void)raw_z;
    double dx = static_cast<double>(raw_x) - static_cast<double>(base_x);
    double dy = static_cast<double>(raw_y) - static_cast<double>(base_y);
    if (std::abs(dx) >= std::abs(dy)) {
        *out_x = raw_x;
        *out_y = base_y;
        *out_z = base_z;
    } else {
        *out_x = base_x;
        *out_y = raw_y;
        *out_z = base_z;
    }
}

bool CommandLineEngine::TryParsePoint(
    const std::string& input,
    float* out_x, float* out_y, float* out_z)
{
    std::string t = Trim(input);
    if (t.empty()) return false;

    double vals[3] = {0.0, 0.0, 0.0};
    int count = 0;
    size_t pos = 0;

    while (pos <= t.size()) {
        size_t sep = t.find_first_of(",;", pos);
        std::string token = (sep == std::string::npos) ? t.substr(pos) : t.substr(pos, sep - pos);
        token = Trim(token);
        if (!token.empty()) {
            if (count >= 3) return false;
            if (!TryParseDouble(token, &vals[count])) return false;
            ++count;
        }
        if (sep == std::string::npos) break;
        pos = sep + 1;
    }

    if (count < 2 || count > 3) return false;
    *out_x = static_cast<float>(vals[0]);
    *out_y = static_cast<float>(vals[1]);
    *out_z = static_cast<float>(vals[2]);
    return true;
}

bool CommandLineEngine::TryResolvePointInput(
    const std::string& input,
    bool has_base,
    float base_x, float base_y, float base_z,
    float cursor_x, float cursor_y, float cursor_z,
    bool ortho_enabled,
    float* out_x, float* out_y, float* out_z)
{
    std::string trimmed = Trim(input);
    if (trimmed.empty()) return false;

    if (trimmed[0] == '@') {
        float ox = has_base ? base_x : 0.0f;
        float oy = has_base ? base_y : 0.0f;
        float oz = has_base ? base_z : 0.0f;
        std::string body = Trim(trimmed.substr(1));

        size_t lt = body.find('<');
        if (lt != std::string::npos && lt > 0) {
            double dist = 0.0, ang_deg = 0.0;
            if (TryParseDouble(body.substr(0, lt), &dist) &&
                TryParseDouble(body.substr(lt + 1), &ang_deg)) {
                constexpr double kPi = 3.14159265358979323846;
                double rad = ang_deg * kPi / 180.0;
                *out_x = static_cast<float>(ox + dist * std::cos(rad));
                *out_y = static_cast<float>(oy + dist * std::sin(rad));
                *out_z = oz;
                return true;
            }
            return false;
        }

        float dx = 0.0f, dy = 0.0f, dz = 0.0f;
        if (TryParsePoint(body, &dx, &dy, &dz)) {
            *out_x = ox + dx;
            *out_y = oy + dy;
            *out_z = oz + dz;
            return true;
        }
        return false;
    }

    if (TryParsePoint(trimmed, out_x, out_y, out_z)) {
        return true;
    }

    double direct_dist = 0.0;
    if (has_base && TryParseDouble(trimmed, &direct_dist)) {
        float tx = cursor_x, ty = cursor_y, tz = cursor_z;
        if (ortho_enabled) {
            ApplyOrtho(base_x, base_y, base_z, cursor_x, cursor_y, cursor_z, &tx, &ty, &tz);
        }
        double dx = static_cast<double>(tx) - static_cast<double>(base_x);
        double dy = static_cast<double>(ty) - static_cast<double>(base_y);
        double dz = static_cast<double>(tz) - static_cast<double>(base_z);
        double len = std::sqrt(dx * dx + dy * dy + dz * dz);
        if (len < 1e-6) {
            dx = 1.0; dy = 0.0; dz = 0.0; len = 1.0;
        }
        double scale = direct_dist / len;
        *out_x = static_cast<float>(base_x + dx * scale);
        *out_y = static_cast<float>(base_y + dy * scale);
        *out_z = static_cast<float>(base_z + dz * scale);
        return true;
    }

    return false;
}

bool CommandLineEngine::TryLineIntersection2D(
    float ax1, float ay1, float ax2, float ay2,
    float bx1, float by1, float bx2, float by2,
    float* out_ix, float* out_iy, double* out_ta, double* out_tb)
{
    double dax = static_cast<double>(ax2) - ax1;
    double day = static_cast<double>(ay2) - ay1;
    double dbx = static_cast<double>(bx2) - bx1;
    double dby = static_cast<double>(by2) - by1;
    double denom = dax * dby - day * dbx;
    if (std::abs(denom) < 1e-8) return false;

    double dx = static_cast<double>(bx1) - ax1;
    double dy = static_cast<double>(by1) - ay1;
    double ta = (dx * dby - dy * dbx) / denom;
    double tb = (dx * day - dy * dax) / denom;

    *out_ix = static_cast<float>(ax1 + ta * dax);
    *out_iy = static_cast<float>(ay1 + ta * day);
    *out_ta = ta;
    *out_tb = tb;
    return true;
}

}} // namespace MyCAD::Commands
