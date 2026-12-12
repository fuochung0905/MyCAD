// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include "occt_solid_api.h"

extern "C" {

CAD_API const char* cad_core_get_version();

CAD_API int32_t cad_core_generate_box(
    float dx, float dy, float dz,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
);

CAD_API int32_t cad_core_generate_cylinder(
    float radius, float height, int32_t segments,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
);

CAD_API int32_t cad_core_generate_sphere(
    float radius, int32_t rings, int32_t sectors,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
);

CAD_API void cad_core_calculate_normals(
    const Vec3* vertices, int32_t vertex_count,
    const TriIndices* triangles, int32_t triangle_count,
    Vec3* out_normals
);

CAD_API void cad_core_compute_aabb(
    const Vec3* vertices, int32_t vertex_count,
    const Vec3* position,
    AABB* out_aabb
);

CAD_API int32_t cad_core_raycast_mesh(
    const Ray3D* ray,
    const Vec3* obj_pos,
    const Vec3* vertices, int32_t vertex_count,
    const TriIndices* triangles, int32_t triangle_count,
    const AABB* cached_aabb,
    HitResult* out_result
);

CAD_API void cad_core_accumulate_extents(
    const AABB* aabbs, int32_t count,
    AABB* out_scene_extents
);

CAD_API int32_t cad_core_test_window_selection(
    const float* screen_pts_xy, int32_t point_count,
    float rect_left, float rect_top, float rect_right, float rect_bottom
);

CAD_API int32_t cad_core_test_crossing_selection(
    const float* screen_pts_xy, int32_t point_count,
    const EdgeIndices* edges, int32_t edge_count,
    float rect_left, float rect_top, float rect_right, float rect_bottom
);

CAD_API int32_t cad_core_cluster_mesh(
    const Vec3* in_vertices, int32_t in_vert_count,
    const TriIndices* in_triangles, int32_t in_tri_count,
    float grid_size,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count
);

CAD_API void cad_core_batch_translate(
    Vec3* vertices, int32_t vertex_count,
    float dx, float dy, float dz
);

CAD_API void cad_core_batch_rotate(
    Vec3* vertices, int32_t vertex_count,
    const Vec3* pivot, const Vec3* axis, float angle_rad
);

CAD_API void cad_core_batch_scale(
    Vec3* vertices, int32_t vertex_count,
    const Vec3* pivot, float sx, float sy, float sz
);

CAD_API void cad_core_free_buffer(void* ptr);

// --- LibreCAD Geometry Math & Snap C-API Ports ---

CAD_API int32_t cad_math_intersect_line_line(
    const Vec3* p1, const Vec3* p2,
    const Vec3* p3, const Vec3* p4,
    int32_t segment_only,
    Vec3* out_intersection,
    float tolerance
);

CAD_API int32_t cad_math_intersect_line_circle(
    const Vec3* p1, const Vec3* p2,
    const Vec3* center, float radius,
    int32_t segment_only,
    Vec3* out_pt1, Vec3* out_pt2,
    float tolerance
);

CAD_API int32_t cad_math_intersect_circle_circle(
    const Vec3* c1, float r1,
    const Vec3* c2, float r2,
    Vec3* out_pt1, Vec3* out_pt2,
    float tolerance
);

CAD_API void cad_math_nearest_point_on_line(
    const Vec3* pt, const Vec3* l1, const Vec3* l2,
    int32_t clamp_to_segment,
    Vec3* out_proj, float* out_dist_sq
);

CAD_API int32_t cad_math_calculate_fillet(
    const Vec3* l1_p1, const Vec3* l1_p2,
    const Vec3* l2_p1, const Vec3* l2_p2,
    float radius,
    FilletResult* out_result
);

CAD_API int32_t cad_math_calculate_chamfer(
    const Vec3* l1_p1, const Vec3* l1_p2,
    const Vec3* l2_p1, const Vec3* l2_p2,
    float dist1, float dist2,
    ChamferResult* out_result
);

CAD_API double cad_math_eval_expression(
    const char* expression,
    int32_t* out_ok
);

CAD_API int32_t cad_snap_find_best_snap(
    const Vec3* cursor_world,
    float aperture_world_dist,
    uint32_t active_snap_mask,
    const LineSegment3D* lines, int32_t line_count,
    const CircleData3D* circles, int32_t circle_count,
    const Vec3* ref_point,
    CadSnapResult* out_result
);

CAD_API int32_t cad_cmd_arc_from_3points(
    const Vec3* p1, const Vec3* p2, const Vec3* p3,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad
);

CAD_API int32_t cad_cmd_arc_from_center_start_end(
    const Vec3* center, const Vec3* start, const Vec3* end_or_cursor,
    int32_t reverse_direction,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad
);

CAD_API int32_t cad_cmd_arc_from_start_end_radius(
    const Vec3* start, const Vec3* end, double radius,
    int32_t reverse_direction,
    Vec3* out_center, float* out_radius,
    float* out_start_rad, float* out_end_rad
);

CAD_API void cad_cmd_rotate_2d(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y,
    float base_x, float base_y,
    double angle_deg
);

CAD_API int32_t cad_cmd_mirror_2d(
    const float* src_vertices, float* dst_vertices, int32_t float_count,
    float offset_x, float offset_y,
    float p1_x, float p1_y, float p2_x, float p2_y
);

CAD_API void cad_cmd_scale_3d(
    float* vertices, int32_t float_count,
    float offset_x, float offset_y, float offset_z,
    float base_x, float base_y, float base_z,
    float factor
);

CAD_API int32_t cad_cmd_array_rect_offsets(
    int32_t rows, int32_t cols,
    float row_spacing, float col_spacing,
    float* out_dx, float* out_dy, int32_t max_count
);

CAD_API int32_t cad_cmd_cmdline_resolve_alias(
    const char* raw_cmd,
    char* out_buf, int32_t out_cap
);

CAD_API void cad_cmd_cmdline_apply_ortho(
    float base_x, float base_y, float base_z,
    float raw_x, float raw_y, float raw_z,
    float* out_x, float* out_y, float* out_z
);

CAD_API int32_t cad_cmd_cmdline_parse_point(
    const char* input,
    float* out_x, float* out_y, float* out_z
);

CAD_API int32_t cad_cmd_cmdline_resolve_point(
    const char* input,
    int32_t has_base,
    float base_x, float base_y, float base_z,
    float cursor_x, float cursor_y, float cursor_z,
    int32_t ortho_enabled,
    float* out_x, float* out_y, float* out_z
);

CAD_API double cad_cmd_polyline_tangent_bulge(
    int32_t has_prev_segment,
    float prev_x, float prev_y,
    float start_x, float start_y,
    float end_x, float end_y,
    int32_t reverse_direction
);

CAD_API double cad_cmd_polyline_angle_bulge(double included_angle_deg);

CAD_API double cad_cmd_polyline_direction_bulge(
    float start_x, float start_y,
    float dir_x, float dir_y,
    float end_x, float end_y,
    int32_t reverse_direction
);

CAD_API double cad_cmd_polyline_radius_bulge(
    float start_x, float start_y,
    float end_x, float end_y,
    double radius,
    int32_t reverse_direction
);

CAD_API double cad_cmd_polyline_second_pt_bulge(
    float start_x, float start_y,
    float second_x, float second_y,
    float end_x, float end_y
);

CAD_API double cad_cmd_polyline_center_bulge(
    float start_x, float start_y,
    float center_x, float center_y,
    float end_x, float end_y,
    int32_t reverse_direction
);

CAD_API void cad_cmd_polyline_center_endpoint(
    float start_x, float start_y,
    float center_x, float center_y,
    float cursor_x, float cursor_y, float z,
    float* out_x, float* out_y, float* out_z
);

CAD_API void cad_cmd_polyline_length_continuation(
    int32_t has_prev_segment,
    float prev_x, float prev_y,
    float last_x, float last_y, float last_z,
    double length,
    float* out_x, float* out_y, float* out_z
);

// --- BOX Command (C++ Geometry) ---
typedef struct CadBoxBoundsResult {
    int32_t is_3d;
    float min_x, min_y, min_z;
    float max_x, max_y, max_z;
    float center_x, center_y, center_z;
    float dx, dy, dz;
} CadBoxBoundsResult;

CAD_API int32_t cad_cmd_box_base_bounds(
    const Vec3* p0, const Vec3* p1_or_cursor,
    int32_t center_mode, int32_t cube_mode,
    CadBoxBoundsResult* out_result
);

CAD_API int32_t cad_cmd_box_bounds_from_cursor(
    const Vec3* p0, const Vec3* p1, const Vec3* height_cursor,
    int32_t center_mode,
    CadBoxBoundsResult* out_result
);

CAD_API int32_t cad_cmd_box_bounds_from_height(
    const Vec3* p0, const Vec3* p1, double height,
    int32_t center_mode,
    CadBoxBoundsResult* out_result
);

CAD_API int32_t cad_cmd_box_cube_bounds(
    const Vec3* p0, double side,
    int32_t center_mode,
    CadBoxBoundsResult* out_result
);

CAD_API float cad_cmd_box_height_from_ray(
    const Vec3* anchor_xy, float base_z,
    const Vec3* ray_origin, const Vec3* ray_dir
);

CAD_API int32_t cad_cmd_rect_build_vertices(
    float x0, float y0, float x1, float y1,
    double fillet_radius, double chamfer_d1, double chamfer_d2,
    float* out_x, float* out_y, double* out_bulge, int32_t max_count
);

} // extern "C"
