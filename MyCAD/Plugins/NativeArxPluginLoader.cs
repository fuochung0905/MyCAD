using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using MyCAD.CSharp.Ribbon;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Plugins
{
    /// <summary>
    /// Loads native C++ ObjectARX-style plugins (.dll / .arx) compiled against MyCAD SDK
    /// (mycad_arx.h + cad_core.lib), exposing acrxEntryPoint, acedRegCmds, and acutPrintf.
    /// </summary>
    internal static class NativeArxPluginLoader
    {
        private const int kInitAppMsg = 1;
        private const int kUnloadAppMsg = 2;

        [UnmanagedFunctionPointer(CallingConvention.Cdecl, CharSet = CharSet.Unicode)]
        private delegate void ArxPrintDelegate(string message);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl, CharSet = CharSet.Unicode)]
        private delegate void ArxAddCommandDelegate(string groupName, string globalName, string localName, int commandFlags, IntPtr fnPtr);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl, CharSet = CharSet.Unicode)]
        private delegate void ArxRemoveGroupDelegate(string groupName);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void ArxAddLineDelegate(double x1, double y1, double z1, double x2, double y2, double z2);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void ArxAddCircleDelegate(double cx, double cy, double cz, double radius);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void ArxAddBoxDelegate(double ox, double oy, double oz, double dx, double dy, double dz);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int AcrxEntryPointDelegate(int msg, IntPtr pkt);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void AcRxCommandDelegate();

        [DllImport("cad_core.dll", CallingConvention = CallingConvention.Cdecl)]
        private static extern void mycad_arx_set_host_callbacks(
            ArxPrintDelegate printFn,
            ArxAddCommandDelegate addCmdFn,
            ArxRemoveGroupDelegate removeGroupFn,
            ArxAddLineDelegate addLineFn,
            ArxAddCircleDelegate addCircleFn,
            ArxAddBoxDelegate addBoxFn);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern IntPtr LoadLibraryW(string lpLibFileName);

        [DllImport("kernel32.dll", CharSet = CharSet.Ansi, SetLastError = true)]
        private static extern IntPtr GetProcAddress(IntPtr hModule, string lpProcName);

        private static MainWindow? _host;
        private static bool _initialized;
        private static int _lastLoadedCmdCount;
        private static readonly List<IntPtr> _loadedModules = new();
        private static readonly Dictionary<string, List<string>> _groupCommands = new(StringComparer.OrdinalIgnoreCase);

        // Keep delegates alive for native callbacks
        private static ArxPrintDelegate? _printCb;
        private static ArxAddCommandDelegate? _addCmdCb;
        private static ArxRemoveGroupDelegate? _removeGroupCb;
        private static ArxAddLineDelegate? _addLineCb;
        private static ArxAddCircleDelegate? _addCircleCb;
        private static ArxAddBoxDelegate? _addBoxCb;

        public static void InitializeHost(MainWindow host)
        {
            _host = host;
            if (_initialized) return;
            _initialized = true;

            _printCb = msg =>
            {
                if (_host == null || string.IsNullOrEmpty(msg)) return;
                foreach (var line in msg.Replace("\r\n", "\n").Split('\n'))
                {
                    if (!string.IsNullOrWhiteSpace(line))
                        _host.Dispatcher.Invoke(() => _host.Log($"> {line.TrimEnd()}"));
                }
            };

            _addCmdCb = (groupName, globalName, localName, flags, fnPtr) =>
            {
                if (_host == null || string.IsNullOrWhiteSpace(globalName) || fnPtr == IntPtr.Zero) return;
                string cmd = globalName.Trim().ToUpperInvariant();
                var cmdFn = Marshal.GetDelegateForFunctionPointer<AcRxCommandDelegate>(fnPtr);

                _host.RegisterCommand(cmd, h =>
                {
                    try
                    {
                        cmdFn();
                    }
                    catch (Exception ex)
                    {
                        h.Log($"> [{cmd}] Native C++ ERROR: {ex.Message}");
                    }
                });

                if (!_groupCommands.TryGetValue(groupName ?? "DEFAULT", out var list))
                {
                    list = new List<string>();
                    _groupCommands[groupName ?? "DEFAULT"] = list;
                }
                list.Add(cmd);
                _lastLoadedCmdCount++;
                _host.Log($"> [ARX] Registered C++ command '{cmd}' (group '{groupName}').");
            };

            _removeGroupCb = groupName =>
            {
                if (!string.IsNullOrWhiteSpace(groupName))
                    _groupCommands.Remove(groupName);
            };

            _addLineCb = (x1, y1, z1, x2, y2, z2) =>
            {
                if (_host == null) return;
                _host.Dispatcher.Invoke(() =>
                {
                    var p1 = new Vec3CLI { X = (float)x1, Y = (float)y1, Z = (float)z1 };
                    var p2 = new Vec3CLI { X = (float)x2, Y = (float)y2, Z = (float)z2 };
                    _host.AddCompatAcDbEntity("ArxLine", "Line", new AcDbLineCLI(p1, p2));
                });
            };

            _addCircleCb = (cx, cy, cz, radius) =>
            {
                if (_host == null) return;
                _host.Dispatcher.Invoke(() =>
                {
                    var c = new Vec3CLI { X = (float)cx, Y = (float)cy, Z = (float)cz };
                    _host.AddCompatAcDbEntity("ArxCircle", "Circle", new AcDbCircleCLI(c, radius));
                });
            };

            _addBoxCb = (ox, oy, oz, dx, dy, dz) =>
            {
                if (_host == null) return;
                _host.Dispatcher.Invoke(() =>
                {
                    var solid = AcDb3dSolidCLI.CreateBox((float)dx, (float)dy, (float)dz);
                    _host.AddCompatAcDbEntity("ArxBox", "Box", solid, (float)ox, (float)oy, (float)oz);
                });
            };

            mycad_arx_set_host_callbacks(_printCb, _addCmdCb, _removeGroupCb, _addLineCb, _addCircleCb, _addBoxCb);
        }

        public static bool TryLoadNativePlugin(string dllPath, IPluginHost host, out int registeredCount)
        {
            registeredCount = 0;
            if (host is MainWindow mw)
                InitializeHost(mw);

            IntPtr hMod = LoadLibraryW(dllPath);
            if (hMod == IntPtr.Zero)
                return false;

            IntPtr proc = GetProcAddress(hMod, "acrxEntryPoint");
            if (proc == IntPtr.Zero)
                return false;

            _loadedModules.Add(hMod);
            _lastLoadedCmdCount = 0;

            var entry = Marshal.GetDelegateForFunctionPointer<AcrxEntryPointDelegate>(proc);
            int ret = entry(kInitAppMsg, IntPtr.Zero);
            registeredCount = _lastLoadedCmdCount;
            host.Log($"> [ARX] Loaded native C++ plugin '{Path.GetFileName(dllPath)}' (ret={ret}, commands={registeredCount}).");
            return true;
        }
    }
}
