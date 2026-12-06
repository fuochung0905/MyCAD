using System.Collections.ObjectModel;
using System.Windows;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Dialogs
{
    public sealed class LayerRowViewModel
    {
        private readonly AcDbLayerTableRecordCLI _record;
        public LayerRowViewModel(AcDbLayerTableRecordCLI record) => _record = record;

        public string Name => _record.Name;
        public bool IsOn
        {
            get => !_record.IsOff;
            set => _record.IsOff = !value;
        }
        public bool IsFrozen
        {
            get => _record.IsFrozen;
            set => _record.IsFrozen = value;
        }
        public bool IsLocked
        {
            get => _record.IsLocked;
            set => _record.IsLocked = value;
        }
        public int ColorIndex
        {
            get => _record.ColorIndex;
            set => _record.ColorIndex = value;
        }
    }

    public partial class LayerManagerWindow : Window
    {
        private readonly LayerManager _layerManager;
        private readonly ObservableCollection<LayerRowViewModel> _rows = new();

        public LayerManagerWindow(LayerManager layerManager)
        {
            InitializeComponent();
            _layerManager = layerManager;
            RefreshGrid();
        }

        private void RefreshGrid()
        {
            _rows.Clear();
            foreach (var rec in _layerManager.OrderedLayers)
            {
                _rows.Add(new LayerRowViewModel(rec));
            }
            LayerGrid.ItemsSource = _rows;
            CurrentLayerLabel.Text = $"Current Layer: {_layerManager.CurrentLayer}";
        }

        private void OnAddLayer(object sender, RoutedEventArgs e)
        {
            string name = (NewLayerNameBox.Text ?? "").Trim();
            if (!string.IsNullOrEmpty(name))
            {
                _layerManager.AddOrUpdate(name, 7);
                RefreshGrid();
            }
        }

        private void OnSetCurrent(object sender, RoutedEventArgs e)
        {
            if (LayerGrid.SelectedItem is LayerRowViewModel row)
            {
                _layerManager.SetCurrent(row.Name);
                RefreshGrid();
            }
        }

        private void OnIsolateLayer(object sender, RoutedEventArgs e)
        {
            if (LayerGrid.SelectedItem is LayerRowViewModel row)
            {
                _layerManager.IsolateLayer(row.Name);
                RefreshGrid();
            }
        }

        private void OnAllLayersOn(object sender, RoutedEventArgs e)
        {
            _layerManager.AllLayersOn();
            RefreshGrid();
        }

        private void OnClose(object sender, RoutedEventArgs e) => Close();
    }
}
