using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    public sealed class GsViewHwndHost : HwndHost
    {
        private GsViewCLI? _gsView;
        private AcGsManagerCLI? _gsManager;
        private AcGsDeviceCLI? _gsDevice;
        private AcGsViewCLI? _acGsView;
        private AcGsModelCLI? _acGsModel;
        private CadMeshCLI? _pendingMesh;

        public AcGsManagerCLI? GsManager => _gsManager;
        public AcGsDeviceCLI? GsDevice => _gsDevice;
        public AcGsViewCLI? AcGsView => _acGsView;
        public AcGsModelCLI? GsModel => _acGsModel;

        protected override HandleRef BuildWindowCore(HandleRef hwndParent)
        {
            int w = Math.Max(100, (int)ActualWidth);
            int h = Math.Max(100, (int)ActualHeight);
            _gsView = new GsViewCLI(hwndParent.Handle, w, h);
            _gsManager = new AcGsManagerCLI();
            _gsDevice = _gsManager.CreateAutoCADDevice(hwndParent.Handle, w, h);
            _acGsModel = _gsManager.CreateAutoCADModel();
            _acGsView = _gsManager.CreateAutoCADView(_gsDevice, _gsView);
            if (_pendingMesh != null)
            {
                _gsView.SetMesh(_pendingMesh);
            }
            return new HandleRef(this, _gsView.Hwnd);
        }

        protected override void DestroyWindowCore(HandleRef hwnd)
        {
            _gsManager?.Dispose();
            _gsManager = null;
            _gsDevice = null;
            _acGsView = null;
            _acGsModel = null;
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

        public void SetVisualStyle(GsVisualStyle style) => _gsView?.SetVisualStyle(style);
        public void SetSelectionMode(bool enabled) => _gsView?.SetSelectionMode(enabled);
        public int GetSelectedIndex() => _gsView != null ? _gsView.GetSelectedIndex() : -1;
        public void SetSelectedIndex(int index) => _gsView?.SetSelectedIndex(index);
        public int PickAt(int sx, int sy) => _gsView != null ? _gsView.PickAt(sx, sy) : -1;
        public void SetAutoLod(bool enabled) => _gsView?.SetAutoLod(enabled);
        public void SetLodDebugColors(bool enabled) => _gsView?.SetLodDebugColors(enabled);
        public void GetLodStats(out int l0, out int l1, out int l2, out int l3)
        {
            if (_gsView != null) _gsView.GetLodStats(out l0, out l1, out l2, out l3);
            else { l0 = l1 = l2 = l3 = 0; }
        }
        public void GetCursorInfo(
            out int sx, out int sy,
            out float wx, out float wy, out float wz,
            out int snapType,
            out float snx, out float sny, out float snz)
        {
            if (_gsView != null) _gsView.GetCursorInfo(out sx, out sy, out wx, out wy, out wz, out snapType, out snx, out sny, out snz);
            else { sx = sy = snapType = 0; wx = wy = wz = snx = sny = snz = 0; }
        }
        public void SetCamera(float yawDeg, float pitchDeg) => _gsView?.SetCamera(yawDeg, pitchDeg);
        public void GetCamera(out float yawDeg, out float pitchDeg)
        {
            if (_gsView != null) _gsView.GetCamera(out yawDeg, out pitchDeg);
            else { yawDeg = 45f; pitchDeg = 35.264f; }
        }

        public void SetViewPreset(GsViewPreset preset) => _gsView?.SetViewPreset(preset);
        public void ZoomExtents() => _gsView?.ZoomExtents();
        public void Clear() => SetMesh(null);
    }
}
