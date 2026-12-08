using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Shapes;

namespace MyCAD.CSharp.Ribbon
{
    /// <summary>
    /// Dynamically renders RibbonTab / RibbonPanel / RibbonItem entities into the WPF TabControl
    /// using the NewCAD Ribbon UI styles.
    /// </summary>
    public sealed class RibbonWpfRenderer
    {
        private readonly Window _resourceOwner;
        private readonly TabControl _tabControl;
        private readonly IPluginHost _host;
        private readonly Action<Button, string> _onButtonClick;
        private readonly Dictionary<string, TabItem> _renderedPluginTabs = new(StringComparer.OrdinalIgnoreCase);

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
                if (!rTab.IsVisible) continue;

                // Match existing static XAML TabItem by Header title if present
                var existingTabItem = _tabControl.Items
                    .OfType<TabItem>()
                    .FirstOrDefault(ti => string.Equals(ti.Header?.ToString(), rTab.Title, StringComparison.OrdinalIgnoreCase));

                if (existingTabItem == null)
                {
                    existingTabItem = new TabItem { Header = rTab.Title };
                    _tabControl.Items.Add(existingTabItem);
                    _renderedPluginTabs[rTab.Id] = existingTabItem;
                }

                if (rTab.Panels.Count == 0)
                    continue;

                StackPanel? hostStack = FindTabStackPanel(existingTabItem);
                if (hostStack == null)
                {
                    hostStack = new StackPanel
                    {
                        Orientation = Orientation.Horizontal,
                        Background = new SolidColorBrush(Color.FromRgb(0x2B, 0x32, 0x3C))
                    };
                    existingTabItem.Content = new ScrollViewer
                    {
                        HorizontalScrollBarVisibility = ScrollBarVisibility.Auto,
                        VerticalScrollBarVisibility = ScrollBarVisibility.Disabled,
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
                case RibbonButton rBtn:
                {
                    var btn = new Button
                    {
                        Style = (Style)_resourceOwner.FindResource(
                            rBtn.Size == RibbonItemSize.Large ? "RibbonToolLargeBtn" : "RibbonToolBtn"),
                        Tag = rBtn.CommandParameter ?? rBtn.Id,
                        ToolTip = rBtn.ToolTip ?? rBtn.Text,
                        IsEnabled = rBtn.IsEnabled
                    };
                    var sp = new StackPanel();
                    sp.Children.Add(new Path
                    {
                        Style = (Style)_resourceOwner.FindResource("ToolIcon"),
                        Data = Geometry.Parse(rBtn.IconPathData)
                    });
                    sp.Children.Add(new TextBlock
                    {
                        Style = (Style)_resourceOwner.FindResource("ToolLabel"),
                        Text = rBtn.Text
                    });
                    btn.Content = sp;
                    btn.Click += (_, _) =>
                    {
                        if (rBtn.Handler != null)
                        {
                            rBtn.Handler(_host);
                            _onButtonClick(btn, string.Empty);
                        }
                        else if (!string.IsNullOrWhiteSpace(rBtn.CommandParameter))
                        {
                            _onButtonClick(btn, rBtn.CommandParameter);
                        }
                    };
                    return btn;
                }
                case RibbonToggleButton rToggle:
                {
                    var tbtn = new ToggleButton
                    {
                        Style = (Style)_resourceOwner.FindResource("StatusToggle"),
                        Content = rToggle.Text,
                        IsChecked = rToggle.IsChecked,
                        Padding = new Thickness(8, 4, 8, 4),
                        Margin = new Thickness(3, 22, 3, 22),
                        ToolTip = rToggle.ToolTip ?? rToggle.Text
                    };
                    tbtn.Checked += (_, _) => rToggle.Toggled?.Invoke(_host, true);
                    tbtn.Unchecked += (_, _) => rToggle.Toggled?.Invoke(_host, false);
                    return tbtn;
                }
                case RibbonCombo rCombo:
                {
                    var cb = new ComboBox
                    {
                        Width = rCombo.Width,
                        Margin = new Thickness(4, 24, 4, 24)
                    };
                    foreach (var ci in rCombo.Items)
                        cb.Items.Add(new ComboBoxItem { Content = ci.Text, Tag = ci.Tag });
                    if (cb.Items.Count > 0)
                        cb.SelectedIndex = Math.Clamp(rCombo.SelectedIndex, 0, cb.Items.Count - 1);
                    cb.SelectionChanged += (_, _) => rCombo.SelectionChanged?.Invoke(_host, cb.SelectedIndex);
                    return cb;
                }
                case RibbonRowPanel rRow:
                {
                    var grid = new UniformGrid
                    {
                        Columns = Math.Max(1, rRow.Columns),
                        Rows = Math.Max(1, rRow.Rows),
                        Margin = new Thickness(2)
                    };
                    foreach (var sub in rRow.Items)
                    {
                        if (sub is RibbonButton sb)
                        {
                            var compact = new Button
                            {
                                Style = (Style)_resourceOwner.FindResource("RibbonBtn"),
                                Content = sb.Text,
                                Tag = sb.CommandParameter ?? sb.Id,
                                ToolTip = sb.ToolTip ?? sb.Text
                            };
                            compact.Click += (_, _) =>
                            {
                                if (sb.Handler != null) sb.Handler(_host);
                                else if (!string.IsNullOrWhiteSpace(sb.CommandParameter)) _onButtonClick(compact, sb.CommandParameter);
                            };
                            grid.Children.Add(compact);
                        }
                    }
                    return grid;
                }
                case RibbonSeparator:
                    return new Border
                    {
                        Width = 1,
                        Background = new SolidColorBrush(Color.FromRgb(0x46, 0x51, 0x5F)),
                        Margin = new Thickness(4, 8, 4, 8)
                    };
                default:
                    return null;
            }
        }
    }
}
