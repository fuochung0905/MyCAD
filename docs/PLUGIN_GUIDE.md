# Hướng Dẫn Viết Plugin .NET Cho MyCAD (MasterCAD-style) — Build DLL & NETLOAD

Tài liệu này hướng dẫn cách viết 1 project plugin CAD kiểu AutoCAD/MasterCAD, build ra file `.dll` rồi nạp vào **MyCAD** bằng lệnh `NETLOAD`. Project mẫu tham khảo: [`MyCAD.Plugin.MasterCAD/`](`../MyCAD.Plugin.MasterCAD/`) (build ra `MyCAD.Sample.MasterCAD.dll`).

---

## 1. Hình Tổng Quan

```mermaid
flowchart LR
    subgraph Plugin["Project Plugin (bạn viết)"]
        App["App.cs<br/>IExtensionApplication"]
        Cmds["Commands.cs<br/>[CommandMethod]"]
    end
    subgraph Compat["MyCAD.AutoCAD.Compat<br/>(shim API Autodesk.AutoCAD.*)"]
        Runtime["Runtime / DatabaseServices<br/>EditorInput / Windows"]
    end
    Plugin -- "ProjectReference" --> Compat
    Host["MyCAD.exe (host WPF)"] -- "dùng chung Compat" --> Compat
    Host <-. "NETLOAD / Plugins\ auto-load" .-> Plugin
```

- Plugin **chỉ** reference `MyCAD.AutoCAD.Compat` (shim API `Autodesk.AutoCAD.*`). **Không bao giờ** reference project `MyCAD.csproj` (đó là host).
- Host MyCAD nạp plugin qua `PluginManager.LoadFromAssembly()` — hỗ trợ `IExtensionApplication` + `[CommandMethod]` (chuẩn AutoCAD), `IMyCadPlugin`, và native `.arx`.
- Plugin compile gegen shim nên **chỉ chạy trong MyCAD**, không load được vào AutoCAD thật (identity assembly khác nhau).

## 2. Tạo Project Plugin Mới

`MyCAD.Plugin.XXX/MyCAD.Plugin.XXX.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0-windows</TargetFramework>
    <PlatformTarget>x64</PlatformTarget>
    <Platforms>x64</Platforms>
    <UseWPF>true</UseWPF>          <!-- cần vì Compat expose ImageSource/ICommand -->
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <AssemblyName>TenPlugin</AssemblyName>  <!-- build ra TenPlugin.dll -->
  </PropertyGroup>
  <ItemGroup>
    <!-- TRONG solution: reference project shim -->
    <ProjectReference Include="..\MyCAD.AutoCAD.Compat\MyCAD.AutoCAD.Compat.csproj" />
    <!-- NGOÀI solution: reference DLL đã publish
    <Reference Include="MyCAD.AutoCAD.Compat">
      <HintPath>..\SDK\bin\x64\MyCAD.AutoCAD.Compat.dll</HintPath>
      <Private>false</Private>
    </Reference>
    -->
  </ItemGroup>
</Project>
```

Nội dung code tối thiểu chỉ gồm 2 file:

### 2.1. Entry point: `App.cs` (IExtensionApplication)

```csharp
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.Runtime;
using Autodesk.Windows;

public sealed class MyPluginApp : IExtensionApplication
{
    public void Initialize()
    {
        // Ghi banner ra command line
        Application.DocumentManager.MdiActiveDocument?.Editor
            .WriteMessage("\n[MyPlugin] loaded!");

        // Thêm tab Ribbon (host tự mirror vào WPF Ribbon sau khi NETLOAD)
        var ribbon = ComponentManager.Ribbon!;
        var tab = new RibbonTab { Title = "MyPlugin", Id = "MYPLUGIN" };
        if (ribbon.FindTab("MYPLUGIN") == null)
        {
            var panel = new RibbonPanel { Source = new RibbonPanelSource { Title = "Tools" } };
            panel.Source!.Items.Add(new RibbonButton
            {
                Text = "Line", CommandParameter = "MY_LINE",
                Size = RibbonItemSize.Large
            });
            tab.Panels.Add(panel);
            ribbon.Tabs.Add(tab);
        }
    }
    public void Terminate() { }
}
```

> `ComponentManager.Ribbon` là singleton mức AppDomain — **luôn check `FindTab` trước** để idempotent khi NETLOAD nhiều lần.

### 2.2. Commands: `Commands.cs` ([CommandMethod])

**Method phải là `public`/`static` và KHÔNG tham số** — host bỏ qua method có tham số.

