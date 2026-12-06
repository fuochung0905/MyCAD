using System;
using System.Windows;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Dialogs
{
    public partial class NamedViewsWindow : Window
    {
        private readonly ViewManager _viewManager;
        private readonly Func<(float Yaw, float Pitch, GsVisualStyle Style)> _getCurrent;
        private readonly Action<NamedViewEntry> _applyView;

        public NamedViewsWindow(
            ViewManager viewManager,
            Func<(float Yaw, float Pitch, GsVisualStyle Style)> getCurrent,
            Action<NamedViewEntry> applyView)
        {
            InitializeComponent();
            _viewManager = viewManager;
            _getCurrent = getCurrent;
            _applyView = applyView;
            RefreshList();
        }

        private void RefreshList()
        {
            ViewsList.ItemsSource = null;
            ViewsList.ItemsSource = _viewManager.NamedViews;
        }

        private void OnSaveView(object sender, RoutedEventArgs e)
        {
            string name = (NewViewNameBox.Text ?? "").Trim();
            if (string.IsNullOrEmpty(name)) return;
            var cur = _getCurrent();
            _viewManager.SaveNamedView(name, cur.Yaw, cur.Pitch, cur.Style);
            RefreshList();
        }

        private void OnDeleteView(object sender, RoutedEventArgs e)
        {
            if (ViewsList.SelectedItem is NamedViewEntry entry)
            {
                _viewManager.DeleteNamedView(entry.Name);
                RefreshList();
            }
        }

        private void OnRestoreView(object sender, RoutedEventArgs e)
        {
            if (ViewsList.SelectedItem is NamedViewEntry entry)
            {
                _applyView(entry);
            }
        }

        private void OnClose(object sender, RoutedEventArgs e) => Close();
    }
}
