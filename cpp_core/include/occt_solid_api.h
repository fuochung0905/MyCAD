// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"

extern "C" {

CAD_API void* cad_occt_create_box(double dx, double dy, double dz);
CAD_API void* cad_occt_create_cylinder(double radius, double height);
CAD_API void* cad_occt_create_cone(double bottom_radius, double top_radius, double height);
CAD_API void* cad_occt_create_sphere(double radius);
CAD_API void* cad_occt_create_wedge(double dx, double dy, double dz);

CAD_API void* cad_occt_extrude_polygon(const double* pts_xy, int32_t count, double z, double height);
CAD_API void* cad_occt_extrude_circle(double cx, double cy, double cz, double radius, double height);
CAD_API void* cad_occt_revolve_polygon(const double* pts_xy, int32_t count, double z, const double* axis_pt, const double* axis_dir, double angle_rad);

// op: 0 = Unite, 1 = Cut (Subtract), 2 = Common (Intersect)
CAD_API void* cad_occt_boolean(void* shape_a, void* shape_b, int32_t op);
CAD_API void* cad_occt_transform(void* shape, const double* mat4x4_row_major);
// Profile edge records contain 12 doubles: kind, start[3], end[3], midpoint[3], padding[2].
// A circle record uses center[3], normal[3], radius, then padding in place of the points.
CAD_API int32_t cad_occt_make_regions(const double* edges, int32_t count, void*** regions);
CAD_API void* cad_occt_extrude_region(void* shape, const double* direction, double taper);
CAD_API void* cad_occt_revolve_region(void* shape, const double* origin, const double* axis, double angle);
CAD_API void* cad_occt_solid_from_mesh(const double* vertices, int32_t vertex_count, const int32_t* faces, int32_t face_size, int32_t optimize);
// Mode is 0 for the section, 1 for the positive half and -1 for the negative half.
CAD_API int32_t cad_occt_clip(void* shape, const double* origin, const double* normal, int32_t mode, void** result);
// At least 13 doubles are required for area/volume, centroid, bounds and plane normal.
CAD_API int32_t cad_occt_properties(void* shape, int32_t surface, double* values);
// Boundary records contain 16 doubles: kind, start[3], end[3], center[3], normal[3], radius, sweep, padding.
CAD_API int32_t cad_occt_region_edges(void* shape, double** records);
CAD_API void* cad_occt_clone(void* shape);
CAD_API void  cad_occt_free(void* shape);

CAD_API int32_t cad_occt_get_mass_props(
    void* shape,
    double* out_volume,
    double* out_cx,
    double* out_cy,
    double* out_cz,
    AABB* out_aabb
);

CAD_API int32_t cad_occt_tessellate(
    void* shape,
    float deflection,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
);

} // extern "C"
