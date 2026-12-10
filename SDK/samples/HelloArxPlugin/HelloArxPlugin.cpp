// Sample C++ ObjectARX-style plugin for MyCAD
// Compile (x64 Native Tools Command Prompt):
//   cl /LD /std:c++17 /EHsc /I..\..\include HelloArxPlugin.cpp /link ..\..\lib\x64\cad_core.lib /OUT:HelloArxPlugin.arx

#include "mycad_arx.h"

static void CmdArxDemo() {
    acutPrintf(L"\n[HelloArxPlugin] Creating Line, Circle, and Box via C++ ARX API...");
    mycad_arx_add_line(0.0, 0.0, 0.0, 120.0, 80.0, 0.0);
    mycad_arx_add_circle(60.0, 40.0, 0.0, 35.0);
    mycad_arx_add_box(140.0, 0.0, 0.0, 50.0, 50.0, 30.0);
}

extern "C" __declspec(dllexport) AcRx::AppRetCode acrxEntryPoint(AcRx::AppMsgCode msg, void* pkt) {
    switch (msg) {
        case AcRx::kInitAppMsg:
            acedRegCmds->addCommand(L"MYCAD_ARX_SAMPLE", L"ARXDEMO", L"ARXDEMO", ACRX_CMD_MODAL, CmdArxDemo);
            acutPrintf(L"\n[HelloArxPlugin] Initialized! Type ARXDEMO to run.");
            break;
        case AcRx::kUnloadAppMsg:
            acedRegCmds->removeGroup(L"MYCAD_ARX_SAMPLE");
            break;
        default:
            break;
    }
    return AcRx::kRetOK;
}
