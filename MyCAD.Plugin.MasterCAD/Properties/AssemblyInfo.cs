using Autodesk.AutoCAD.Runtime;
using MasterCAD;

// Đăng ký entry point: host MyCAD sẽ gọi MasterCADApp.Initialize() khi NETLOAD.
[assembly: ExtensionApplication(typeof(MasterCADApp))]

// Khai báo class chứa [CommandMethod] (chuẩn AutoCAD-style, giúp host quét nhanh hơn).
[assembly: CommandClass(typeof(Commands))]
