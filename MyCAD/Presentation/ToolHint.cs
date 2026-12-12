using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;

namespace MyCAD.CSharp.Presentation;

public static class ToolHint
{
    public static readonly DependencyProperty TitleProperty = DependencyProperty.RegisterAttached(
        "Title", typeof(string), typeof(ToolHint), new PropertyMetadata(null, Update));
    public static readonly DependencyProperty DetailProperty = DependencyProperty.RegisterAttached(
        "Detail", typeof(string), typeof(ToolHint), new PropertyMetadata(null, Update));

    public static string? GetTitle(DependencyObject target) => (string?)target.GetValue(TitleProperty);
    public static void SetTitle(DependencyObject target, string? value) => target.SetValue(TitleProperty, value);
    public static string? GetDetail(DependencyObject target) => (string?)target.GetValue(DetailProperty);
    public static void SetDetail(DependencyObject target, string? value) => target.SetValue(DetailProperty, value);

    private static void Update(DependencyObject target, DependencyPropertyChangedEventArgs args)
    {
        if (target is not FrameworkElement element || GetTitle(element) is not { Length: > 0 } title) return;

        string? detail = GetDetail(element);
        AutomationProperties.SetName(element, title);
        AutomationProperties.SetHelpText(element, detail ?? string.Empty);
        ToolTipService.SetInitialShowDelay(element, 260);
        ToolTipService.SetBetweenShowDelay(element, 140);
        ToolTipService.SetShowDuration(element, 14000);
        ToolTipService.SetShowOnDisabled(element, true);

        var content = new StackPanel { MaxWidth = 320 };
        content.Children.Add(new TextBlock
        {
            Text = title, TextWrapping = TextWrapping.Wrap, FontWeight = FontWeights.SemiBold, FontSize = 13
        });
        if (!string.IsNullOrWhiteSpace(detail) && !string.Equals(title, detail, System.StringComparison.OrdinalIgnoreCase))
        {
            content.Children.Add(new TextBlock
            {
                Text = detail, TextWrapping = TextWrapping.Wrap, FontSize = 12, Margin = new Thickness(0, 4, 0, 0)
            });
        }
        element.ToolTip = new ToolTip { Content = content, Placement = System.Windows.Controls.Primitives.PlacementMode.Bottom };
    }
}
