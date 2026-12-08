using System;
using System.Collections.ObjectModel;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Threading;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Dialogs
{
    public sealed class LayerRowViewModel
    {
        private readonly AcDbLayerTableRecordCLI _record;
        private readonly Action? _onChanged;

        public LayerRowViewModel(AcDbLayerTableRecordCLI record, Action? onChanged = null)
        {
            _record = record;
            _onChanged = onChanged;
        }

        public string Name => _record.Name;
        public bool IsOn
        {
            get => !_record.IsOff;
            set
            {
                if (_record.IsOff != !value)
                {
                    _record.IsOff = !value;
                    _onChanged?.Invoke();
                }
            }
        }
        public bool IsFrozen
        {
            get => _record.IsFrozen;
            set
            {
                if (_record.IsFrozen != value)
                {
                    _record.IsFrozen = value;
                    _onChanged?.Invoke();
                }
            }
        }
        public bool IsLocked
        {
            get => _record.IsLocked;
            set
            {
                if (_record.IsLocked != value)
                {
                    _record.IsLocked = value;
                    _onChanged?.Invoke();
                }
            }
        }
        public int ColorIndex
        {
            get => _record.ColorIndex;
            set
            {
                if (_record.ColorIndex != value)
                {
                    _record.ColorIndex = value;
                    _onChanged?.Invoke();
                }
            }
        }
    }

    public partial class LayerManagerWindow : Window
    {
        private LayerManager _layerManager;
        private readonly Func<Task>? _onLayersChangedAsync;
        private readonly ObservableCollection<LayerRowViewModel> _rows = new();
        private bool _isUpdating;
        private bool _pendingUpdate;

        public LayerManagerWindow(LayerManager layerManager, Func<Task>? onLayersChangedAsync = null)
        {
            InitializeComponent();
            _layerManager = layerManager;
            _onLayersChangedAsync = onLayersChangedAsync;
            RefreshGrid();
        }

        public LayerManagerWindow(LayerManager layerManager, Action? onLayersChanged)
            : this(layerManager, onLayersChanged == null ? null : () => { onLayersChanged(); return Task.CompletedTask; })
        {
        }

        public void SetLayerManager(LayerManager layerManager)
        {
            _layerManager = layerManager;
            RefreshGrid();
        }

        public void RefreshFromExternal() => RefreshGrid();

        private void RefreshGrid()
        {
            _rows.Clear();
            foreach (var rec in _layerManager.OrderedLayers)
            {
                _rows.Add(new LayerRowViewModel(rec, NotifyLayersChanged));
            }
            LayerGrid.ItemsSource = _rows;
            CurrentLayerLabel.Text = $"Current Layer: {_layerManager.CurrentLayer}";
        }

        private void SetLoading(bool isLoading, string message = "Updating layer visibility...")
        {
            LoadingText.Text = message;
            LoadingOverlay.Visibility = isLoading ? Visibility.Visible : Visibility.Collapsed;
            MainContentPanel.IsEnabled = !isLoading;
        }

        private void NotifyLayersChanged() => _ = NotifyLayersChangedAsync();

        private async Task NotifyLayersChangedAsync()
        {
            if (_onLayersChangedAsync == null) return;
            if (_isUpdating)
            {
                _pendingUpdate = true;
                return;
            }

            _isUpdating = true;
            SetLoading(true);
            try
            {
                // Yield so WPF renders the loading overlay before heavy scene visibility updates run.
                await Dispatcher.Yield(DispatcherPriority.Render);
                do
                {
                    _pendingUpdate = false;
                    await _onLayersChangedAsync();
                } while (_pendingUpdate);
            }
            finally
            {
                SetLoading(false);
                _isUpdating = false;
            }
        }

        private void OnAddLayer(object sender, RoutedEventArgs e)
        {
            string name = (NewLayerNameBox.Text ?? "").Trim();
            if (!string.IsNullOrEmpty(name))
            {
                _layerManager.AddOrUpdate(name, 7);
                RefreshGrid();
                NotifyLayersChanged();
            }
        }

        private void OnSetCurrent(object sender, RoutedEventArgs e)
        {
            if (LayerGrid.SelectedItem is LayerRowViewModel row)
            {
                _layerManager.SetCurrent(row.Name);
                RefreshGrid();
                NotifyLayersChanged();
            }
        }

        private void OnIsolateLayer(object sender, RoutedEventArgs e)
        {
            if (LayerGrid.SelectedItem is LayerRowViewModel row)
            {
                _layerManager.IsolateLayer(row.Name);
                RefreshGrid();
                NotifyLayersChanged();
            }
        }

        private void OnAllLayersOn(object sender, RoutedEventArgs e)
        {
            _layerManager.AllLayersOn();
            RefreshGrid();
            NotifyLayersChanged();
        }

        private void OnClose(object sender, RoutedEventArgs e) => Close();
    }
}
