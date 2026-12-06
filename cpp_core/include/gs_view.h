#pragma once

#include "cad_types.h"

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

extern "C" {

CAD_API void* gs_view_create(void* parent_hwnd, int32_t width, int32_t height);
CAD_API void gs_view_destroy(void* ctx);
CAD_API void* gs_view_get_hwnd(void* ctx);
CAD_API void gs_view_resize(void* ctx, int32_t width, int32_t height);
CAD_API void gs_view_clear(void* ctx);
CAD_API void gs_view_set_mesh(
    void* ctx,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count);
CAD_API void gs_view_add_mesh(
    void* ctx,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz);
CAD_API void gs_view_set_visual_style(void* ctx, int32_t style);
CAD_API int32_t gs_view_get_visual_style(void* ctx);
CAD_API void gs_view_set_camera(void* ctx, float yaw_deg, float pitch_deg);
CAD_API void gs_view_get_camera(void* ctx, float* out_yaw_deg, float* out_pitch_deg);
CAD_API void gs_view_set_view_preset(void* ctx, int32_t preset);
CAD_API void gs_view_set_selection_mode(void* ctx, int32_t enabled);
CAD_API int32_t gs_view_get_selected_index(void* ctx);
CAD_API void gs_view_set_selected_index(void* ctx, int32_t index);
CAD_API int32_t gs_view_pick_at(void* ctx, int32_t screen_x, int32_t screen_y);
CAD_API void gs_view_set_auto_lod(void* ctx, int32_t enabled);
CAD_API void gs_view_set_lod_debug_colors(void* ctx, int32_t enabled);
CAD_API void gs_view_get_lod_stats(void* ctx, int32_t* out_lod0, int32_t* out_lod1, int32_t* out_lod2, int32_t* out_lod3);
CAD_API void gs_view_get_cursor_info(
    void* ctx,
    int32_t* out_screen_x, int32_t* out_screen_y,
    float* out_world_x, float* out_world_y, float* out_world_z,
    int32_t* out_snap_type,
    float* out_snap_x, float* out_snap_y, float* out_snap_z);
CAD_API void gs_view_zoom_extents(void* ctx);
CAD_API void gs_view_render(void* ctx);

} // extern "C"
