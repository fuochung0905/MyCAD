// -*- coding: utf-8 -*-
#include "cad_core_c_api.h"
#include "geometry_core.h"
#include "spatial_core.h"
#include "selection_core.h"
#include "lod_core.h"
#include "command_core.h"
#include "cad_math_core.h"
#include "cad_snap_core.h"
#include "commands/Arc/ArcGeometryBuilder.h"
#include "commands/Rotate/RotateTransformBuilder.h"
#include "commands/Mirror/MirrorTransformBuilder.h"
#include "commands/Scale/ScaleTransformBuilder.h"
#include "commands/Array/ArrayGridBuilder.h"
#include "commands/CommandLine/CommandLineEngine.h"
#include "commands/Polyline/PolylineBuilder.h"
#include "commands/Box/BoxGeometryBuilder.h"

#include <cstdlib>
#include <cstring>

using namespace MyCAD;

namespace {

template<typename T>
T* allocate_and_copy(const std::vector<T>& vec) {
    if (vec.empty()) return nullptr;
    size_t byte_size = vec.size() * sizeof(T);
    T* buf = static_cast<T*>(std::malloc(byte_size));
    if (buf) {
        std::memcpy(buf, vec.data(), byte_size);
    }
    return buf;
}

} // namespace

extern "C" {

CAD_API const char* cad_core_get_version() {
    return "MyCAD C++ Core Engine v1.0.0 (x64 Release)";
}

CAD_API int32_t cad_core_generate_box(
    float dx, float dy, float dz,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
) {
    std::vector<Vec3> verts;
    std::vector<Vec3> norms;
    std::vector<TriIndices> tris;
    std::vector<EdgeIndices> edges;
    AABB aabb;

    GeometryCore::GenerateBox(dx, dy, dz, verts, norms, tris, edges, aabb);

    *out_vert_count = (int32_t)verts.size();
    *out_tri_count = (int32_t)tris.size();
    *out_edge_count = (int32_t)edges.size();

    *out_vertices = allocate_and_copy(verts);
    *out_normals = allocate_and_copy(norms);
    *out_triangles = allocate_and_copy(tris);
    *out_edges = allocate_and_copy(edges);
    if (out_aabb) *out_aabb = aabb;

    return 1;
}

CAD_API int32_t cad_core_generate_cylinder(
    float radius, float height, int32_t segments,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
) {
    std::vector<Vec3> verts;
    std::vector<Vec3> norms;
    std::vector<TriIndices> tris;
    std::vector<EdgeIndices> edges;
    AABB aabb;

    GeometryCore::GenerateCylinder(radius, height, segments, verts, norms, tris, edges, aabb);

    *out_vert_count = (int32_t)verts.size();
    *out_tri_count = (int32_t)tris.size();
    *out_edge_count = (int32_t)edges.size();

    *out_vertices = allocate_and_copy(verts);
    *out_normals = allocate_and_copy(norms);
    *out_triangles = allocate_and_copy(tris);
    *out_edges = allocate_and_copy(edges);
    if (out_aabb) *out_aabb = aabb;

    return 1;
}

CAD_API int32_t cad_core_generate_sphere(
    float radius, int32_t rings, int32_t sectors,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
) {
    std::vector<Vec3> verts;
    std::vector<Vec3> norms;
    std::vector<TriIndices> tris;
    std::vector<EdgeIndices> edges;
    AABB aabb;

    GeometryCore::GenerateSphere(radius, rings, sectors, verts, norms, tris, edges, aabb);

    *out_vert_count = (int32_t)verts.size();
    *out_tri_count = (int32_t)tris.size();
    *out_edge_count = (int32_t)edges.size();

    *out_vertices = allocate_and_copy(verts);
    *out_normals = allocate_and_copy(norms);
    *out_triangles = allocate_and_copy(tris);
    *out_edges = allocate_and_copy(edges);
    if (out_aabb) *out_aabb = aabb;

    return 1;
}

CAD_API void cad_core_calculate_normals(
    const Vec3* vertices, int32_t vertex_count,
    const TriIndices* triangles, int32_t triangle_count,
    Vec3* out_normals
) {
    GeometryCore::CalculateNormals(vertices, vertex_count, triangles, triangle_count, out_normals);
}

CAD_API void cad_core_compute_aabb(
    const Vec3* vertices, int32_t vertex_count,
    const Vec3* position,
    AABB* out_aabb
) {
    if (!out_aabb) return;
    Vec3 pos = position ? *position : Vec3(0, 0, 0);
    *out_aabb = GeometryCore::ComputeAABB(vertices, vertex_count, pos);
}

CAD_API int32_t cad_core_raycast_mesh(
    const Ray3D* ray,
    const Vec3* obj_pos,
    const Vec3* vertices, int32_t vertex_count,
    const TriIndices* triangles, int32_t triangle_count,
    const AABB* cached_aabb,
    HitResult* out_result
) {
    if (!ray || !out_result) return 0;
    Vec3 pos = obj_pos ? *obj_pos : Vec3(0, 0, 0);
    AABB aabb = cached_aabb ? *cached_aabb : GeometryCore::ComputeAABB(vertices, vertex_count, Vec3(0,0,0));

    *out_result = SpatialCore::RaycastMesh(*ray, pos, vertices, vertex_count, triangles, triangle_count, aabb);
    return out_result->hit;
}

CAD_API void cad_core_accumulate_extents(
    const AABB* aabbs, int32_t count,
    AABB* out_scene_extents
) {
    if (!out_scene_extents) return;
    SpatialCore::AccumulateSceneExtents(aabbs, count, *out_scene_extents);
}

CAD_API int32_t cad_core_test_window_selection(
    const float* screen_pts_xy, int32_t point_count,
    float rect_left, float rect_top, float rect_right, float rect_bottom
) {
    bool res = SelectionCore::TestWindowSelection(screen_pts_xy, point_count, rect_left, rect_top, rect_right, rect_bottom);
    return res ? 1 : 0;
}

CAD_API int32_t cad_core_test_crossing_selection(
    const float* screen_pts_xy, int32_t point_count,
    const EdgeIndices* edges, int32_t edge_count,
    float rect_left, float rect_top, float rect_right, float rect_bottom
) {
    bool res = SelectionCore::TestCrossingSelection(screen_pts_xy, point_count, edges, edge_count, rect_left, rect_top, rect_right, rect_bottom);
    return res ? 1 : 0;
}

CAD_API int32_t cad_core_cluster_mesh(
    const Vec3* in_vertices, int32_t in_vert_count,
    const TriIndices* in_triangles, int32_t in_tri_count,
    float grid_size,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count
) {
    std::vector<Vec3> verts;
    std::vector<Vec3> norms;
    std::vector<TriIndices> tris;
    std::vector<EdgeIndices> edges;

    LODCore::ClusterMesh(in_vertices, in_vert_count, in_triangles, in_tri_count, grid_size,
                         verts, norms, tris, edges);

    *out_vert_count = (int32_t)verts.size();
    *out_tri_count = (int32_t)tris.size();
    *out_edge_count = (int32_t)edges.size();

    *out_vertices = allocate_and_copy(verts);
    *out_normals = allocate_and_copy(norms);
    *out_triangles = allocate_and_copy(tris);
    *out_edges = allocate_and_copy(edges);

    return 1;
}

CAD_API void cad_core_batch_translate(
    Vec3* vertices, int32_t vertex_count,
    float dx, float dy, float dz
) {
    CommandCore::BatchTranslate(vertices, vertex_count, dx, dy, dz);
}

CAD_API void cad_core_batch_rotate(
    Vec3* vertices, int32_t vertex_count,
    const Vec3* pivot, const Vec3* axis, float angle_rad
) {
    if (!pivot || !axis) return;
    CommandCore::BatchRotateAroundAxis(vertices, vertex_count, *pivot, *axis, angle_rad);
}

CAD_API void cad_core_batch_scale(
    Vec3* vertices, int32_t vertex_count,
    const Vec3* pivot, float sx, float sy, float sz
) {
    if (!pivot) return;
    CommandCore::BatchScale(vertices, vertex_count, *pivot, sx, sy, sz);
}

CAD_API void cad_core_free_buffer(void* ptr) {
    if (ptr) {
        std::free(ptr);
    }
}

// --- LibreCAD Geometry Math & Snap C-API Implementations ---

CAD_API int32_t cad_math_intersect_line_line(
    const Vec3* p1, const Vec3* p2,
    const Vec3* p3, const Vec3* p4,
    int32_t segment_only,
    Vec3* out_intersection,
    float tolerance)
{
    if (!p1 || !p2 || !p3 || !p4 || !out_intersection) return 0;
    return CadMathCore::IntersectLineLine(*p1, *p2, *p3, *p4, segment_only != 0, *out_intersection, tolerance) ? 1 : 0;
}

CAD_API int32_t cad_math_intersect_line_circle(
    const Vec3* p1, const Vec3* p2,
    const Vec3* center, float radius,
    int32_t segment_only,
    Vec3* out_pt1, Vec3* out_pt2,
    float tolerance)
{
    if (!p1 || !p2 || !center || !out_pt1 || !out_pt2) return 0;
    return CadMathCore::IntersectLineCircle(*p1, *p2, *center, radius, segment_only != 0, *out_pt1, *out_pt2, tolerance);
}

CAD_API int32_t cad_math_intersect_circle_circle(
    const Vec3* c1, float r1,
    const Vec3* c2, float r2,
    Vec3* out_pt1, Vec3* out_pt2,
    float tolerance)
{
    if (!c1 || !c2 || !out_pt1 || !out_pt2) return 0;
    return CadMathCore::IntersectCircleCircle(*c1, r1, *c2, r2, *out_pt1, *out_pt2, tolerance);
}

CAD_API void cad_math_nearest_point_on_line(
    const Vec3* pt, const Vec3* l1, const Vec3* l2,
    int32_t clamp_to_segment,
    Vec3* out_proj, float* out_dist_sq)
{
    if (!pt || !l1 || !l2 || !out_proj) return;
    *out_proj = CadMathCore::NearestPointOnLine(*pt, *l1, *l2, clamp_to_segment != 0, out_dist_sq);
}

CAD_API int32_t cad_math_calculate_fillet(
    const Vec3* l1_p1, const Vec3* l1_p2,
    const Vec3* l2_p1, const Vec3* l2_p2,
    float radius,
    FilletResult* out_result)
{
    if (!l1_p1 || !l1_p2 || !l2_p1 || !l2_p2 || !out_result) return 0;
    *out_result = CadMathCore::CalculateFillet(*l1_p1, *l1_p2, *l2_p1, *l2_p2, radius);
    return out_result->success;
}

CAD_API int32_t cad_math_calculate_chamfer(
    const Vec3* l1_p1, const Vec3* l1_p2,
    const Vec3* l2_p1, const Vec3* l2_p2,
    float dist1, float dist2,
    ChamferResult* out_result)
{
    if (!l1_p1 || !l1_p2 || !l2_p1 || !l2_p2 || !out_result) return 0;
    *out_result = CadMathCore::CalculateChamfer(*l1_p1, *l1_p2, *l2_p1, *l2_p2, dist1, dist2);
    return out_result->success;
}

CAD_API double cad_math_eval_expression(
    const char* expression,
    int32_t* out_ok)
{
    if (!expression) {
        if (out_ok) *out_ok = 0;
        return 0.0;
    }
    bool ok = false;
    double val = CadMathCore::EvaluateExpression(expression, &ok);
    if (out_ok) *out_ok = ok ? 1 : 0;
    return val;
}

CAD_API int32_t cad_snap_find_best_snap(
    const Vec3* cursor_world,
    float aperture_world_dist,
    uint32_t active_snap_mask,
    const LineSegment3D* lines, int32_t line_count,
    const CircleData3D* circles, int32_t circle_count,
    const Vec3* ref_point,
    CadSnapResult* out_result)
{
    if (!cursor_world || !out_result) return 0;
    *out_result = CadSnapCore::FindBestSnap(*cursor_world, aperture_world_dist, active_snap_mask,
                                           lines, line_count, circles, circle_count, ref_point);
    return out_result->snapped;
}

CAD_API int32_t cad_cmd_arc_from_3points(
    const Vec3* p1, const Vec3* p2, const Vec3* p3,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad)
{
    if (!p1 || !p2 || !p3) return 0;
    auto res = MyCAD::Commands::ArcGeometryBuilder::BuildFromThreePoints(*p1, *p2, *p3);
    if (!res.is_valid) return 0;
    if (out_center) *out_center = res.center;
    if (out_radius) *out_radius = res.radius;
    if (out_start_rad) *out_start_rad = res.start_angle_rad;
    if (out_end_rad) *out_end_rad = res.end_angle_rad;
    return 1;
}

CAD_API int32_t cad_cmd_arc_from_center_start_end(
    const Vec3* center, const Vec3* start, const Vec3* end_or_cursor,
    int32_t reverse_direction,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad)
{
    if (!center || !start || !end_or_cursor) return 0;
    auto res = MyCAD::Commands::ArcGeometryBuilder::BuildFromCenterStartEnd(*center, *start, *end_or_cursor, reverse_direction != 0);
    if (!res.is_valid) return 0;
    if (out_center) *out_center = res.center;
    if (out_radius) *out_radius = res.radius;
    if (out_start_rad) *out_start_rad = res.start_angle_rad;
    if (out_end_rad) *out_end_rad = res.end_angle_rad;
    return 1;
}

CAD_API int32_t cad_cmd_arc_from_start_end_radius(
    const Vec3* start, const Vec3* end, double radius,
    int32_t reverse_direction,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad)
{
    if (!start || !end) return 0;
    auto res = MyCAD::Commands::ArcGeometryBuilder::BuildFromStartEndRadius(*start, *end, radius, reverse_direction != 0);
    if (!res.is_valid) return 0;
    if (out_center) *out_center = res.center;
    if (out_radius) *out_radius = res.radius;
    if (out_start_rad) *out_start_rad = res.start_angle_rad;
    if (out_end_rad) *out_end_rad = res.end_angle_rad;
    return 1;
}

CAD_API void cad_cmd_rotate_2d(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y,
    float base_x, float base_y,
    double angle_deg)
{
    MyCAD::Commands::RotateTransformBuilder::RotateVerticesXY(
        vertices, float_count, offset_x, offset_y, base_x, base_y, angle_deg);
}

CAD_API int32_t cad_cmd_mirror_2d(
    const float* src_vertices, float* dst_vertices, int32_t float_count,
    float offset_x, float offset_y,
    float p1_x, float p1_y, float p2_x, float p2_y)
{
    return MyCAD::Commands::MirrorTransformBuilder::MirrorVerticesXY(
        src_vertices, dst_vertices, float_count, offset_x, offset_y, p1_x, p1_y, p2_x, p2_y) ? 1 : 0;
}

CAD_API void cad_cmd_scale_3d(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y, float offset_z,
    float base_x, float base_y, float base_z,
    float factor)
{
    MyCAD::Commands::ScaleTransformBuilder::ScaleVertices3D(
        vertices, float_count, offset_x, offset_y, offset_z, base_x, base_y, base_z, factor);
}

CAD_API int32_t cad_cmd_array_rect_offsets(
    int32_t rows, int32_t cols,
    float row_spacing, float col_spacing,
    float* out_dx, float* out_dy, int32_t max_count)
{
    return MyCAD::Commands::ArrayGridBuilder::ComputeRectangularOffsets(
        rows, cols, row_spacing, col_spacing, out_dx, out_dy, max_count);
}

CAD_API int32_t cad_cmd_cmdline_resolve_alias(
    const char* raw_cmd,
    char* out_buf, int32_t out_cap)
{
    if (!out_buf || out_cap <= 0) return 0;
    std::string resolved = MyCAD::Commands::CommandLineEngine::ResolveAlias(raw_cmd ? raw_cmd : "");
    size_t len = resolved.size();
    if (len >= static_cast<size_t>(out_cap)) len = static_cast<size_t>(out_cap) - 1;
    std::memcpy(out_buf, resolved.data(), len);
    out_buf[len] = '\0';
    return static_cast<int32_t>(len);
}

CAD_API void cad_cmd_cmdline_apply_ortho(
    float base_x, float base_y, float base_z,
    float raw_x, float raw_y, float raw_z,
    float* out_x, float* out_y, float* out_z)
{
    MyCAD::Commands::CommandLineEngine::ApplyOrtho(
        base_x, base_y, base_z, raw_x, raw_y, raw_z, out_x, out_y, out_z);
}

CAD_API int32_t cad_cmd_cmdline_parse_point(
    const char* input,
    float* out_x, float* out_y, float* out_z)
{
    return MyCAD::Commands::CommandLineEngine::TryParsePoint(
        input ? input : "", out_x, out_y, out_z) ? 1 : 0;
}

CAD_API int32_t cad_cmd_cmdline_resolve_point(
    const char* input,
    int32_t has_base,
    float base_x, float base_y, float base_z,
    float cursor_x, float cursor_y, float cursor_z,
    int32_t ortho_enabled,
    float* out_x, float* out_y, float* out_z)
{
    return MyCAD::Commands::CommandLineEngine::TryResolvePointInput(
        input ? input : "",
        has_base != 0,
        base_x, base_y, base_z,
        cursor_x, cursor_y, cursor_z,
        ortho_enabled != 0,
        out_x, out_y, out_z) ? 1 : 0;
}

CAD_API double cad_cmd_polyline_tangent_bulge(
    int32_t has_prev_segment,
    float prev_x, float prev_y,
    float start_x, float start_y,
    float end_x, float end_y,
    int32_t reverse_direction)
{
    return MyCAD::Commands::PolylineBuilder::ComputeTangentBulge(
        has_prev_segment != 0, prev_x, prev_y, start_x, start_y, end_x, end_y, reverse_direction != 0);
}

CAD_API double cad_cmd_polyline_angle_bulge(double included_angle_deg)
{
    return MyCAD::Commands::PolylineBuilder::ComputeBulgeFromAngle(included_angle_deg);
}

CAD_API double cad_cmd_polyline_direction_bulge(
    float start_x, float start_y,
    float dir_x, float dir_y,
    float end_x, float end_y,
    int32_t reverse_direction)
{
    return MyCAD::Commands::PolylineBuilder::ComputeBulgeFromDirection(
        start_x, start_y, dir_x, dir_y, end_x, end_y, reverse_direction != 0);
}

CAD_API double cad_cmd_polyline_radius_bulge(
    float start_x, float start_y,
    float end_x, float end_y,
    double radius,
    int32_t reverse_direction)
{
    return MyCAD::Commands::PolylineBuilder::ComputeBulgeFromRadius(
        start_x, start_y, end_x, end_y, radius, reverse_direction != 0);
}

CAD_API double cad_cmd_polyline_second_pt_bulge(
    float start_x, float start_y,
    float second_x, float second_y,
    float end_x, float end_y)
{
    return MyCAD::Commands::PolylineBuilder::ComputeBulgeFromSecondPoint(
        start_x, start_y, second_x, second_y, end_x, end_y);
}

CAD_API double cad_cmd_polyline_center_bulge(
    float start_x, float start_y,
    float center_x, float center_y,
    float end_x, float end_y,
    int32_t reverse_direction)
{
    return MyCAD::Commands::PolylineBuilder::ComputeBulgeFromCenter(
        start_x, start_y, center_x, center_y, end_x, end_y, reverse_direction != 0);
}

CAD_API void cad_cmd_polyline_center_endpoint(
    float start_x, float start_y,
    float center_x, float center_y,
    float cursor_x, float cursor_y, float z,
    float* out_x, float* out_y, float* out_z)
{
    MyCAD::Commands::PolylineBuilder::ComputeCenterArcEndpoint(
        start_x, start_y, center_x, center_y, cursor_x, cursor_y, z, out_x, out_y, out_z);
}

CAD_API void cad_cmd_polyline_length_continuation(
    int32_t has_prev_segment,
    float prev_x, float prev_y,
    float last_x, float last_y, float last_z,
    double length,
    float* out_x, float* out_y, float* out_z)
{
    MyCAD::Commands::PolylineBuilder::ComputeLengthContinuation(
        has_prev_segment != 0, prev_x, prev_y, last_x, last_y, last_z, length, out_x, out_y, out_z);
}

namespace {
inline int32_t CopyBoxResult(const MyCAD::Commands::BoxBoundsResult& src, CadBoxBoundsResult* out_result) {
    if (!out_result) return 0;
    out_result->is_3d = src.is_3d ? 1 : 0;
    out_result->min_x = src.min_x;
    out_result->min_y = src.min_y;
    out_result->min_z = src.min_z;
    out_result->max_x = src.max_x;
    out_result->max_y = src.max_y;
    out_result->max_z = src.max_z;
    out_result->center_x = src.center_x;
    out_result->center_y = src.center_y;
    out_result->center_z = src.center_z;
    out_result->dx = src.dx;
    out_result->dy = src.dy;
    out_result->dz = src.dz;
    return src.is_valid ? 1 : 0;
}
} // namespace

CAD_API int32_t cad_cmd_box_base_bounds(
    const Vec3* p0, const Vec3* p1_or_cursor,
    int32_t center_mode, int32_t cube_mode,
    CadBoxBoundsResult* out_result)
{
    if (!p0 || !p1_or_cursor || !out_result) return 0;
    auto res = MyCAD::Commands::BoxGeometryBuilder::ComputeBaseBounds(
        *p0, *p1_or_cursor, center_mode != 0, cube_mode != 0);
    return CopyBoxResult(res, out_result);
}

CAD_API int32_t cad_cmd_box_bounds_from_cursor(
    const Vec3* p0, const Vec3* p1, const Vec3* height_cursor,
    int32_t center_mode,
    CadBoxBoundsResult* out_result)
{
    if (!p0 || !p1 || !height_cursor || !out_result) return 0;
    auto res = MyCAD::Commands::BoxGeometryBuilder::ComputeBoxFromCursor(
        *p0, *p1, *height_cursor, center_mode != 0);
    return CopyBoxResult(res, out_result);
}

CAD_API int32_t cad_cmd_box_bounds_from_height(
    const Vec3* p0, const Vec3* p1, double height,
    int32_t center_mode,
    CadBoxBoundsResult* out_result)
{
    if (!p0 || !p1 || !out_result) return 0;
    auto res = MyCAD::Commands::BoxGeometryBuilder::ComputeBoxFromHeight(
        *p0, *p1, height, center_mode != 0);
    return CopyBoxResult(res, out_result);
}

CAD_API int32_t cad_cmd_box_cube_bounds(
    const Vec3* p0, double side,
    int32_t center_mode,
    CadBoxBoundsResult* out_result)
{
    if (!p0 || !out_result) return 0;
    auto res = MyCAD::Commands::BoxGeometryBuilder::ComputeCube(
        *p0, side, center_mode != 0);
    return CopyBoxResult(res, out_result);
}

CAD_API float cad_cmd_box_height_from_ray(
    const Vec3* anchor_xy, float base_z,
    const Vec3* ray_origin, const Vec3* ray_dir)
{
    if (!anchor_xy || !ray_origin || !ray_dir) return 0.0f;
    return MyCAD::Commands::BoxGeometryBuilder::ComputeHeightFromRay(
        *anchor_xy, base_z, *ray_origin, *ray_dir);
}

CAD_API int32_t cad_cmd_rect_build_vertices(
    float x0, float y0, float x1, float y1,
    double fillet_radius, double chamfer_d1, double chamfer_d2,
    float* out_x, float* out_y, double* out_bulge, int32_t max_count)
{
    return MyCAD::Commands::PolylineBuilder::BuildRectangleVertices(
        x0, y0, x1, y1, fillet_radius, chamfer_d1, chamfer_d2, out_x, out_y, out_bulge, max_count);
}

} // extern "C"
