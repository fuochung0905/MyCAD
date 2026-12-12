using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Runtime;
using Autodesk.Windows;

namespace MasterCAD
{
    /// <summary>
    /// Entry point của plugin MasterCAD Toolkit (chuẩn AutoCAD IExtensionApplication).
    /// Host MyCAD khi NETLOAD sẽ:
    ///   1. Gọi <see cref="Initialize"/> (đăng ký Ribbon banner + tab "MasterCAD")
    ///   2. Quét mọi method có [CommandMethod] và đăng ký vào command line
    ///   3. Thêm tab Ribbon vào Ribbon WPF của host (SyncCompatRibbon)
    /// </summary>
    public sealed class MasterCADApp : IExtensionApplication
    {
        public const string Version = "1.0.0";
        public const string RibbonTabId = "MASTERCAD";

        public void Initialize()
        {
            var doc = Application.DocumentManager.MdiActiveDocument;
            doc?.Editor.WriteMessage(
                $"\n[MasterCAD Toolkit v{Version}] loaded. " +
                "Commands: MCD_HELLO, MCD_LINE, MCD_CIRCLE, MCD_RECT, MCD_COUNT, MCD_SELECT.");

            BuildRibbon();
        }

        public void Terminate()
        {
            var doc = Application.DocumentManager.MdiActiveDocument;
            doc?.Editor.WriteMessage("\n[MasterCAD Toolkit] unloaded. Goodbye!");
        }

        /// <summary>
        /// Dựng tab Ribbon "MasterCAD" qua ComponentManager (chuẩn Autodesk.Windows).
        /// Button điều khiển lệnh bằng CommandParameter = tên lệnh [CommandMethod].
        /// Lưu ý: dùng Id đã có để không nhân bản tab khi NETLOAD lại nhiều lần.
        /// </summary>
        private static void BuildRibbon()
        {
            var ribbon = ComponentManager.Ribbon;
            if (ribbon == null)
                return;

            // Idempotent: đã có tab thì khỏi tạo lại
            if (ribbon.FindTab(RibbonTabId) != null)
                return;

            var tab = new RibbonTab
            {
                Title = "MasterCAD",
                Id = RibbonTabId
            };

            var drawPanel = new RibbonPanel
            {
                Source = new RibbonPanelSource { Title = "MasterCAD Tools", Id = "MCD_TOOLS" }
            };
            AddCommandButton(drawPanel, "Hello", "MCD_HELLO",
                "Chào hỏi + hiện phiên bản MyCAD host.", large: false);
            AddCommandButton(drawPanel, "Line", "MCD_LINE",
                "Vẽ đường thẳng: pick 2 điểm.", large: true);
            AddCommandButton(drawPanel, "Circle", "MCD_CIRCLE",
                "Vẽ đường tròn: chọn tâm + nhập bán kính.", large: true);
            AddCommandButton(drawPanel, "Rectangle", "MCD_RECT",
                "Vẽ hình chữ nhật: pick 2 góc đối.", large: true);
            AddCommandButton(drawPanel, "Count BOM", "MCD_COUNT",
                "Đếm & thống kê entity trong Model space.", large: false);
            AddCommandButton(drawPanel, "Inspect", "MCD_SELECT",
                "Chọn 1 entity để xem loại & layer.", large: false);

            tab.Panels.Add(drawPanel);
            ribbon.Tabs.Add(tab);
        }

        private static void AddCommandButton(RibbonPanel panel, string text, string command, string tooltip, bool large)
        {
            panel.Source!.Items.Add(new RibbonButton
            {
                Id = command,
                Name = command,
                Text = text,
                Description = tooltip,
                ToolTip = new RibbonToolTip { Title = text, Content = tooltip, Command = command },
                CommandParameter = command,   // host sẽ gọi ExecuteCommand(command)
                Size = large ? RibbonItemSize.Large : RibbonItemSize.Standard
            });
        }
    }
}