```csharp
[CommandMethod("MY_LINE")]
public void DrawLine()
{
    var doc = Application.DocumentManager.MdiActiveDocument!;
    var ed  = doc.Editor;

    var p1 = ed.GetPoint("\nĐiểm đầu: ");
    if (p1.Status != PromptStatus.OK) return;

    using var tx = doc.Database.TransactionManager.StartTransaction();
    var ms = (BlockTableRecord)tx.GetObject(
        SymbolUtilityServices.GetBlockModelSpaceId(doc.Database), OpenMode.ForWrite);

    var line = new Line(p1.Value, new Point3d(p1.Value.X + 50, p1.Value.Y, 0));
    ms.AppendEntity(line);
    tx.AddNewlyCreatedDBObject(line, true);
    tx.Commit();   // -> host sync entity vào viewport MyCAD
}
```

### 2.3. Đăng ký assembly: `Properties/AssemblyInfo.cs`

```csharp
[assembly: ExtensionApplication(typeof(MyPluginApp))]
[assembly: CommandClass(typeof(Commands))]
```

## 3. API Compat Khả Dụng (đã kiểm chứng)

| Nhóm | API |
|---|---|
| **Console** | `Editor.WriteMessage(string/format)` |
| **Prompt** | `ed.GetPoint(string/PromptPointOptions)`, `GetDouble`, `GetInteger`, `GetString`, `GetKeywords`, `GetEntity`, `GetSelection` — kết quả có `.Status` (`PromptStatus.OK/Cancel/...`) |
| **Database** | `Database.TransactionManager.StartTransaction()`, `Transaction.GetObject/AppendEntity/AddNewlyCreatedDBObject/Commit`, `SymbolUtilityServices.GetBlockModelSpaceId(db)`, `BlockTableRecord.AppendEntity` |
| **Entity** | `Line`, `Circle`, `Arc`, `Polyline` (AddVertexAt), `DBText`, `MText`, `Solid3d`, dimension... (namespace `Autodesk.AutoCAD.DatabaseServices`) |
| **App** | `Application.ShowAlertDialog`, `ShowModalWindow`, `GetSystemVariable`, `SendStringToExecute` |
| **Ribbon** | `Autodesk.Windows.ComponentManager.Ribbon` → RibbonTab/Panel/Button, `CommandParameter = tên lệnh` |

Lưu ý hạn chế: shim Database là **in-session** — chỉ những entity do chính plugin tạo qua transaction mới xuất hiện trong DB shim; `MCD_COUNT` đếm được các entity này.

## 4. Build & Nạp Plugin

```bash
dotnet build MyCAD.Plugin.MasterCAD/MyCAD.Plugin.MasterCAD.csproj -c Debug
# -> MyCAD.Plugin.MasterCAD\bin\Debug\net8.0-windows\MyCAD.Sample.MasterCAD.dll
```

3 cách nạp vào MyCAD:

1. **NETLOAD thủ công**: trong MyCAD gõ `NETLOAD` (hoặc menu/File ribbon button `⇪ NETLOAD`) → chọn file `.dll`.
2. **Auto-load lúc khởi động**: copy `.dll` vào `<ExeDir>\Plugins\` — để tiện, `MyCAD.Plugin.MasterCAD.csproj` có target `CopyToHostPlugins` tự làm sau mỗi lần build.
3. **Script/CLI**:
   - File `.scr` chứa dòng: `NETLOAD "D:\...\MasterCAD.dll"` → chạy với `MyCAD.exe /b script.scr`
   - Hoặc `MyCAD.exe --plugin D:\...\MasterCAD.dll`

Mọi file `.dll` cùng thư mục plugin tự nạp thêm cũng được host quét đăng ký `[CommandMethod]` (master → child DLL, ví dụ `MasterCAD.dll` kéo theo `MechanicalToolkit.dll`).

**Kiểm tra sau khi nạp**:
- Command line in: `> [Plugin] Initialized AutoCAD Extension '...'` + `> [Plugin] Registered N [CommandMethod] command(s)`
- File `<ExeDir>\plugin_startup.log` ghi `OK: <dll> (loaded=N)`
- Tab.Ribbon xuất hiện, gõ tên lệnh (vd `MCD_HELLO`) chạy được

## 5. Lỗi Thường Gặp

| Triệu chứng | Nguyên nhân |
|---|---|
| `NETLOAD: No plugin entry or [CommandMethod] found` | Thiếu `[assembly: ExtensionApplication]` / method `[CommandMethod]` có tham số |
| `NETLOAD ERROR ... Could not load file or assembly 'MyCAD.AutoCAD.Compat'` | Compat.dll không nằm cạnh plugin DLL, hoặc plugin build với bản Compat khác bản host đang chạy — re-build cả solution |
| TypeLoadException / MissingMethodException khi chạy lệnh | Plugin build gegen bản Compat cũ hơn host — build lại plugin cùng lúc với host |
| Tab Ribbon nhân bản nhiều lần | Quên check `FindTab` trước khi `Tabs.Add` |
| Build error CS0246 với alias namespace | Thêm `using AcadCore = Autodesk.AutoCAD.ApplicationServices.Core;` nếu cần `Application.Version` |
