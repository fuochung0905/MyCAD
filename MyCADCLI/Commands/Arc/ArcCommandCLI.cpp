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

ArcBuildResultCLI ArcCommandCLI::BuildFromCenterStartEnd(Vec3CLI center, Vec3CLI start, Vec3CLI endOrCursor, bool reverseDirection)
{
    ArcBuildResultCLI res{};
    Vec3 nc = { center.X, center.Y, center.Z };
    Vec3 ns = { start.X, start.Y, start.Z };
    Vec3 ne = { endOrCursor.X, endOrCursor.Y, endOrCursor.Z };
    Vec3 outCenter{};
    float radius = 0.0f, startRad = 0.0f, endRad = 0.0f;

    if (!cad_cmd_arc_from_center_start_end(&nc, &ns, &ne, reverseDirection ? 1 : 0, &outCenter, &radius, &startRad, &endRad))
    {
        res.IsValid = false;
        return res;
    }

    res.IsValid = true;
    Vec3CLI c;
    c.X = outCenter.x; c.Y = outCenter.y; c.Z = outCenter.z;
    res.Center = c;
    res.Radius = radius;
    res.StartAngleRad = startRad;
    res.EndAngleRad = endRad;
    return res;
}

ArcBuildResultCLI ArcCommandCLI::BuildFromStartEndRadius(Vec3CLI start, Vec3CLI end, double radius, bool reverseDirection)
{
    ArcBuildResultCLI res{};
    Vec3 ns = { start.X, start.Y, start.Z };
    Vec3 ne = { end.X, end.Y, end.Z };
    Vec3 outCenter{};
    float outRadius = 0.0f, startRad = 0.0f, endRad = 0.0f;

    if (!cad_cmd_arc_from_start_end_radius(&ns, &ne, radius, reverseDirection ? 1 : 0, &outCenter, &outRadius, &startRad, &endRad))
    {
        res.IsValid = false;
        return res;
    }

    res.IsValid = true;
    Vec3CLI c;
    c.X = outCenter.x; c.Y = outCenter.y; c.Z = outCenter.z;
    res.Center = c;
    res.Radius = outRadius;
    res.StartAngleRad = startRad;
    res.EndAngleRad = endRad;
    return res;
}

}} // namespace MyCAD::NativeCLI
