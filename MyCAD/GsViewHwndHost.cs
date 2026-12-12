using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    public sealed class GsViewHwndHost : HwndHost
    {
        private const uint DefaultBackgroundColor = 0x111E30u;
        private GsViewCLI? _gsView;
        private AcGsManagerCLI? _gsManager;
        private AcGsDeviceCLI? _gsDevice;
        private AcGsViewCLI? _acGsView;
        private AcGsModelCLI? _acGsModel;
        private CadMeshCLI? _pendingMesh;
        private GsModelCLI? _sharedModel;

        public AcGsManagerCLI? GsManager => _gsManager;
        public AcGsDeviceCLI? GsDevice => _gsDevice;
        public AcGsViewCLI? AcGsView => _acGsView;
        public AcGsModelCLI? GsModel => _acGsModel;
        public GsViewCLI? NativeView => _gsView;

        protected override HandleRef BuildWindowCore(HandleRef hwndParent)
        {
            int w = Math.Max(100, (int)ActualWidth);
            int h = Math.Max(100, (int)ActualHeight);
            _gsView = new GsViewCLI(hwndParent.Handle, w, h);
            _gsView.BackgroundColor = DefaultBackgroundColor;
            _gsManager = new AcGsManagerCLI();
            _gsDevice = _gsManager.CreateAutoCADDevice(hwndParent.Handle, w, h);
            _acGsModel = _gsManager.CreateAutoCADModel();
            _acGsView = _gsManager.CreateAutoCADView(_gsDevice, _gsView);
            if (_sharedModel != null)
            {
                _gsView.AttachModel(_sharedModel);
                _gsView.ZoomExtents();
            }
            else if (_pendingMesh != null)
            {
                _gsView.SetMesh(_pendingMesh);
            }
            return new HandleRef(this, _gsView.Hwnd);
        }

        protected override void DestroyWindowCore(HandleRef hwnd)
        {
            _gsView?.AttachModel(null);
            _gsManager?.Dispose();          
            _gsManager = null;
            _gsDevice = null;
            _acGsView = null;
            _acGsModel = null;
            _gsView?.Dispose();             
            _gsView = null;
        }

        protected override void OnWindowPositionChanged(Rect rcBoundingBox)
        {
            base.OnWindowPositionChanged(rcBoundingBox);
            int w = Math.Max(1, (int)rcBoundingBox.Width);
            int h = Math.Max(1, (int)rcBoundingBox.Height);
            if (_gsDevice != null) _gsDevice.OnSize(w, h);
            else _gsView?.Resize(w, h);
        }

        // ---------------------------------------------------------------- Model
        /// <summary>Gan model dung chung (OdGsModel). null = quay ve model rieng cua view.</summary>
        public void AttachModel(GsModelCLI? model)
        {
            _sharedModel = model;
            _gsView?.AttachModel(model);
        }

        public void AddOverlayModel(GsModelCLI model) => _gsView?.AddModel(model);
        public void RemoveOverlayModel(GsModelCLI model) => _gsView?.EraseModel(model);

        public void SetMesh(CadMeshCLI? mesh)
        {
            _pendingMesh = mesh;
            if (_gsView != null)
            {
                if (mesh == null) _gsView.Clear();
                else _gsView.SetMesh(mesh);
            }
        }

        public void AddMesh(CadMeshCLI mesh, float ox = 0, float oy = 0, float oz = 0) =>
            _gsView?.AddMesh(mesh, ox, oy, oz);

        public void Clear() => SetMesh(null);

        // ---------------------------------------------------------- Render mode
        public GsVisualStyle CurrentVisualStyle { get; private set; } = GsVisualStyle.ShadedWithEdges;
        public string CurrentViewName { get; private set; } = "SE Isometric";

        public void SetVisualStyle(GsVisualStyle style)
        {
            CurrentVisualStyle = style;
            _gsView?.SetVisualStyle(style);
        }
        public void SetAutoLod(bool enabled) => _gsView?.SetAutoLod(enabled);
        public void SetLodDebugColors(bool enabled) => _gsView?.SetLodDebugColors(enabled);
        public void GetLodStats(out int l0, out int l1, out int l2, out int l3)
        {
            if (_gsView != null) _gsView.GetLodStats(out l0, out l1, out l2, out l3);
            else { l0 = l1 = l2 = l3 = 0; }
        }

        // --------------------------------------------------------------- Device
        public void Invalidate() => _gsView?.Invalidate();
        public void SetGridVisible(bool visible) => _gsView?.SetGridVisible(visible);
        public uint BackgroundColor
        {
            get => _gsView?.BackgroundColor ?? DefaultBackgroundColor;
            set { if (_gsView != null) _gsView.BackgroundColor = value; }
        }

        // ------------------------------------------------------------ Selection
        public void SetSelectionMode(bool enabled) => _gsView?.SetSelectionMode(enabled);
        public void SetPickMode(bool enabled) => _gsView?.SetPickMode(enabled);
        public bool PopPendingPick(out Vec3CLI point)
        {
            if (_gsView != null) return _gsView.PopPendingPick(out point);
            point = default;
            return false;
        }
        public void SetJigRubberBand(bool active, Vec3CLI basePoint, bool ortho, uint rgb) =>
            _gsView?.SetJigRubberBand(active, basePoint, ortho, rgb);
        public void SetJigSegments(Vec3CLI[] pts, uint rgb) => _gsView?.SetJigSegments(pts, rgb);
        public void ClearJig() => _gsView?.ClearJig();
        public int GetSelectedIndex() => _gsView != null ? _gsView.GetSelectedIndex() : -1;
        public void SetSelectedIndex(int index) => _gsView?.SetSelectedIndex(index);
        public int PickAt(int sx, int sy) => _gsView != null ? _gsView.PickAt(sx, sy) : -1;
        public int Select(int x0, int y0, int x1, int y1, GsSelectionMode mode = GsSelectionMode.Auto, bool append = false) =>
            _gsView != null ? _gsView.Select(x0, y0, x1, y1, mode, append) : 0;
        public int SelectedCount => _gsView?.SelectedCount ?? 0;
        public int[] GetSelectedIndices() => _gsView?.GetSelectedIndices() ?? Array.Empty<int>();
        public void ClearSelection() => _gsView?.ClearSelection();
        public void SetSelectTool(GsSelectTool tool) => _gsView?.SetSelectTool(tool);
        public GsSelectTool GetSelectTool() => _gsView?.GetSelectTool() ?? GsSelectTool.Auto;
        public int SelectAll() => _gsView?.SelectAll() ?? 0;

        public void GetCursorInfo(
            out int sx, out int sy,
            out float wx, out float wy, out float wz,
            out int snapType,
            out float snx, out float sny, out float snz)
        {
            if (_gsView != null) _gsView.GetCursorInfo(out sx, out sy, out wx, out wy, out wz, out snapType, out snx, out sny, out snz);
            else { sx = sy = snapType = 0; wx = wy = wz = snx = sny = snz = 0; }
        }

        public void ScreenToWorldRay(int screenX, int screenY, out Vec3CLI origin, out Vec3CLI direction)
        {
            if (_gsView != null) _gsView.ScreenToWorldRay(screenX, screenY, out origin, out direction);
            else { origin = default; direction = new Vec3CLI { X = 0, Y = 0, Z = -1 }; }
        }

        // --------------------------------------------------------------- Camera
        public void SetCamera(float yawDeg, float pitchDeg) => _gsView?.SetCamera(yawDeg, pitchDeg);
        public void GetCamera(out float yawDeg, out float pitchDeg)
        {
            if (_gsView != null) _gsView.GetCamera(out yawDeg, out pitchDeg);
            else { yawDeg = -45f; pitchDeg = 35.264f; }
        }

        public bool IsPerspective
        {
            get => _gsView?.IsPerspective ?? true;
            set { if (_gsView != null) _gsView.IsPerspective = value; }
        }

        public void SetViewPreset(GsViewPreset preset)
        {
            CurrentViewName = preset switch
            {
                GsViewPreset.Top => "Top",
                GsViewPreset.Bottom => "Bottom",
                GsViewPreset.Front => "Front",
                GsViewPreset.Back => "Back",
                GsViewPreset.Left => "Left",
                GsViewPreset.Right => "Right",
                _ => "SE Isometric"
            };
            _gsView?.SetViewPreset(preset);
        }
        public void ZoomExtents() => _gsView?.ZoomExtents();
        public bool GetExtents(out Vec3CLI minPoint, out Vec3CLI maxPoint)
        {
            if (_gsView != null) return _gsView.GetExtents(out minPoint, out maxPoint);
            minPoint = maxPoint = default;
            return false;
        }
        public void ZoomWindow(int x0, int y0, int x1, int y1) => _gsView?.ZoomWindow(x0, y0, x1, y1);
        public void ZoomAt(int sx, int sy, float factor) => _gsView?.ZoomAt(sx, sy, factor);
        public void PanPixels(int dx, int dy) => _gsView?.PanPixels(dx, dy);
        public void Orbit(float yawDeltaDeg, float pitchDeltaDeg) => _gsView?.Orbit(yawDeltaDeg, pitchDeltaDeg);
        public void Roll(float angleDeg) => _gsView?.Roll(angleDeg);

        // ------------------------------------------------- API theo ODA (OdGsView)
        public GsRenderMode RenderMode
        {
            get => _gsView?.RenderMode ?? GsRenderMode.GouraudShadedWithWireframe;
            set { if (_gsView != null) _gsView.RenderMode = value; }
        }
        public float LensLength
        {
            get => _gsView?.LensLength ?? 50f;
            set { if (_gsView != null) _gsView.LensLength = value; }
        }
        public void SetFrontClip(bool enable, float distance) => _gsView?.SetFrontClip(enable, distance);
        public void SetBackClip(bool enable, float distance) => _gsView?.SetBackClip(enable, distance);
        public void OrbitCamera(float xRad, float yRad) => _gsView?.OrbitCamera(xRad, yRad);
        public void PanCamera(float xRad, float yRad) => _gsView?.PanCamera(xRad, yRad);
        public void ZoomExtents(Vec3CLI min, Vec3CLI max) => _gsView?.ZoomExtents(min, max);
        public int SelectPoints(int[] xy, GsSelectionMode mode, bool append = false) =>
            _gsView != null ? _gsView.SelectPoints(xy, mode, append) : 0;

        public bool GetView(out Vec3CLI position, out Vec3CLI target, out Vec3CLI up,
                            out float fieldWidth, out float fieldHeight, out bool perspective)
        {
            if (_gsView != null)
            {
                _gsView.GetView(out position, out target, out up, out fieldWidth, out fieldHeight, out perspective);
                return true;
            }
            position = target = up = default;
            fieldWidth = fieldHeight = 0;
            perspective = false;
            return false;
        }

        public void SetView(Vec3CLI position, Vec3CLI target, Vec3CLI up, float fieldWidth, float fieldHeight, bool perspective) =>
            _gsView?.SetView(position, target, up, fieldWidth, fieldHeight, perspective);

        public bool WorldToScreen(Vec3CLI world, out float sx, out float sy)
        {
            if (_gsView != null) return _gsView.WorldToScreen(world, out sx, out sy);
            sx = sy = 0;
            return false;
        }
    }
}
