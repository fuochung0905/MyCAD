#include "BoxCommandCLI.h"
#include "cad_core_c_api.h"

namespace MyCAD { namespace NativeCLI {

namespace {
inline BoxBoundsResultCLI ToManaged(int32_t ok, const CadBoxBoundsResult& n)
{
    BoxBoundsResultCLI res{};
    res.IsValid = ok != 0;
    res.Is3D = n.is_3d != 0;
    res.MinX = n.min_x;
    res.MinY = n.min_y;
    res.MinZ = n.min_z;
    res.MaxX = n.max_x;
    res.MaxY = n.max_y;
    res.MaxZ = n.max_z;
    res.CenterX = n.center_x;
    res.CenterY = n.center_y;
    res.CenterZ = n.center_z;
    res.Dx = n.dx;
    res.Dy = n.dy;
    res.Dz = n.dz;
    return res;
}
} // namespace

BoxBoundsResultCLI BoxCommandCLI::ComputeBaseBounds(Vec3CLI p0, Vec3CLI p1OrCursor, bool centerMode, bool cubeMode)
{
    Vec3 np0 = { p0.X, p0.Y, p0.Z };
    Vec3 np1 = { p1OrCursor.X, p1OrCursor.Y, p1OrCursor.Z };
    CadBoxBoundsResult out{};
    int32_t ok = cad_cmd_box_base_bounds(&np0, &np1, centerMode ? 1 : 0, cubeMode ? 1 : 0, &out);
    return ToManaged(ok, out);
}

BoxBoundsResultCLI BoxCommandCLI::ComputeBoxFromCursor(Vec3CLI p0, Vec3CLI p1, Vec3CLI heightCursor, bool centerMode)
{
    Vec3 np0 = { p0.X, p0.Y, p0.Z };
    Vec3 np1 = { p1.X, p1.Y, p1.Z };
    Vec3 nc = { heightCursor.X, heightCursor.Y, heightCursor.Z };
    CadBoxBoundsResult out{};
    int32_t ok = cad_cmd_box_bounds_from_cursor(&np0, &np1, &nc, centerMode ? 1 : 0, &out);
    return ToManaged(ok, out);
}

BoxBoundsResultCLI BoxCommandCLI::ComputeBoxFromHeight(Vec3CLI p0, Vec3CLI p1, double height, bool centerMode)
{
    Vec3 np0 = { p0.X, p0.Y, p0.Z };
    Vec3 np1 = { p1.X, p1.Y, p1.Z };
    CadBoxBoundsResult out{};
    int32_t ok = cad_cmd_box_bounds_from_height(&np0, &np1, height, centerMode ? 1 : 0, &out);
    return ToManaged(ok, out);
}

BoxBoundsResultCLI BoxCommandCLI::ComputeCube(Vec3CLI p0, double side, bool centerMode)
{
    Vec3 np0 = { p0.X, p0.Y, p0.Z };
    CadBoxBoundsResult out{};
    int32_t ok = cad_cmd_box_cube_bounds(&np0, side, centerMode ? 1 : 0, &out);
    return ToManaged(ok, out);
}

float BoxCommandCLI::ComputeHeightFromRay(Vec3CLI anchorXy, float baseZ, Vec3CLI rayOrigin, Vec3CLI rayDir)
{
    Vec3 na = { anchorXy.X, anchorXy.Y, anchorXy.Z };
    Vec3 no = { rayOrigin.X, rayOrigin.Y, rayOrigin.Z };
    Vec3 nd = { rayDir.X, rayDir.Y, rayDir.Z };
    return cad_cmd_box_height_from_ray(&na, baseZ, &no, &nd);
}

}} // namespace MyCAD::NativeCLI
