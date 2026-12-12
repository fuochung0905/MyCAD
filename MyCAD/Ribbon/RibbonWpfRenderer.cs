using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using MyCAD.CSharp.Presentation;
using System.Windows.Shapes;

namespace MyCAD.CSharp.Ribbon
{
    /// <summary>
    /// Dynamically renders RibbonTab / RibbonPanel / RibbonItem entities into the WPF TabControl
    /// using the shared MyCAD workspace styles.
    /// </summary>
    public sealed class RibbonWpfRenderer
    {
        private readonly Window _resourceOwner;
        private readonly TabControl _tabControl;
        private readonly IPluginHost _host;
        private readonly Action<Button, string> _onButtonClick;

        public RibbonWpfRenderer(
            Window resourceOwner,
            TabControl tabControl,
            IPluginHost host,
            Action<Button, string> onButtonClick)
        {
            _resourceOwner = resourceOwner;
            _tabControl = tabControl;
            _host = host;
            _onButtonClick = onButtonClick;
        }

        public void SyncRibbon(RibbonControl ribbon)
        {
            foreach (var rTab in ribbon.Tabs)
            {
                if (!rTab.IsVisible || !rTab.Panels.Any(panel => panel.IsVisible && panel.Source.Items.Any(item => item.IsVisible))) continue;

                // Match existing static XAML TabItem by Header title if present
                var existingTabItem = _tabControl.Items
                    .OfType<TabItem>()
                    .FirstOrDefault(ti => string.Equals(ti.Header?.ToString(), rTab.Title, StringComparison.OrdinalIgnoreCase));

                if (existingTabItem == null)
                {
                    existingTabItem = new TabItem { Header = rTab.Title };
                    _tabControl.Items.Add(existingTabItem);
                }

                StackPanel? hostStack = FindTabStackPanel(existingTabItem);
                if (hostStack == null)
                {
                    hostStack = new StackPanel
                    {
                        Orientation = Orientation.Horizontal
                    };
                    existingTabItem.Content = new ScrollViewer
                    {
                        HorizontalScrollBarVisibility = ScrollBarVisibility.Auto,
                        VerticalScrollBarVisibility = ScrollBarVisibility.Disabled,
                        Focusable = false,
                        Content = hostStack
                    };
                }

                // Append any dynamically added RibbonPanels (tagged with panel.Source.Id)
                foreach (var rPanel in rTab.Panels)
                {
                    if (!rPanel.IsVisible) continue;
                    string panelTag = $"__RIBBON_PANEL__{rPanel.Source.Id}";
                    bool alreadyRendered = hostStack.Children
                        .OfType<FrameworkElement>()
                        .Any(fe => Equals(fe.Tag, panelTag));

                    if (!alreadyRendered)
                    {
                        var panelBorder = BuildPanelVisual(rPanel);
                        panelBorder.Tag = panelTag;
                        hostStack.Children.Add(panelBorder);
                    }
                }
            }
        }

        private static StackPanel? FindTabStackPanel(TabItem tabItem)
        {
            if (tabItem.Content is StackPanel sp) return sp;
            if (tabItem.Content is ScrollViewer sv && sv.Content is StackPanel inner) return inner;
            return null;
        }

        private Border BuildPanelVisual(RibbonPanel panel)
        {
            var border = new Border
            {
                Style = (Style)_resourceOwner.FindResource("RibbonPanelBorder")
            };

            var dock = new DockPanel();
            var caption = new TextBlock
            {
                Style = (Style)_resourceOwner.FindResource("RibbonPanelCaption"),
                Text = panel.Source.Title
            };
            DockPanel.SetDock(caption, Dock.Bottom);
            dock.Children.Add(caption);

            var body = new StackPanel { Orientation = Orientation.Horizontal };
            foreach (var item in panel.Source.Items)
            {
                if (!item.IsVisible) continue;
                var visual = BuildItemVisual(item);
                if (visual != null) body.Children.Add(visual);
            }
            dock.Children.Add(body);
            border.Child = dock;
            return border;
        }

