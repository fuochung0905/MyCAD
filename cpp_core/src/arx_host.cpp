// -*- coding: utf-8 -*-
#include "mycad_arx.h"

namespace {
    MyCadArxPrintFn       g_printFn       = nullptr;
    MyCadArxAddCommandFn  g_addCmdFn      = nullptr;
    MyCadArxRemoveGroupFn g_removeGroupFn = nullptr;
    MyCadArxAddLineFn     g_addLineFn     = nullptr;
    MyCadArxAddCircleFn   g_addCircleFn   = nullptr;
    MyCadArxAddBoxFn      g_addBoxFn      = nullptr;
}

extern "C" {

CAD_API void mycad_arx_set_host_callbacks(
    MyCadArxPrintFn printFn,
    MyCadArxAddCommandFn addCmdFn,
    MyCadArxRemoveGroupFn removeGroupFn,
    MyCadArxAddLineFn addLineFn,
    MyCadArxAddCircleFn addCircleFn,
    MyCadArxAddBoxFn addBoxFn)
{
    g_printFn       = printFn;
    g_addCmdFn      = addCmdFn;
    g_removeGroupFn = removeGroupFn;
    g_addLineFn     = addLineFn;
    g_addCircleFn   = addCircleFn;
    g_addBoxFn      = addBoxFn;
}

CAD_API void mycad_arx_print(const wchar_t* message) {
    if (g_printFn && message) g_printFn(message);
}

CAD_API void mycad_arx_add_command(
    const wchar_t* groupName,
    const wchar_t* globalName,
    const wchar_t* localName,
    int commandFlags,
    AcRxFunctionPtr fn)
{
    if (g_addCmdFn) g_addCmdFn(groupName, globalName, localName, commandFlags, fn);
}

CAD_API void mycad_arx_remove_group(const wchar_t* groupName) {
    if (g_removeGroupFn) g_removeGroupFn(groupName);
}

CAD_API void mycad_arx_add_line(double x1, double y1, double z1, double x2, double y2, double z2) {
    if (g_addLineFn) g_addLineFn(x1, y1, z1, x2, y2, z2);
}

CAD_API void mycad_arx_add_circle(double cx, double cy, double cz, double radius) {
    if (g_addCircleFn) g_addCircleFn(cx, cy, cz, radius);
}

CAD_API void mycad_arx_add_box(double ox, double oy, double oz, double dx, double dy, double dz) {
    if (g_addBoxFn) g_addBoxFn(ox, oy, oz, dx, dy, dz);
}

}
