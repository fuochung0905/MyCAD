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
        public const string RibbonTabId = "MYCAD_SAMPLE_TOOLKIT";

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
                Title = "Sample Toolkit",
                Id = RibbonTabId
            };

            var drawPanel = new RibbonPanel
            {
                Source = new RibbonPanelSource { Title = "Sample Commands", Id = "MCD_TOOLS" }
            };
            AddCommandButton(drawPanel, "Hello", "MCD_HELLO",
                "Show the MyCAD host version.", large: false);
            AddCommandButton(drawPanel, "Line", "MCD_LINE",
                "Draw a line between two points.", large: true);
            AddCommandButton(drawPanel, "Circle", "MCD_CIRCLE",
                "Draw a circle by specifying its center and radius.", large: true);
            AddCommandButton(drawPanel, "Rectangle", "MCD_RECT",
                "Draw a rectangle by specifying opposite corners.", large: true);
            AddCommandButton(drawPanel, "Count BOM", "MCD_COUNT",
                "Count model space entities by type.", large: false);
            AddCommandButton(drawPanel, "Inspect", "MCD_SELECT",
                "Show the type and layer of a selected entity.", large: false);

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
