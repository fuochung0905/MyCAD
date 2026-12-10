// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <cstdarg>
#include <cwchar>

#define ACRX_CMD_MODAL        0x00000000
#define ACRX_CMD_TRANSPARENT  0x00000001
#define ACRX_CMD_USEPICKSET   0x00000002

typedef void (*AcRxFunctionPtr)();

namespace AcRx {
    enum AppMsgCode {
        kNullMsg      = 0,
        kInitAppMsg   = 1,
        kUnloadAppMsg = 2,
        kLoadDwgMsg   = 3,
        kUnloadDwgMsg = 4
    };

    enum AppRetCode {
        kRetOK    = 0,
        kRetError = 1
    };
}

extern "C" {
    typedef void (*MyCadArxPrintFn)(const wchar_t* message);
    typedef void (*MyCadArxAddCommandFn)(const wchar_t* groupName, const wchar_t* globalName, const wchar_t* localName, int commandFlags, AcRxFunctionPtr fn);
    typedef void (*MyCadArxRemoveGroupFn)(const wchar_t* groupName);
    typedef void (*MyCadArxAddLineFn)(double x1, double y1, double z1, double x2, double y2, double z2);
    typedef void (*MyCadArxAddCircleFn)(double cx, double cy, double cz, double radius);
    typedef void (*MyCadArxAddBoxFn)(double ox, double oy, double oz, double dx, double dy, double dz);

    CAD_API void mycad_arx_set_host_callbacks(
        MyCadArxPrintFn printFn,
        MyCadArxAddCommandFn addCmdFn,
        MyCadArxRemoveGroupFn removeGroupFn,
        MyCadArxAddLineFn addLineFn,
        MyCadArxAddCircleFn addCircleFn,
        MyCadArxAddBoxFn addBoxFn
    );

    CAD_API void mycad_arx_print(const wchar_t* message);
    CAD_API void mycad_arx_add_command(const wchar_t* groupName, const wchar_t* globalName, const wchar_t* localName, int commandFlags, AcRxFunctionPtr fn);
    CAD_API void mycad_arx_remove_group(const wchar_t* groupName);
    CAD_API void mycad_arx_add_line(double x1, double y1, double z1, double x2, double y2, double z2);
    CAD_API void mycad_arx_add_circle(double cx, double cy, double cz, double radius);
    CAD_API void mycad_arx_add_box(double ox, double oy, double oz, double dx, double dy, double dz);
}

inline void acutPrintf(const wchar_t* fmt, ...) {
    if (!fmt) return;
    wchar_t buf[2048];
    va_list args;
    va_start(args, fmt);
    vswprintf(buf, sizeof(buf) / sizeof(wchar_t), fmt, args);
    va_end(args);
    mycad_arx_print(buf);
}

class AcEdCommandStack {
public:
    void addCommand(
        const wchar_t* cmdGroupName,
        const wchar_t* cmdGlobalName,
        const wchar_t* cmdLocalName,
        int commandFlags,
        AcRxFunctionPtr functionAddr)
    {
        mycad_arx_add_command(cmdGroupName, cmdGlobalName, cmdLocalName, commandFlags, functionAddr);
    }

    void removeGroup(const wchar_t* groupName) {
        mycad_arx_remove_group(groupName);
    }
};

inline AcEdCommandStack* mycad_get_regcmds() {
    static AcEdCommandStack instance;
    return &instance;
}

#define acedRegCmds (mycad_get_regcmds())
