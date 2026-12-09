#include "PolylineCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

double PolylineCommandCLI::ComputeTangentBulge(
    bool hasPrevSegment,
    Vec3CLI prevPoint,
    Vec3CLI startPoint,
    Vec3CLI endPoint,
    bool reverseDirection)
{
    return cad_cmd_polyline_tangent_bulge(
        hasPrevSegment ? 1 : 0,
        prevPoint.X, prevPoint.Y,
        startPoint.X, startPoint.Y,
        endPoint.X, endPoint.Y,
        reverseDirection ? 1 : 0);
}

double PolylineCommandCLI::ComputeBulgeFromAngle(double includedAngleDeg)
{
    return cad_cmd_polyline_angle_bulge(includedAngleDeg);
}

double PolylineCommandCLI::ComputeBulgeFromDirection(
    Vec3CLI startPoint,
    Vec3CLI directionPoint,
    Vec3CLI endPoint,
    bool reverseDirection)
{
    return cad_cmd_polyline_direction_bulge(
        startPoint.X, startPoint.Y,
        directionPoint.X, directionPoint.Y,
        endPoint.X, endPoint.Y,
        reverseDirection ? 1 : 0);
}

double PolylineCommandCLI::ComputeBulgeFromRadius(
    Vec3CLI startPoint,
    Vec3CLI endPoint,
    double radius,
    bool reverseDirection)
{
    return cad_cmd_polyline_radius_bulge(
        startPoint.X, startPoint.Y,
        endPoint.X, endPoint.Y,
        radius,
        reverseDirection ? 1 : 0);
}

double PolylineCommandCLI::ComputeBulgeFromSecondPoint(
    Vec3CLI startPoint,
    Vec3CLI secondPoint,
    Vec3CLI endPoint)
{
    return cad_cmd_polyline_second_pt_bulge(
        startPoint.X, startPoint.Y,
        secondPoint.X, secondPoint.Y,
        endPoint.X, endPoint.Y);
}

double PolylineCommandCLI::ComputeBulgeFromCenter(
    Vec3CLI startPoint,
    Vec3CLI centerPoint,
    Vec3CLI endPoint,
    bool reverseDirection)
{
    return cad_cmd_polyline_center_bulge(
        startPoint.X, startPoint.Y,
        centerPoint.X, centerPoint.Y,
        endPoint.X, endPoint.Y,
        reverseDirection ? 1 : 0);
}

Vec3CLI PolylineCommandCLI::ComputeCenterArcEndpoint(
    Vec3CLI startPoint,
    Vec3CLI centerPoint,
    Vec3CLI cursorPoint)
{
    float ox = 0, oy = 0, oz = 0;
    cad_cmd_polyline_center_endpoint(
        startPoint.X, startPoint.Y,
        centerPoint.X, centerPoint.Y,
        cursorPoint.X, cursorPoint.Y, startPoint.Z,
        &ox, &oy, &oz);
    Vec3CLI v;
    v.X = ox; v.Y = oy; v.Z = oz;
    return v;
}

Vec3CLI PolylineCommandCLI::ComputeLengthContinuation(
    bool hasPrevSegment,
    Vec3CLI prevPoint,
    Vec3CLI lastPoint,
    double length)
{
    float ox = 0, oy = 0, oz = 0;
    cad_cmd_polyline_length_continuation(
        hasPrevSegment ? 1 : 0,
        prevPoint.X, prevPoint.Y,
        lastPoint.X, lastPoint.Y, lastPoint.Z,
        length,
        &ox, &oy, &oz);
    Vec3CLI v;
    v.X = ox; v.Y = oy; v.Z = oz;
    return v;
}

AcDbPolylineCLI^ PolylineCommandCLI::BuildRectangle(
    Vec3CLI c1, Vec3CLI c2,
    double filletRadius, double chamferD1, double chamferD2)
{
    float xs[8]{};
    float ys[8]{};
    double bs[8]{};
    int count = cad_cmd_rect_build_vertices(
        c1.X, c1.Y, c2.X, c2.Y,
        filletRadius, chamferD1, chamferD2,
        xs, ys, bs, 8);
    auto poly = gcnew AcDbPolylineCLI(true);
    poly->Elevation = c1.Z;
    for (int i = 0; i < count; ++i)
    {
        PolylineVertexCLI v;
        v.X = xs[i];
        v.Y = ys[i];
        v.Bulge = bs[i];
        poly->Vertices->Add(v);
    }
    return poly;
}

}} // namespace MyCAD::NativeCLI
