#pragma once

// ============================================================================
// MyCAD native Graphics System (Gs) - OpenGL vectorizer
//
// Kien truc va hang so dong bo voi ODA Kernel 26.12 SP1
// (Kernel/Include/Gs/Gs.h, GsModel.h, GsViewImpl.h):
//
//   GsDevice  ~ OdGsDevice  : HWND/HDC/HGLRC, onSize, background, invalidate/update
//   GsView    ~ OdGsView    : setView(position,target,up,fieldW,fieldH,projection),
//                             lensLength (mac dinh 50mm, focal = calcFocalLength),
//                             RenderMode, front/back clip, dolly/roll/orbit/zoom/pan,
//                             zoomExtents(min,max), zoomWindow(NDC), pointInView,
//                             extentsInView, getNumPixelsInUnitSquare,
//                             select(kWindow/kCrossing/kFence/kWPoly/kCPoly/kPoint)
//   GsModel   ~ OdGsModel   : RenderType (kUserBg1..kUserFg3), onAdded/onModified/
//                             onErased, highlight, hide, setSelectable,
//                             setEnableViewExtentsCalculation, setRenderModeOverride
//   GsNode    ~ OdGsNode    : cache vector hoa (4 LOD + flat-shaded lazy) + extents
//
// Handle "ctx" tu gs_view_create() = 1 device + 1 view. Nhieu view co the dung
// chung 1 model (gs_view_set_model) nhu OdGsModel trong ODA.
//
// Don vi goc: ham *_deg dung do (API MyCAD cu); ham ten theo ODA
// (gs_view_orbit_camera, gs_view_pan_camera, gs_view_roll_rad) dung radian.
// ============================================================================

#include "cad_types.h"

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

