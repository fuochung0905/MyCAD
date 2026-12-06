using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    public enum ViewportLayoutMode
    {
        Single = 0,
        TwoVertical = 1,
        TwoHorizontal = 2,
        FourEqual = 3
    }

    /// <summary>
    /// AutoCAD VPORTS Multi-Viewport Container supporting Single, 2 Vertical, 2 Horizontal, and 4 Equal.
    /// </summary>
    public sealed class ViewportContainerControl : Grid
    {
        private readonly List<(Border Frame, GsViewHwndHost Host)> _viewports = new();
        private int _activeIndex;
        private readonly List<(CadMeshCLI Mesh, float OX, float OY, float OZ)> _sceneMeshes = new();
        private GsVisualStyle _currentStyle = GsVisualStyle.ShadedWithEdges;
        private bool _selectionMode;
        private bool _autoLod = true;
        private bool _lodDebugColors;

        public event Action<GsViewHwndHost>? ActiveViewportChanged;

        public GsViewHwndHost ActiveViewport =>
            _viewports.Count > 0 ? _viewports[Math.Clamp(_activeIndex, 0, _viewports.Count - 1)].Host : throw new InvalidOperationException();

        public ViewportContainerControl()
        {
            SetLayout(ViewportLayoutMode.Single);
        }

        public void SetLayout(ViewportLayoutMode mode)
        {
            Children.Clear();
            RowDefinitions.Clear();
            ColumnDefinitions.Clear();
            _viewports.Clear();

            switch (mode)
            {
                case ViewportLayoutMode.TwoVertical:
                    ColumnDefinitions.Add(new ColumnDefinition());
                    ColumnDefinitions.Add(new ColumnDefinition());
                    AddViewportCell(0, 0, GsViewPreset.Isometric);
                    AddViewportCell(0, 1, GsViewPreset.Top);
                    break;

                case ViewportLayoutMode.TwoHorizontal:
                    RowDefinitions.Add(new RowDefinition());
                    RowDefinitions.Add(new RowDefinition());
                    AddViewportCell(0, 0, GsViewPreset.Isometric);
                    AddViewportCell(1, 0, GsViewPreset.Front);
                    break;

                case ViewportLayoutMode.FourEqual:
                    RowDefinitions.Add(new RowDefinition());
                    RowDefinitions.Add(new RowDefinition());
                    ColumnDefinitions.Add(new ColumnDefinition());
                    ColumnDefinitions.Add(new ColumnDefinition());
                    AddViewportCell(0, 0, GsViewPreset.Top);
                    AddViewportCell(0, 1, GsViewPreset.Front);
                    AddViewportCell(1, 0, GsViewPreset.Right);
                    AddViewportCell(1, 1, GsViewPreset.Isometric);
                    break;

                default:
                    AddViewportCell(0, 0, GsViewPreset.Isometric);
                    break;
            }

            SetActiveIndex(0);
            SyncSceneToAll();
        }

        private void AddViewportCell(int row, int col, GsViewPreset preset)
        {
            int idx = _viewports.Count;
            var host = new GsViewHwndHost();
            host.Loaded += (_, _) =>
            {
                host.SetVisualStyle(_currentStyle);
                host.SetSelectionMode(_selectionMode);
                host.SetAutoLod(_autoLod);
                host.SetLodDebugColors(_lodDebugColors);
                host.SetViewPreset(preset);
            };
            var frame = new Border
            {
                BorderThickness = new Thickness(2),
                BorderBrush = new SolidColorBrush(Color.FromRgb(43, 48, 56)),
                Child = host,
                Margin = new Thickness(1)
            };
            frame.MouseDown += (_, _) => SetActiveIndex(idx);
            SetRow(frame, row);
            SetColumn(frame, col);
            Children.Add(frame);
            _viewports.Add((frame, host));
        }

        private void SetActiveIndex(int idx)
        {
            _activeIndex = Math.Clamp(idx, 0, Math.Max(0, _viewports.Count - 1));
            for (int i = 0; i < _viewports.Count; i++)
            {
                _viewports[i].Frame.BorderBrush = i == _activeIndex
                    ? new SolidColorBrush(Color.FromRgb(0, 152, 255))
                    : new SolidColorBrush(Color.FromRgb(43, 48, 56));
            }
            if (_viewports.Count > 0)
                ActiveViewportChanged?.Invoke(_viewports[_activeIndex].Host);
        }

        public void ClearScene()
        {
            _sceneMeshes.Clear();
            foreach (var (_, host) in _viewports) host.Clear();
        }

        public void AddMeshToScene(CadMeshCLI mesh, float ox = 0, float oy = 0, float oz = 0)
        {
            _sceneMeshes.Add((mesh, ox, oy, oz));
            foreach (var (_, host) in _viewports) host.AddMesh(mesh, ox, oy, oz);
        }

        private void SyncSceneToAll()
        {
            foreach (var (_, host) in _viewports)
            {
                host.Clear();
                foreach (var (m, ox, oy, oz) in _sceneMeshes)
                    host.AddMesh(m, ox, oy, oz);
                host.SetVisualStyle(_currentStyle);
                host.SetSelectionMode(_selectionMode);
            }
        }

        public void SetVisualStyle(GsVisualStyle style)
        {
            _currentStyle = style;
            ActiveViewport.SetVisualStyle(style);
        }

        public void SetSelectionMode(bool enabled)
        {
            _selectionMode = enabled;
            foreach (var (_, host) in _viewports) host.SetSelectionMode(enabled);
        }

        public void SetAutoLod(bool enabled)
        {
            _autoLod = enabled;
            foreach (var (_, host) in _viewports) host.SetAutoLod(enabled);
        }

        public void SetLodDebugColors(bool enabled)
        {
            _lodDebugColors = enabled;
            foreach (var (_, host) in _viewports) host.SetLodDebugColors(enabled);
        }
    }
}
