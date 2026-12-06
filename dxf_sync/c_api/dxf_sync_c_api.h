#pragma once

#ifdef _WIN32
    #ifdef DXF_SYNC_EXPORTS
        #define DXF_SYNC_API __declspec(dllexport)
    #else
        #define DXF_SYNC_API __declspec(dllimport)
    #endif
#else
    #define DXF_SYNC_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

// Opaque handles
typedef void* CadDocHandle;

struct CadSyncStats {
    int unchangedCount;
    int modifiedCount;
    int addedCount;
    int deletedCount;
    int success;
};

DXF_SYNC_API CadDocHandle cad_sync_create_document(const char* docId, unsigned int revision);
DXF_SYNC_API void cad_sync_destroy_document(CadDocHandle handle);

DXF_SYNC_API int cad_sync_add_layer(CadDocHandle handle, const char* name, int color, int trueColor, const char* linetype);
DXF_SYNC_API int cad_sync_add_line(CadDocHandle handle, const char* guid, const char* layer, int color,
                                   double x1, double y1, double z1, double x2, double y2, double z2);
DXF_SYNC_API int cad_sync_add_circle(CadDocHandle handle, const char* guid, const char* layer, int color,
                                     double cx, double cy, double cz, double radius);
DXF_SYNC_API int cad_sync_add_arc(CadDocHandle handle, const char* guid, const char* layer, int color,
                                  double cx, double cy, double cz, double radius, double startAngle, double endAngle);

DXF_SYNC_API int cad_sync_export_dxf(CadDocHandle handle, const char* dxfPath, const char* manifestPath);
DXF_SYNC_API CadSyncStats cad_sync_import_and_diff(CadDocHandle handle, const char* dxfPath, const char* manifestPath, int conflictPolicy);

DXF_SYNC_API int cad_sync_get_object_count(CadDocHandle handle);

#ifdef __cplusplus
}
#endif