extern "C" {

// ---------------------------------------------------------------------------
// OdGsModel::RenderType - gia tri trung voi ODA
// ---------------------------------------------------------------------------
enum GsRenderType : int32_t {
    GS_RENDER_USER_BG1            = -3,  // kUserBg1: nen, khong Z-buffer
    GS_RENDER_USER_BG2            = -2,  // kUserBg2: nen, Z-buffer rieng
    GS_RENDER_USER_BG3            = -1,  // kUserBg3: nen, dung Z-buffer chinh
    GS_RENDER_MAIN                = 0,   // kMain
    GS_RENDER_SPRITE              = 1,   // kSprite: Z-buffer phu
    GS_RENDER_DIRECT              = 2,   // kDirect
    GS_RENDER_HIGHLIGHT           = 3,   // kHighlight: bo Z-buffer
    GS_RENDER_HIGHLIGHT_SELECTION = 4,   // kHighlightSelection: bo Z, kieu highlight
    GS_RENDER_DIRECT_TOPMOST      = 5,   // kDirectTopmost: tren cung, bo Z
    GS_RENDER_CONTRAST            = 6,   // kContrast
    GS_RENDER_USER_FG1            = 7,   // kUserFg1: Z chinh
    GS_RENDER_USER_FG2            = 8,   // kUserFg2: Z rieng
    GS_RENDER_USER_FG3            = 9,   // kUserFg3: khong Z
    GS_RENDER_USER_BG             = GS_RENDER_USER_BG3   // alias tuong thich
};

// ---------------------------------------------------------------------------
// OdGsView::SelectionMode - gia tri trung voi ODA (+ AUTO la mo rong MyCAD)
// ---------------------------------------------------------------------------
enum GsSelectMode : int32_t {
    GS_SELECT_WINDOW     = 0,    // kWindow   : 2 diem, bao tron
    GS_SELECT_CROSSING   = 1,    // kCrossing : 2 diem, bao tron hoac cat
    GS_SELECT_FENCE      = 2,    // kFence    : >=2 diem, polyline cat
    GS_SELECT_WPOLY      = 3,    // kWPoly    : >=3 diem, da giac bao tron
    GS_SELECT_CPOLY      = 4,    // kCPoly    : >=3 diem, da giac bao tron hoac cat
    GS_SELECT_POINT      = 16,   // kPoint    : 1 doi tuong tren cung
    GS_SELECT_POINT_LAST = 17,   // kPointLast
    GS_SELECT_AUTO       = 32    // MyCAD: trai->phai = Window, phai->trai = Crossing, click = Point
};

// ---------------------------------------------------------------------------
// OdGsView::RenderMode - gia tri trung voi ODA
// ---------------------------------------------------------------------------
enum GsRenderMode : int32_t {
    GS_RM_2D_OPTIMIZED              = 0,
    GS_RM_WIREFRAME                 = 1,
    GS_RM_HIDDEN_LINE               = 2,
    GS_RM_FLAT_SHADED               = 3,
    GS_RM_GOURAUD_SHADED            = 4,
    GS_RM_FLAT_SHADED_WITH_WIRE     = 5,
    GS_RM_GOURAUD_SHADED_WITH_WIRE  = 6,
    GS_RM_NONE                      = 7     // kNone (khong override)
};

enum GsMatrixKind : int32_t {
    GS_MATRIX_VIEWING         = 0,   // World -> Eye
    GS_MATRIX_PROJECTION      = 1,   // Eye -> NDC
    GS_MATRIX_SCREEN          = 2,   // NDC -> pixel (goc tren-trai, y xuong)
    GS_MATRIX_WORLD_TO_DEVICE = 3    // World -> pixel
};

// Ket qua cua selection reactor (OdGsSelectionReactor)
enum GsSelectionReactorResult : int32_t {
    GS_SEL_CONTINUE = 0,             // kContinue
    GS_SEL_BREAK    = 1,             // kBreak
    GS_SEL_SKIP     = 2              // kSkipDrawable
};
// Goi cho moi node duoc chon; tra ve GsSelectionReactorResult
typedef int32_t (*GsSelectionReactorFn)(void* user, int32_t node_index);

// ---------------------------------------------------------------------------
// API cu (giu nguyen chu ky)
// ---------------------------------------------------------------------------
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
CAD_API void gs_view_render(void* ctx);   // = OdGsDevice::update(): ve dong bo ngay

// ---------------------------------------------------------------------------
// Device (OdGsDevice)
// ---------------------------------------------------------------------------
CAD_API void gs_view_invalidate(void* ctx);
CAD_API void gs_view_set_background_color(void* ctx, uint32_t rgb);  // 0xRRGGBB
CAD_API uint32_t gs_view_get_background_color(void* ctx);
CAD_API void gs_view_set_grid_visible(void* ctx, int32_t visible);

// ---------------------------------------------------------------------------
// Render mode (OdGsView::setMode / mode)
// ---------------------------------------------------------------------------
CAD_API void gs_view_set_render_mode(void* ctx, int32_t mode);       // GsRenderMode
CAD_API int32_t gs_view_get_render_mode(void* ctx);

// ---------------------------------------------------------------------------
// Camera (OdGsView)
//   pos/target/up: float[3]. field_w/field_h: kich thuoc mat chieu tai target.
//   perspective: 0 = kParallel, 1 = kPerspective. Phoi canh tinh theo lensLength
//   (nhu ODA), khoang cach position-target chi quyet dinh huong nhin.
// ---------------------------------------------------------------------------
CAD_API void gs_view_set_view(void* ctx, const float* pos, const float* target, const float* up,
                              float field_w, float field_h, int32_t perspective);
CAD_API void gs_view_get_view(void* ctx, float* out_pos, float* out_target, float* out_up,
                              float* out_field_w, float* out_field_h, int32_t* out_perspective);
CAD_API void gs_view_set_perspective(void* ctx, int32_t perspective);
CAD_API int32_t gs_view_is_perspective(void* ctx);
CAD_API void gs_view_set_lens_length(void* ctx, float lens_mm);      // OdGsView::setLensLength
CAD_API float gs_view_get_lens_length(void* ctx);
CAD_API float gs_view_get_focal_length(void* ctx);                   // OdGsViewImpl::focalLength

// Front/back clip (OdGsView::setEnableFrontClip/setFrontClip...). Khoang cach
// tinh tu target theo eye vector (duong = ve phia camera).
CAD_API void gs_view_set_front_clip(void* ctx, int32_t enable, float distance);
CAD_API void gs_view_set_back_clip(void* ctx, int32_t enable, float distance);
CAD_API void gs_view_get_clip(void* ctx, int32_t* out_front_on, float* out_front,
                              int32_t* out_back_on, float* out_back);

// Dieu huong kieu MyCAD (pixel / do)
CAD_API void gs_view_zoom(void* ctx, float factor);                              // >1 phong to
CAD_API void gs_view_zoom_at(void* ctx, int32_t screen_x, int32_t screen_y, float factor);
CAD_API void gs_view_zoom_window(void* ctx, int32_t x0, int32_t y0, int32_t x1, int32_t y1);
CAD_API void gs_view_pan_pixels(void* ctx, int32_t dx, int32_t dy);
CAD_API void gs_view_dolly(void* ctx, float eye_dx, float eye_dy, float eye_dz); // he Eye (+Z ve nguoi xem)
CAD_API void gs_view_orbit(void* ctx, float yaw_delta_deg, float pitch_delta_deg); // turntable quanh Z the gioi
CAD_API void gs_view_roll(void* ctx, float angle_deg);

// Dieu huong dung nghia ODA (radian)
CAD_API void gs_view_orbit_camera(void* ctx, float x_orbit_rad, float y_orbit_rad); // OdGsView::orbit
CAD_API void gs_view_pan_camera(void* ctx, float x_pan_rad, float y_pan_rad);       // OdGsView::pan
CAD_API void gs_view_roll_rad(void* ctx, float roll_rad);                           // OdGsView::roll
CAD_API void gs_view_zoom_extents_box(void* ctx, const float* min3, const float* max3); // zoomExtents(min,max)
CAD_API void gs_view_zoom_window_ndc(void* ctx, float ll_x, float ll_y, float ur_x, float ur_y); // [0..1], y len

// Truy van hien thi
CAD_API int32_t gs_view_point_in_view(void* ctx, float x, float y, float z);
CAD_API int32_t gs_view_extents_in_view(void* ctx, const float* min3, const float* max3);
CAD_API void gs_view_get_num_pixels_in_unit_square(void* ctx, float x, float y, float z,
                                                   float* out_px, float* out_py);

// ---------------------------------------------------------------------------
// Ma tran & toa do (column-major, dung truc tiep voi glLoadMatrixf)
// ---------------------------------------------------------------------------
CAD_API void gs_view_get_matrix(void* ctx, int32_t kind, float* out16);
CAD_API int32_t gs_view_world_to_screen(void* ctx, float x, float y, float z, float* out_sx, float* out_sy);
CAD_API void gs_view_screen_to_world_ray(void* ctx, int32_t screen_x, int32_t screen_y,
                                         float* out_origin3, float* out_dir3);

// ---------------------------------------------------------------------------
// Selection (OdGsView::select)
// ---------------------------------------------------------------------------
// 2 diem (rect) hoac 1 diem; mode = GsSelectMode. Tra ve so node duoc chon.
CAD_API int32_t gs_view_select(void* ctx, int32_t x0, int32_t y0, int32_t x1, int32_t y1,
                               int32_t mode, int32_t append);
// N diem pixel xy[2*n] cho kFence / kWPoly / kCPoly (va kWindow/kCrossing/kPoint).
CAD_API int32_t gs_view_select_points(void* ctx, const int32_t* xy, int32_t n_points,
                                      int32_t mode, int32_t append);
// Giong OdGsView::select(pts, n, reactor, mode): KHONG doi highlight, chi bao node
// qua reactor (vd. OSnap, hover). Tra ve so node da bao.
CAD_API int32_t gs_view_select_reactor(void* ctx, const int32_t* xy, int32_t n_points, int32_t mode,
                                       GsSelectionReactorFn reactor, void* user);
CAD_API int32_t gs_view_get_selected_count(void* ctx);
CAD_API int32_t gs_view_get_selected_indices(void* ctx, int32_t* out_indices, int32_t max_count);
CAD_API void gs_view_clear_selection(void* ctx);

// ---------------------------------------------------------------------------
// Model (OdGsModel) - dem tham chieu, dung chung giua nhieu view
// ---------------------------------------------------------------------------
CAD_API void* gs_model_create(int32_t render_type);                   // GsRenderType
CAD_API void gs_model_release(void* model);
CAD_API int32_t gs_model_add_mesh(                                    // onAdded -> index
    void* model,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz);
CAD_API int32_t gs_model_update_mesh(                                 // onModified
    void* model, int32_t index,
    const Vec3* vertices, int32_t vert_count,
    const Vec3* normals,
    const TriIndices* triangles, int32_t tri_count,
    const EdgeIndices* edges, int32_t edge_count,
    float ox, float oy, float oz);
CAD_API int32_t gs_model_erase(void* model, int32_t index);           // onErased
CAD_API void gs_model_clear(void* model);
CAD_API int32_t gs_model_get_count(void* model);
CAD_API int32_t gs_model_get_extents(void* model, float* out_min3, float* out_max3);
CAD_API void gs_model_highlight(void* model, int32_t index, int32_t on);
CAD_API void gs_model_hide(void* model, int32_t index, int32_t hide);
CAD_API void gs_model_invalidate(void* model);                         // kInvalidateAll
CAD_API int32_t gs_model_get_render_type(void* model);
CAD_API void gs_model_set_render_type(void* model, int32_t render_type);          // setRenderType
CAD_API void gs_model_set_selectable(void* model, int32_t selectable);            // setSelectable
CAD_API int32_t gs_model_is_selectable(void* model);
CAD_API void gs_model_set_view_extents_calculation(void* model, int32_t enable);  // setEnableViewExtentsCalculation
CAD_API void gs_model_set_render_mode_override(void* model, int32_t mode);        // setRenderModeOverride (GS_RM_NONE = tat)
CAD_API int32_t gs_model_get_render_mode_override(void* model);
CAD_API void gs_model_set_node_color(void* model, int32_t index, uint32_t rgb, int32_t use_color); // ~setTrueColor

CAD_API void gs_view_set_model(void* ctx, void* model);
CAD_API void* gs_view_get_model(void* ctx);
CAD_API void gs_view_add_model(void* ctx, void* model);
CAD_API void gs_view_erase_model(void* ctx, void* model);

} // extern "C"
