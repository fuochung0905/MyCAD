using System.Windows;
using MyCAD.CSharp.Presentation;

namespace MyCAD.CSharp.Dialogs
{
    public partial class DisplaySettingsWindow : Window
    {
        private readonly DisplaySettingsManager _display;
        private readonly SelectionManager _selection;
        private readonly HighlightManager _highlight;
        private readonly UcsManager _ucs;

        public DisplaySettingsWindow(
            DisplaySettingsManager display,
            SelectionManager selection,
            HighlightManager highlight,
            UcsManager ucs)
        {
            InitializeComponent();
            _display = display;
            _selection = selection;
            _highlight = highlight;
            _ucs = ucs;
            LoadFromManagers();
        }

        private void LoadFromManagers()
        {
            ShowViewCubeChk.IsChecked = _display.ViewCubeVisible;
            ShowUcsChk.IsChecked = _ucs.ShowUcsIcon;
            ShowGridChk.IsChecked = _display.GridEnabled;
            AutoLodChk.IsChecked = _display.AutoLodEnabled;
            LodColorChk.IsChecked = _display.LodDebugColors;
            OpacitySlider.Value = _display.ViewCubeOpacity;
            PickFirstChk.IsChecked = _selection.PickFirst;
            PickAddChk.IsChecked = _selection.PickAdd;
            PreselectChk.IsChecked = _highlight.PreselectionEnabled;
        }

        private void OnReset(object sender, RoutedEventArgs e)
        {
            _display.ResetDefaults();
            LoadFromManagers();
        }

        private void OnApply(object sender, RoutedEventArgs e)
        {
            _display.ViewCubeVisible = ShowViewCubeChk.IsChecked == true;
            _ucs.ShowUcsIcon = ShowUcsChk.IsChecked == true;
            _display.GridEnabled = ShowGridChk.IsChecked == true;
            _display.AutoLodEnabled = AutoLodChk.IsChecked == true;
            _display.LodDebugColors = LodColorChk.IsChecked == true;
            _display.ViewCubeOpacity = OpacitySlider.Value;
            _selection.PickFirst = PickFirstChk.IsChecked == true;
            _selection.PickAdd = PickAddChk.IsChecked == true;
            _highlight.PreselectionEnabled = PreselectChk.IsChecked == true;
            DialogResult = true;
            Close();
        }
    }
}
