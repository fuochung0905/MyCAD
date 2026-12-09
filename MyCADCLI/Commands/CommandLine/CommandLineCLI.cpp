#include "CommandLineCLI.h"
#include "cad_core_c_api.h"
#include <msclr/marshal_cppstd.h>

namespace MyCAD { namespace NativeCLI {

System::String^ CommandLineCLI::ResolveAlias(System::String^ raw)
{
    std::string native = raw != nullptr ? msclr::interop::marshal_as<std::string>(raw) : "";
    char buf[128] = {};
    int len = cad_cmd_cmdline_resolve_alias(native.c_str(), buf, sizeof(buf));
    return len > 0 ? gcnew System::String(buf, 0, len) : System::String::Empty;
}

Vec3CLI CommandLineCLI::ApplyOrtho(Vec3CLI basePoint, Vec3CLI rawPoint)
{
    float ox = 0, oy = 0, oz = 0;
    cad_cmd_cmdline_apply_ortho(
        basePoint.X, basePoint.Y, basePoint.Z,
        rawPoint.X, rawPoint.Y, rawPoint.Z,
        &ox, &oy, &oz);
    Vec3CLI res;
    res.X = ox; res.Y = oy; res.Z = oz;
    return res;
}

bool CommandLineCLI::TryParsePoint(System::String^ input, Vec3CLI% point)
{
    std::string native = input != nullptr ? msclr::interop::marshal_as<std::string>(input) : "";
    float x = 0, y = 0, z = 0;
    if (cad_cmd_cmdline_parse_point(native.c_str(), &x, &y, &z))
    {
        Vec3CLI v;
        v.X = x; v.Y = y; v.Z = z;
        point = v;
        return true;
    }
    point = Vec3CLI();
    return false;
}

bool CommandLineCLI::TryResolvePointInput(
    System::String^ input,
    bool hasBasePoint,
    Vec3CLI basePoint,
    Vec3CLI cursorPoint,
    bool orthoEnabled,
    Vec3CLI% resolvedPoint)
{
    std::string native = input != nullptr ? msclr::interop::marshal_as<std::string>(input) : "";
    float x = 0, y = 0, z = 0;
    if (cad_cmd_cmdline_resolve_point(
        native.c_str(),
        hasBasePoint ? 1 : 0,
        basePoint.X, basePoint.Y, basePoint.Z,
        cursorPoint.X, cursorPoint.Y, cursorPoint.Z,
        orthoEnabled ? 1 : 0,
        &x, &y, &z))
    {
        Vec3CLI v;
        v.X = x; v.Y = y; v.Z = z;
        resolvedPoint = v;
        return true;
    }
    resolvedPoint = Vec3CLI();
    return false;
}

}} // namespace MyCAD::NativeCLI
