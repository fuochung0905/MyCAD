using System.Collections.Generic;
using System.Windows;

namespace MyCAD.CSharp.Dialogs
{
    public partial class QuickSelectWindow : Window
    {
        public string SelectedTypeFilter => TypeCombo.SelectedItem?.ToString() ?? "All";
        public string SelectedLayerFilter => LayerCombo.SelectedItem?.ToString() ?? "All";
        public bool AppendToSelection => IncludeInNewSet.IsChecked != true;

        public QuickSelectWindow(IEnumerable<string> types, IEnumerable<string> layers)
        {
            InitializeComponent();
            TypeCombo.Items.Add("All");
            foreach (var t in types) TypeCombo.Items.Add(t);
            TypeCombo.SelectedIndex = 0;

            LayerCombo.Items.Add("All");
            foreach (var l in layers) LayerCombo.Items.Add(l);
            LayerCombo.SelectedIndex = 0;
        }

        private void OnOk(object sender, RoutedEventArgs e)
        {
            DialogResult = true;
            Close();
        }

        private void OnCancel(object sender, RoutedEventArgs e)
        {
            DialogResult = false;
            Close();
        }
    }
}
