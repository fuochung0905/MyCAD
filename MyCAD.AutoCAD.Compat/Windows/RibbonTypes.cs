using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Windows.Input;
using System.Windows.Media;

namespace Autodesk.Windows
{
    public static class ComponentManager
    {
        public static RibbonControl? Ribbon { get; set; } = new();
        public static event EventHandler<RibbonItemEventArgs>? ItemInitialized;
    }

    [Flags]
    public enum RibbonResizeStyles
    {
        None = 0,
        ChangeSize = 1,
        Collapse = 2,
        HideText = 4,
        NoResize = 8
    }

    [Flags]
    public enum RibbonItemResizeStyles
    {
        None = 0,
        ChangeSize = 1,
        Collapse = 2,
        HideText = 4,
        NoResize = 8
    }

    public sealed class RibbonControl
    {
        public ObservableCollection<RibbonTab> Tabs { get; } = new();
        public RibbonTab? ActiveTab { get; set; }
        public RibbonTab? FindTab(string id) => Tabs.FirstOrDefault(t => string.Equals(t.Id, id, StringComparison.OrdinalIgnoreCase));
    }

    public sealed class RibbonTab
    {
        public string? Title { get; set; }
        public string? Id { get; set; }
        public bool IsActive { get; set; }
        public ObservableCollection<RibbonPanel> Panels { get; } = new();
    }

    public sealed class RibbonPanel
    {
        public RibbonPanelSource? Source { get; set; }
        public RibbonResizeStyles ResizeStyle { get; set; }
    }

    public sealed class RibbonPanelSource
    {
        public string? Title { get; set; }
        public string? Id { get; set; }
        public RibbonItemCollection Items { get; } = new();
    }

    public sealed class RibbonItemCollection : ObservableCollection<RibbonItem> { }

    public abstract class RibbonItem
    {
        public string? Id { get; set; }
        public string? Text { get; set; }
        public string? Name { get; set; }
        public string? Description { get; set; }
        public object? ToolTip { get; set; }
        public bool ShowText { get; set; } = true;
        public bool ShowImage { get; set; } = true;
        public RibbonItemSize Size { get; set; } = RibbonItemSize.Standard;
        public RibbonItemResizeStyles ResizeStyle { get; set; }
        public ImageSource? Image { get; set; }
        public ImageSource? LargeImage { get; set; }
    }

    public enum RibbonItemSize { Standard = 0, Large = 1 }

    public sealed class RibbonToolTip
    {
        public string? Title { get; set; }
        public object? Content { get; set; }
        public object? ExpandedContent { get; set; }
        public string? Command { get; set; }
        public bool IsHelpEnabled { get; set; }
    }

    public class RibbonCommandItem : RibbonItem
    {
        public object? CommandParameter { get; set; }
        public ICommand? CommandHandler { get; set; }
    }

    public class RibbonButton : RibbonCommandItem
    {
        public System.Windows.Controls.Orientation Orientation { get; set; }
    }

    public sealed class RibbonRowPanel : RibbonItem
    {
        public RibbonItemCollection Items { get; } = new();
        public new RibbonItemResizeStyles ResizeStyle { get; set; }
    }

    public sealed class RibbonRowBreak : RibbonItem { }
    public sealed class RibbonSeparator : RibbonItem { }

    public sealed class RibbonItemEventArgs : EventArgs
    {
        public RibbonItem? Item { get; }
        public RibbonItemEventArgs(RibbonItem? item = null) => Item = item;
    }
}
