#include "ArcCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

ArcBuildResultCLI ArcCommandCLI::BuildFromThreePoints(Vec3CLI p1, Vec3CLI p2, Vec3CLI p3)
{
    ArcBuildResultCLI res{};
    ::Vec3 np1{ p1.X, p1.Y, p1.Z };
    ::Vec3 np2{ p2.X, p2.Y, p2.Z };
    ::Vec3 np3{ p3.X, p3.Y, p3.Z };
    ::Vec3 center{};
    float r = 0.0f, s = 0.0f, e = 0.0f;

    if (cad_cmd_arc_from_3points(&np1, &np2, &np3, &center, &r, &s, &e))
    {
        res.IsValid = true;
        Vec3CLI c;
        c.X = center.x; c.Y = center.y; c.Z = center.z;
        res.Center = c;
        res.Radius = r;
        res.StartAngleRad = s;
        res.EndAngleRad = e;
    }
    return res;
}

}} // namespace MyCAD::NativeCLI
