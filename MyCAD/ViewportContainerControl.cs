using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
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
        private GsModelCLI _sceneModel = new GsModelCLI(GsModelRenderType.Main);
        private GsVisualStyle _currentStyle = GsVisualStyle.ShadedWithEdges;
        private bool _selectionMode = true;
        private bool _autoLod = true;
        private bool _lodDebugColors;
        public event Action<GsViewHwndHost>? ActiveViewportChanged;
        public event Action? ActiveViewportSizeChanged;
        public GsModelCLI SceneModel => _sceneModel;

        public void SetSceneModel(GsModelCLI model)
        {
            _sceneModel = model ?? throw new ArgumentNullException(nameof(model));
            foreach (var (_, host) in _viewports)
            {
                host.AttachModel(_sceneModel);
                host.SetVisualStyle(_currentStyle);
                host.SetSelectionMode(_selectionMode);
                host.SetAutoLod(_autoLod);
                host.SetLodDebugColors(_lodDebugColors);
            }
        }

        public GsViewHwndHost ActiveViewport =>
            _viewports.Count > 0 ? _viewports[Math.Clamp(_activeIndex, 0, _viewports.Count - 1)].Host : throw new InvalidOperationException();

        public Border? ActiveFrame =>
            _viewports.Count > 0 ? _viewports[Math.Clamp(_activeIndex, 0, _viewports.Count - 1)].Frame : null;

        public int ActiveIndex => _activeIndex;
        public int ViewportCount => _viewports.Count;

        public void ActivateViewport(int index) => SetActiveIndex(index);

        [DllImport("user32.dll")]
        private static extern bool IsChild(IntPtr hWndParent, IntPtr hWnd);

        public ViewportContainerControl()
        {
            SetLayout(ViewportLayoutMode.Single);
            Loaded += (_, _) =>
            {
                ComponentDispatcher.ThreadFilterMessage -= OnThreadFilterMessage;
                ComponentDispatcher.ThreadFilterMessage += OnThreadFilterMessage;
            };
            Unloaded += (_, _) => ComponentDispatcher.ThreadFilterMessage -= OnThreadFilterMessage;
        }

        private void OnThreadFilterMessage(ref MSG msg, ref bool handled)
        {
            const int WM_LBUTTONDOWN = 0x0201;
            const int WM_RBUTTONDOWN = 0x0204;
            const int WM_MBUTTONDOWN = 0x0207;
            const int WM_MOUSEACTIVATE = 0x0021;

            if (msg.message != WM_LBUTTONDOWN &&
                msg.message != WM_RBUTTONDOWN &&
                msg.message != WM_MBUTTONDOWN &&
                msg.message != WM_MOUSEACTIVATE)
                return;

            for (int i = 0; i < _viewports.Count; i++)
            {
                IntPtr hostHwnd = _viewports[i].Host.Handle;
                if (hostHwnd != IntPtr.Zero && (msg.hwnd == hostHwnd || IsChild(hostHwnd, msg.hwnd)))
                {
                    if (i != _activeIndex)
                        SetActiveIndex(i);
                    break;
                }
            }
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
            host.AttachModel(_sceneModel);   // gan truoc khi HWND duoc tao (BuildWindowCore)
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
                BorderBrush = new SolidColorBrush(Color.FromRgb(52, 80, 108)),
                Child = host,
                Margin = new Thickness(1)
            };
            frame.MouseDown += (_, _) => SetActiveIndex(idx);
            frame.SizeChanged += (_, _) =>
            {
                if (idx == _activeIndex)
                    ActiveViewportSizeChanged?.Invoke();
            };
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
                    ? new SolidColorBrush(Color.FromRgb(81, 146, 205))
                    : new SolidColorBrush(Color.FromRgb(52, 80, 108));
            }
            if (_viewports.Count > 0)
                ActiveViewportChanged?.Invoke(_viewports[_activeIndex].Host);
        }

        public void ClearScene()
        {
            _sceneModel.Clear();   // model tu invalidate moi viewport dang dung no
        }

        /// <summary>Them nhieu mesh vao model chung (BuildNode da luong C++); tra ve mang index.</summary>
        public int[] AddMeshesBatchToScene(CadMeshCLI[] meshes, uint[]? rgbColors = null)
        {
            int[] indices = _sceneModel.AddMeshesBatch(meshes, rgbColors);
            foreach (var (_, host) in _viewports) host.ZoomExtents();
            return indices;
        }

        public void ZoomExtentsAll()
        {
            foreach (var (_, host) in _viewports) host.ZoomExtents();
        }

        /// <summary>Them mesh vao model chung; tra ve index node (dung cho Select/Highlight).</summary>
        public int AddMeshToScene(CadMeshCLI mesh, float ox = 0, float oy = 0, float oz = 0, bool zoomExtents = false)
        {
            int index = _sceneModel.AddMesh(mesh, ox, oy, oz);
            if (zoomExtents)
            {
                foreach (var (_, host) in _viewports) host.ZoomExtents();
            }
            else
            {
                foreach (var (_, host) in _viewports) host.Invalidate();
            }
            return index;
        }

        private void SyncSceneToAll()
        {
            foreach (var (_, host) in _viewports)
            {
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

        public void SetSelectTool(GsSelectTool tool)
        {
            foreach (var (_, host) in _viewports) host.SetSelectTool(tool);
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