        private UIElement? BuildItemVisual(RibbonItem item)
        {
            switch (item)
            {
                case RibbonButton button:
                    return BuildButton(button, compact: false);
                case RibbonToggleButton rToggle:
                {
                    var tbtn = new ToggleButton
                    {
                        Style = (Style)_resourceOwner.FindResource("StatusToggle"),
                        Content = rToggle.Text,
                        IsChecked = rToggle.IsChecked,
                        Padding = new Thickness(8, 4, 8, 4),
                        Margin = new Thickness(3, 22, 3, 22),
                        IsEnabled = rToggle.IsEnabled
                    };
                    ToolHint.SetDetail(tbtn, rToggle.ToolTip);
                    ToolHint.SetTitle(tbtn, rToggle.Text);
                    tbtn.Checked += (_, _) => rToggle.Toggled?.Invoke(_host, true);
                    tbtn.Unchecked += (_, _) => rToggle.Toggled?.Invoke(_host, false);
                    return tbtn;
                }
                case RibbonCombo rCombo:
                {
                    var cb = new ComboBox
                    {
                        Style = (Style)_resourceOwner.FindResource("RibbonCombo"),
                        Width = rCombo.Width,
                        Margin = new Thickness(4, 24, 4, 24)
                    };
                    foreach (var ci in rCombo.Items)
                        cb.Items.Add(new ComboBoxItem { Content = ci.Text, Tag = ci.Tag });
                    if (cb.Items.Count > 0)
                        cb.SelectedIndex = Math.Clamp(rCombo.SelectedIndex, 0, cb.Items.Count - 1);
                    ToolHint.SetDetail(cb, rCombo.ToolTip);
                    ToolHint.SetTitle(cb, string.IsNullOrWhiteSpace(rCombo.Text) ? rCombo.Id : rCombo.Text);
                    cb.SelectionChanged += (_, _) => rCombo.SelectionChanged?.Invoke(_host, cb.SelectedIndex);
                    return cb;
                }
                case RibbonRowPanel rRow:
                {
                    var columns = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
                    var items = rRow.Items.Where(entry => entry.IsVisible).ToArray();
                    int rows = Math.Max(1, rRow.Rows);
                    foreach (var column in items.Chunk(rows))
                    {
                        var stack = new StackPanel { Margin = new Thickness(2, 0, 2, 0) };
                        foreach (var entry in column)
                        {
                            var visual = entry is RibbonButton button ? BuildButton(button, compact: true) : BuildItemVisual(entry);
                            if (visual != null) stack.Children.Add(visual);
                        }
                        columns.Children.Add(stack);
                    }
                    return columns;
                }
                case RibbonSeparator:
                    return new Border
                    {
                        Width = 1,
                        Background = (Brush)_resourceOwner.FindResource("RibbonLineBrush"),
                        Margin = new Thickness(4, 8, 4, 8)
                    };
                default:
                    return null;
            }
        }

        private Button BuildButton(RibbonButton item, bool compact)
        {
            string style = compact ? "RibbonToolSmallBtn" :
                item.Size == RibbonItemSize.Large ? "RibbonToolLargeBtn" : "RibbonToolBtn";
            var button = new Button
            {
                Style = (Style)_resourceOwner.FindResource(style),
                Tag = item.CommandParameter ?? item.Id,
                IsEnabled = item.IsEnabled
            };
            string title = string.IsNullOrWhiteSpace(item.Text) ? item.Id : item.Text.Replace('\n', ' ').Trim();
            string? detail = item.ToolTip;
            if (!string.IsNullOrWhiteSpace(item.CommandParameter))
                detail = string.IsNullOrWhiteSpace(detail) || string.Equals(detail, title, StringComparison.OrdinalIgnoreCase)
                    ? $"Command: {item.CommandParameter}" : $"{detail}\n{item.CommandParameter}";
            ToolHint.SetDetail(button, detail);
            ToolHint.SetTitle(button, title);

            var body = new StackPanel { Orientation = compact ? Orientation.Horizontal : Orientation.Vertical };
            FrameworkElement glyph;
            if (item.IconImage != null)
            {
                double size = compact ? 17 : 28;
                glyph = new Border
                {
                    Width = size, Height = size, CornerRadius = new CornerRadius(3),
                    Background = (Brush)_resourceOwner.FindResource("DockHeaderBrush"),
                    Padding = new Thickness(compact ? 1 : 3),
                    Child = new Image { Source = item.IconImage, Stretch = Stretch.Uniform }
                };
            }
            else
            {
                var path = new Path { Style = (Style)_resourceOwner.FindResource("ToolIcon") };
                try { path.Data = Geometry.Parse(item.IconPathData); }
                catch (FormatException) { path.Data = Geometry.Parse("M5,4 H19 V20 H5 Z M8,8 H16 M8,12 H16 M8,16 H12"); }
                glyph = new Viewbox { Width = compact ? 16 : 24, Height = compact ? 16 : 24, Child = path };
            }
            glyph.Margin = compact ? new Thickness(0, 0, 5, 0) : new Thickness(0);
            body.Children.Add(glyph);
            body.Children.Add(compact
                ? new TextBlock { Text = title, VerticalAlignment = VerticalAlignment.Center, MaxWidth = 125, TextTrimming = TextTrimming.CharacterEllipsis }
                : new TextBlock { Text = title, Style = (Style)_resourceOwner.FindResource("ToolLabel") });
            button.Content = body;

            button.Click += (_, _) =>
            {
                if (item.Handler != null)
                {
                    _onButtonClick(button, string.Empty);
                    item.Handler(_host);
                }
                else if (!string.IsNullOrWhiteSpace(item.CommandParameter))
                    _onButtonClick(button, item.CommandParameter);
            };
            return button;
        }
    }
}
