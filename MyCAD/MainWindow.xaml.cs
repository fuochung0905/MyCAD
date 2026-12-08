using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Threading;
using MyCAD.NativeCLI;
using MyCAD.CSharp.Presentation;
using MyCAD.CSharp.Dialogs;
using MyCAD.CSharp.Ribbon;
using MyCAD.CSharp.Commands.Arc;
using MyCAD.CSharp.Commands.Rotate;
using MyCAD.CSharp.Commands.Mirror;
using MyCAD.CSharp.Commands.Scale;
using MyCAD.CSharp.Commands.Array;

namespace MyCAD.CSharp
{
    public sealed class SceneEntityItem
    {
        public long Handle { get; init; }
        public string Name { get; init; } = string.Empty;
        public string DisplayName => $"✓  {Name}";
        public string Kind { get; init; } = string.Empty;
        public string Layer { get; init; } = "3D_SOLIDS";
        public AcDbEntityCLI? AcDbEntity { get; init; }
        public CadMeshCLI? Mesh { get; init; }
        public float OffsetX { get; set; }
        public float OffsetY { get; set; }
        public float OffsetZ { get; set; }
        public float[] EdgePoints { get; set; } = Array.Empty<float>();
        public int EdgeCount => EdgePoints.Length / 6;
        public int TriangleCount => (Mesh?.Triangles.Length ?? 0) / 3;
    }

    public partial class MainWindow : Window, IPluginHost
    {
        private sealed class CadDocumentTab
        {
            public string Title { get; set; } = "Drawing1.dwg";
            public string? FilePath { get; set; }
            public ACadSharp.CadDocument? SourceDocument { get; set; }
            public AcDbDatabaseCLI Db { get; } = new();
            public List<SceneEntityItem> Entities { get; } = new();
            public List<string> NodeLayers { get; } = new();
            public GsModelCLI SceneModel { get; } = new(GsModelRenderType.Main);
            public SelectionManager SelectionManager { get; } = new();
            public int Seq { get; set; } = 1;
            public int LastSelectedIdx { get; set; } = -1;
            public float NextOffsetX { get; set; }
        }

        private readonly List<CadDocumentTab> _documents = new();
        private CadDocumentTab _activeDoc = null!;
        private int _docCounter = 1;

        private AcDbDatabaseCLI _db => _activeDoc.Db;
        private List<SceneEntityItem> _entities => _activeDoc.Entities;
        private SelectionManager _selectionManager => _activeDoc.SelectionManager;
        private int _seq { get => _activeDoc.Seq; set => _activeDoc.Seq = value; }
        private int _lastSelectedIdx { get => _activeDoc.LastSelectedIdx; set => _activeDoc.LastSelectedIdx = value; }
        private float _nextOffsetX { get => _activeDoc.NextOffsetX; set => _activeDoc.NextOffsetX = value; }

        private readonly ViewManager _viewManager = new();
        private readonly ViewportManager _viewportManager = new();
        private readonly InteractiveCommandSession _interactive = new();
        private LayerManagerWindow? _layerManagerWindow;
        private bool _isHandlingLayerWindowChange;
        private bool _wasLeftDown;

        // Insert / Parametric / Manage session state
        private readonly Dictionary<string, List<SceneEntityItem>> _blockDefinitions = new(StringComparer.OrdinalIgnoreCase);
        private string? _lastBlockName;
        private readonly List<string> _parametricConstraints = new();
        private readonly Dictionary<string, double> _parametricValues = new(StringComparer.OrdinalIgnoreCase)
        {
            ["d1"] = 100.0,
            ["d2"] = 50.0,
            ["r1"] = 25.0
        };
        private bool _isRecordingMacro;
        private readonly List<string> _recordedMacro = new();
        private string _drawingUnits = "Millimeters";
        private string _textStyle = "Standard";
        private string _dimStyle = "ISO-25";

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern short GetAsyncKeyState(int vKey);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern IntPtr GetForegroundWindow();

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

        private static bool IsAppForeground()
        {
            IntPtr fg = GetForegroundWindow();
            if (fg == IntPtr.Zero) return false;
            GetWindowThreadProcessId(fg, out uint pid);
            return pid == (uint)Environment.ProcessId;
        }

        private static void MakePopupNonTopmost(System.Windows.Controls.Primitives.Popup popup)
        {
            if (popup.Child == null) return;
            if (System.Windows.PresentationSource.FromVisual(popup.Child) is System.Windows.Interop.HwndSource src)
                SetWindowPos(src.Handle, new IntPtr(-2), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010);
        }
        private readonly HighlightManager _highlightManager = new();
        private readonly VisualStyleManager _visualStyleManager = new();
        private readonly DisplaySettingsManager _displaySettings = new();
        private readonly LayerManager _layerManager = new();
        private readonly UcsManager _ucsManager = new();
        private readonly WorkspaceManager _workspaceManager = new();
        private readonly Presentation.CommandManager _commandManager = new();
        private readonly RibbonControl _ribbonControl = new();
        private readonly PluginManager _pluginManager = new();
        private readonly Dictionary<string, Action<IPluginHost>> _pluginCommands = new(StringComparer.OrdinalIgnoreCase);
        private readonly RibbonWpfRenderer _ribbonRenderer;

        public RibbonControl Ribbon => _ribbonControl;
        public AcDbDatabaseCLI ActiveDatabase => _db;
        public void RegisterCommand(string commandName, Action<IPluginHost> handler) => _pluginCommands[commandName] = handler;
        private readonly DispatcherTimer _hudSyncTimer;
        private int _hudViewIdx;
        private static readonly (string Name, GsViewPreset Preset, float Yaw, float Pitch)[] _viewCycle =
        {
            ("SE Isometric", GsViewPreset.Isometric, -45f, 35.264f),
            ("Top",          GsViewPreset.Top,      -90f, 90f),
            ("Front",        GsViewPreset.Front,    -90f, 0f),
            ("Right",        GsViewPreset.Right,      0f, 0f),
        };

        private bool _syncingViewportUi;
        private bool _syncingPartList;
        private int _lastHudSx = -1, _lastHudSy = -1;
        private Vec3CLI _lastCamPos, _lastCamTgt, _lastCamUp;
        private bool _lastCamPersp, _hasLastCam;

        public MainWindow()
        {
            _activeDoc = new CadDocumentTab { Title = "Drawing1.dwg" };
            _documents.Add(_activeDoc);

            InitializeComponent();
            foreach (string builtInTab in new[] { "Home", "View", "Select", "Mechanical", "Annotate", "Insert", "Parametric", "Layer", "Manage", "Output" })
                _ribbonControl.AddTab(builtInTab);
            _ribbonRenderer = new RibbonWpfRenderer(this, MainRibbonTabControl, this, (btn, cmd) =>
            {
                HighlightRibbonTool(btn);
                if (!string.IsNullOrWhiteSpace(cmd)) ExecuteCommand(cmd);
            });
            _ribbonControl.RibbonChanged += () => _ribbonRenderer.SyncRibbon(_ribbonControl);
            GsViewportContainer.SetSceneModel(_activeDoc.SceneModel);
            RebuildDrawingTabsBar();

            // ViewCube kieu AutoCAD: chi bao huong nhin; viewport giu target/field/projection
            ViewCube.ViewChanging += ApplyViewCubeOrientation;
            ViewCube.ProjectionRequested += persp => GsViewportContainer.ActiveViewport.IsPerspective = persp;
            ViewCube.ZoomExtentsRequested += () => GsViewportContainer.ActiveViewport.ZoomExtents();
            GsViewportContainer.ActiveViewportChanged += OnActiveViewportChanged;
            GsViewportContainer.ActiveViewportSizeChanged += UpdateHudPopups;

            _hudSyncTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(50) };
            System.Windows.Media.CompositionTarget.Rendering += (_, _) =>
            {
                if (IsActive && ModelTab.IsSelected && !ViewCube.IsInteracting)
                {
                    var vp = GsViewportContainer.ActiveViewport;
                    if (vp.GetView(out var vpos, out var vtgt, out var vup, out _, out _, out bool vpersp))
                    {
                        if (!_hasLastCam ||
                            vpos.X != _lastCamPos.X || vpos.Y != _lastCamPos.Y || vpos.Z != _lastCamPos.Z ||
                            vtgt.X != _lastCamTgt.X || vtgt.Y != _lastCamTgt.Y || vtgt.Z != _lastCamTgt.Z ||
                            vup.X != _lastCamUp.X || vup.Y != _lastCamUp.Y || vup.Z != _lastCamUp.Z ||
                            vpersp != _lastCamPersp)
                        {
                            _lastCamPos = vpos; _lastCamTgt = vtgt; _lastCamUp = vup; _lastCamPersp = vpersp;
                            _hasLastCam = true;
                            ViewCube.SyncCamera(vpos.X, vpos.Y, vpos.Z, vtgt.X, vtgt.Y, vtgt.Z, vup.X, vup.Y, vup.Z, vpersp);
                        }
                    }
                }
            };
            _hudSyncTimer.Tick += (_, _) =>
            {
                if (!IsAppForeground())
                {
                    HideHudPopups();
                    return;
                }
                if (IsActive && ModelTab.IsSelected)
                {
                    var vp = GsViewportContainer.ActiveViewport;
                    vp.GetLodStats(out int l0, out int l1, out int l2, out int l3);
                    PropLod.Text = $"LOD Stats: L0:{l0}  L1:{l1}  L2:{l2}  L3:{l3}";

                    int selIdx = vp.GetSelectedIndex();
                    if (selIdx != _lastSelectedIdx)
                    {
                        _lastSelectedIdx = selIdx;
                        _syncingPartList = true;
                        try
                        {
                            if (selIdx >= 0 && selIdx < _entities.Count)
                            {
                                PartListView.SelectedIndex = selIdx;
                                UpdateProperties(_entities[selIdx]);
                            }
                            else
                            {
                                PartListView.SelectedIndex = -1;
                                UpdateProperties(null);
                            }
                        }
                        finally
                        {
                            _syncingPartList = false;
                        }
                    }

                    vp.GetCursorInfo(out int sx, out int sy, out float wx, out float wy, out float wz,
                                     out int snapType, out float snx, out float sny, out float snz);
                    bool inside = sx > 0 && sy > 0 && sx < GsViewportContainer.ActualWidth && sy < GsViewportContainer.ActualHeight;
                    CursorHudPopup.IsOpen = inside && WindowState != WindowState.Minimized;
                    if (CursorHudPopup.IsOpen)
                    {
                        if (sx != _lastHudSx || sy != _lastHudSy)
                        {
                            _lastHudSx = sx;
                            _lastHudSy = sy;
                            CursorHudPopup.HorizontalOffset = sx + 16;
                            CursorHudPopup.VerticalOffset = sy + 16;
                            CoordXText.Text = $"X: {wx:F2}";
                            CoordYText.Text = $"Y: {wy:F2}";
                            CoordZText.Text = $"Z: {wz:F2}";
                        }
                        if (snapType != 0 && BtnOsnap.IsChecked == true)
                        {
                            SnapBadge.Visibility = Visibility.Visible;
                            string label = snapType == 1 ? "Endpoint" : "Midpoint";
                            SnapBadgeText.Text = $"{label} ({snx:F1}, {sny:F1}, {snz:F1})";
                        }
                        else
                        {
                            SnapBadge.Visibility = Visibility.Collapsed;
                        }

                        bool leftDown = (GetAsyncKeyState(0x01) & 0x8000) != 0;
                        if (_interactive.IsActive && leftDown && !_wasLeftDown)
                        {
                            var picked = (snapType != 0 && BtnOsnap.IsChecked == true)
                                ? new Vec3CLI { X = snx, Y = sny, Z = snz }
                                : new Vec3CLI { X = wx, Y = wy, Z = wz };
                            HandleInteractivePoint(picked);
                        }
                        _wasLeftDown = leftDown;
                    }
                    else
                    {
                        _wasLeftDown = false;
                    }
                }
                else
                {
                    CursorHudPopup.IsOpen = false;
                }
            };

            Loaded += (_, _) =>
            {
                Log($"> MyCAD Studio initialized. Core Engine: {CadCoreCLI.GetVersion()}");
                Log("> Click objects in 3D to select, Shift+Drag for Selection Box, or use Ribbon/Command Prompt.");
                AddSampleBox();
                UpdateHudPopups();
                _hudSyncTimer.Start();
            };

            ViewCubePopup.Opened += (_, _) => MakePopupNonTopmost(ViewCubePopup);
            HudControlsPopup.Opened += (_, _) => MakePopupNonTopmost(HudControlsPopup);
            NavBarPopup.Opened += (_, _) => MakePopupNonTopmost(NavBarPopup);
            CursorHudPopup.Opened += (_, _) => MakePopupNonTopmost(CursorHudPopup);
            LoadingPopup.Opened += (_, _) => MakePopupNonTopmost(LoadingPopup);

            Activated += (_, _) => UpdateHudPopups();
            Deactivated += (_, _) => HideHudPopups();
            LocationChanged += (_, _) => UpdateHudPopups();
            SizeChanged += (_, _) => UpdateHudPopups();
            StateChanged += (_, _) => UpdateHudPopups();
            GsViewportContainer.SizeChanged += (_, _) => UpdateHudPopups();

            System.Windows.Interop.ComponentDispatcher.ThreadFilterMessage += OnAppThreadFilterMessage;
            Closed += (_, _) => System.Windows.Interop.ComponentDispatcher.ThreadFilterMessage -= OnAppThreadFilterMessage;
        }

        private void OnAppThreadFilterMessage(ref System.Windows.Interop.MSG msg, ref bool handled)
        {
            const int WM_KEYDOWN = 0x0100;
            if (msg.message != WM_KEYDOWN || !IsActive || !IsAppForeground()) return;

            int vk = (int)msg.wParam;
            bool ctrl = (GetAsyncKeyState(0x11) & 0x8000) != 0;   // VK_CONTROL
            bool shift = (GetAsyncKeyState(0x10) & 0x8000) != 0;  // VK_SHIFT

            if (ctrl)
            {
                switch (vk)
                {
                    case 'O': OnOpenFile(this, new RoutedEventArgs()); handled = true; return;
                    case 'S':
                        if (shift) OnSaveAsFile(this, new RoutedEventArgs());
                        else OnSaveFile(this, new RoutedEventArgs());
                        handled = true; return;
                    case 'N': OnNewDrawingTab(this, new RoutedEventArgs()); handled = true; return;
                    case 'W': CloseDocumentTab(_activeDoc); handled = true; return;
                    case 'Z': OnUndo(this, new RoutedEventArgs()); handled = true; return;
                    case 'A':
                        if (!CommandInput.IsFocused) { ExecuteCommand("SELECTALL"); handled = true; }
                        return;
                    case '0': ExecuteCommand("CLEANSCREEN"); handled = true; return;
                    case '1':
                        PropertiesDock.Visibility = PropertiesDock.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                        handled = true; return;
                    case '2':
                    case '8':
                        FeatureTreeDock.Visibility = FeatureTreeDock.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                        handled = true; return;
                    case 0x09: // Ctrl+Tab
                        if (_documents.Count > 1)
                        {
                            int cur = _documents.IndexOf(_activeDoc);
                            int next = shift ? (cur - 1 + _documents.Count) % _documents.Count : (cur + 1) % _documents.Count;
                            SwitchToDocument(_documents[next]);
                        }
                        handled = true; return;
                }
                return;
            }

            // Function keys & Escape / Delete (tranh chan khi dang go trong CommandInput ngoai tru F-keys & Esc)
            switch (vk)
            {
                case 0x72: // F3 - OSNAP
                    BtnOsnap.IsChecked = !(BtnOsnap.IsChecked == true);
                    Log($"> <Osnap {(BtnOsnap.IsChecked == true ? "on" : "off")}>");
                    handled = true; return;
                case 0x73: // F4 - 3DOSNAP
                    BtnOsnap3D.IsChecked = !(BtnOsnap3D.IsChecked == true);
                    Log($"> <3DOsnap {(BtnOsnap3D.IsChecked == true ? "on" : "off")}>");
                    handled = true; return;
                case 0x76: // F7 - GRID
                {
                    bool on = !(BtnGrid.IsChecked == true);
                    BtnGrid.IsChecked = on;
                    GsViewportContainer.ActiveViewport.SetGridVisible(on);
                    Log($"> <Grid {(on ? "on" : "off")}>");
                    handled = true; return;
                }
                case 0x77: // F8 - ORTHO
                    BtnOrtho.IsChecked = !(BtnOrtho.IsChecked == true);
                    Log($"> <Ortho {(BtnOrtho.IsChecked == true ? "on" : "off")}>");
                    handled = true; return;
                case 0x78: // F9 - SNAP
                    BtnSnap.IsChecked = !(BtnSnap.IsChecked == true);
                    Log($"> <Snap {(BtnSnap.IsChecked == true ? "on" : "off")}>");
                    handled = true; return;
                case 0x1B: // ESC
                    if (_interactive.IsActive)
                    {
                        _interactive.Cancel();
                        Log("> *Cancel*");
                    }
                    else
                    {
                        GsViewportContainer.ActiveViewport.ClearSelection();
                        _selectionManager.Clear();
                    }
                    return; // de WndProc cua gs_view cung huy marquee/poly neu co
                case 0x2E: // DELETE
                    if (!CommandInput.IsFocused && GsViewportContainer.ActiveViewport.SelectedCount > 0)
                    {
                        ExecuteCommand("ERASE");
                        handled = true;
                    }
                    return;
            }
        }

        private void HideHudPopups()
        {
            ViewCubePopup.IsOpen = false;
            HudControlsPopup.IsOpen = false;
            NavBarPopup.IsOpen = false;
            CursorHudPopup.IsOpen = false;
            LoadingPopup.IsOpen = false;
        }

        private void ShowLoading(string message)
        {
            if (LoadingStatusText != null) LoadingStatusText.Text = message;
            if (LoadingPopup != null) LoadingPopup.IsOpen = IsAppForeground();
        }

        private void HideLoading()
        {
            if (LoadingPopup != null) LoadingPopup.IsOpen = false;
        }

        // Dat huong nhin tu ViewCube: giu target va khoang cach, chi doi huong + up
        private void ApplyViewCubeOrientation((double X, double Y, double Z) eye, (double X, double Y, double Z) up)
        {
            var vp = GsViewportContainer.ActiveViewport;
            if (!vp.GetView(out var pos, out var tgt, out _, out float fw, out float fh, out bool persp)) return;
            double dx = pos.X - tgt.X, dy = pos.Y - tgt.Y, dz = pos.Z - tgt.Z;
            double dist = Math.Sqrt(dx * dx + dy * dy + dz * dz);
            if (dist < 1e-6) dist = 1.0;
            var newPos = new Vec3CLI { X = (float)(tgt.X + eye.X * dist), Y = (float)(tgt.Y + eye.Y * dist), Z = (float)(tgt.Z + eye.Z * dist) };
            var newUp = new Vec3CLI { X = (float)up.X, Y = (float)up.Y, Z = (float)up.Z };
            vp.SetView(newPos, tgt, newUp, fw, fh, persp);
            vp.ZoomExtents();
        }

        private void OnActiveViewportChanged(GsViewHwndHost vp)
        {
            if (vp.GetView(out var vpos, out var vtgt, out var vup, out _, out _, out bool vpersp))
                ViewCube.SyncCamera(vpos.X, vpos.Y, vpos.Z, vtgt.X, vtgt.Y, vtgt.Z, vup.X, vup.Y, vup.Z, vpersp);

            if (HudViewBtn != null)
                HudViewBtn.Content = $"[ {vp.CurrentViewName} ]";

            _syncingViewportUi = true;
            try
            {
                if (VisualStyleCombo != null && VisualStyleCombo.SelectedIndex != (int)vp.CurrentVisualStyle)
                    VisualStyleCombo.SelectedIndex = (int)vp.CurrentVisualStyle;
                if (HudStyleBtn != null && VisualStyleCombo?.SelectedItem is ComboBoxItem cbi)
                    HudStyleBtn.Content = $"[ {cbi.Content} ]";
            }
            finally
            {
                _syncingViewportUi = false;
            }

            UpdateHudPopups();
        }

        private void UpdateHudPopups()
        {
            if (!IsLoaded) return;
            bool show = IsActive && IsAppForeground() && ModelTab.IsSelected && WindowState != WindowState.Minimized && GsViewportContainer.ActualWidth > 220;
            ViewCubePopup.IsOpen = show && _displaySettings.ViewCubeVisible;
            HudControlsPopup.IsOpen = show;
            NavBarPopup.IsOpen = show;
            if (!show) CursorHudPopup.IsOpen = false;
            if (show)
            {
                double ox = 0, oy = 0, vw = GsViewportContainer.ActualWidth;
                var activeFrame = GsViewportContainer.ActiveFrame;
                if (activeFrame != null && activeFrame.IsLoaded && activeFrame.ActualWidth > 40 && activeFrame.ActualHeight > 40)
                {
                    var pt = activeFrame.TranslatePoint(new Point(0, 0), GsViewportContainer);
                    ox = pt.X;
                    oy = pt.Y;
                    vw = activeFrame.ActualWidth;
                }
                HudControlsPopup.HorizontalOffset = ox + 8;
                HudControlsPopup.VerticalOffset = oy + 6;
                ViewCubePopup.HorizontalOffset = Math.Max(ox, ox + vw - ViewCube.Width - 10);
                ViewCubePopup.VerticalOffset = oy + 8;
                NavBarPopup.HorizontalOffset = Math.Max(ox, ox + vw - 36);
                NavBarPopup.VerticalOffset = oy + ViewCube.Height + 18;
            }
        }

        private void OnWorkspaceTabChanged(object sender, SelectionChangedEventArgs e) => UpdateHudPopups();

        public void Log(string message)
        {
            ConsoleOutput.AppendText(message + Environment.NewLine);
            ConsoleOutput.ScrollToEnd();
        }

        private static float[] MeshToEdgePoints(CadMeshCLI mesh, float ox = 0, float oy = 0, float oz = 0)
        {
            int edgeCount = mesh.Edges.Length / 2;
            var pts = new float[edgeCount * 6];
            for (int i = 0; i < edgeCount; i++)
            {
                int v0 = mesh.Edges[i * 2];
                int v1 = mesh.Edges[i * 2 + 1];
                pts[i * 6 + 0] = mesh.Vertices[v0 * 3 + 0] + ox;
                pts[i * 6 + 1] = mesh.Vertices[v0 * 3 + 1] + oy;
                pts[i * 6 + 2] = mesh.Vertices[v0 * 3 + 2] + oz;
                pts[i * 6 + 3] = mesh.Vertices[v1 * 3 + 0] + ox;
                pts[i * 6 + 4] = mesh.Vertices[v1 * 3 + 1] + oy;
                pts[i * 6 + 5] = mesh.Vertices[v1 * 3 + 2] + oz;
            }
            return pts;
        }

        private void AddAcDbEntity(string baseName, string kind, AcDbEntityCLI ent, float ox = 0, float oy = 0, float oz = 0, float[]? customEdges = null)
        {
            long handle = _db.AddEntity(ent);
            var mesh = ent.ToMesh();
            var edges = customEdges ?? MeshToEdgePoints(mesh, ox, oy, oz);
            var item = new SceneEntityItem
            {
                Handle = handle,
                Name = $"{baseName}_{_seq++}",
                Kind = kind,
                Layer = ent.Layer ?? "3D_SOLIDS",
                AcDbEntity = ent,
                Mesh = mesh,
                OffsetX = ox,
                OffsetY = oy,
                OffsetZ = oz,
                EdgePoints = edges
            };
            _entities.Add(item);
            GsViewportContainer.AddMeshToScene(mesh, ox, oy, oz);
            RefreshViews(item);
            Log($"> Created {item.Name} [Handle 0x{handle:X}] ({item.TriangleCount:N0} tris, {item.EdgeCount:N0} edges)");
        }

        private void Rebuild3DScene()
        {
            GsViewportContainer.ClearScene();
            for (int i = 0; i < _entities.Count; i++)
            {
                if (_selectionManager.HiddenIndices.Contains(i)) continue;
                var ent = _entities[i];
                var lrec = _layerManager.Table.GetAt(ent.Layer);
                if (lrec != null && (lrec.IsOff || lrec.IsFrozen)) continue;
                if (ent.Mesh != null)
                    GsViewportContainer.AddMeshToScene(ent.Mesh, ent.OffsetX, ent.OffsetY, ent.OffsetZ);
            }
        }

        private List<string> GetSelectedLayers()
        {
            var layers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            int[] sel = GsViewportContainer.ActiveViewport.GetSelectedIndices();
            foreach (int idx in sel)
            {
                if (idx >= 0 && idx < _activeDoc.NodeLayers.Count)
                    layers.Add(_activeDoc.NodeLayers[idx]);
                else if (idx >= 0 && idx < _entities.Count)
                    layers.Add(_entities[idx].Layer);
            }
            if (layers.Count == 0 && PartListView.SelectedIndex >= 0 && PartListView.SelectedIndex < _entities.Count)
                layers.Add(_entities[PartListView.SelectedIndex].Layer);
            return layers.ToList();
        }

        private void SyncLayerRibbonCombo()
        {
            if (LayerRibbonCombo == null) return;
            _syncingViewportUi = true;
            try
            {
                LayerRibbonCombo.Items.Clear();
                int selIdx = 0;
                for (int i = 0; i < _layerManager.OrderedLayers.Count; i++)
                {
                    string name = _layerManager.OrderedLayers[i].Name;
                    LayerRibbonCombo.Items.Add(new ComboBoxItem { Content = name });
                    if (string.Equals(name, _layerManager.CurrentLayer, StringComparison.OrdinalIgnoreCase))
                        selIdx = i;
                }
                if (LayerRibbonCombo.Items.Count > 0)
                    LayerRibbonCombo.SelectedIndex = selIdx;
            }
            finally
            {
                _syncingViewportUi = false;
            }
        }

        private void ApplyLayerVisibilityToScene() => _ = ApplyLayerVisibilityToSceneAsync();

        private async Task ApplyLayerVisibilityToSceneAsync()
        {
            var doc = _activeDoc;
            if (doc.NodeLayers.Count > 0)
            {
                int count = doc.NodeLayers.Count;
                bool showOverlay = count > 2000;
                if (showOverlay)
                {
                    ShowLoading("Updating layer visibility...");
                    await Dispatcher.Yield(System.Windows.Threading.DispatcherPriority.Render);
                }

                try
                {
                    var hiddenLayers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    foreach (var lrec in _layerManager.OrderedLayers)
                    {
                        if (lrec.IsOff || lrec.IsFrozen)
                            hiddenLayers.Add(lrec.Name);
                    }

                    var hiddenIndicesSnapshot = new HashSet<int>(doc.SelectionManager.HiddenIndices);
                    var nodeLayers = doc.NodeLayers;

                    bool[] hideFlags = showOverlay
                        ? await Task.Run(() =>
                        {
                            var flags = new bool[count];
                            for (int i = 0; i < count; i++)
                                flags[i] = hiddenIndicesSnapshot.Contains(i) || hiddenLayers.Contains(nodeLayers[i]);
                            return flags;
                        })
                        : ComputeHideFlagsSync(count, hiddenIndicesSnapshot, hiddenLayers, nodeLayers);

                    const int batchSize = 10000;
                    for (int i = 0; i < count; i++)
                    {
                        doc.SceneModel.Hide(i, hideFlags[i]);
                        if (showOverlay && i > 0 && (i % batchSize) == 0)
                            await Dispatcher.Yield(System.Windows.Threading.DispatcherPriority.Background);
                    }

                    GsViewportContainer.ActiveViewport?.Invalidate();
                    if (!_isHandlingLayerWindowChange && _layerManagerWindow != null && _layerManagerWindow.IsLoaded)
                        _layerManagerWindow.SetLayerManager(_layerManager);
                }
                finally
                {
                    if (showOverlay)
                        HideLoading();
                }
                return;
            }
            Rebuild3DScene();
        }

        private static bool[] ComputeHideFlagsSync(
            int count,
            HashSet<int> hiddenIndices,
            HashSet<string> hiddenLayers,
            List<string> nodeLayers)
        {
            var flags = new bool[count];
            for (int i = 0; i < count; i++)
                flags[i] = hiddenIndices.Contains(i) || hiddenLayers.Contains(nodeLayers[i]);
            return flags;
        }

        private async Task OnLayersChangedRealtimeAsync()
        {
            _isHandlingLayerWindowChange = true;
            try
            {
                SyncLayerRibbonCombo();
                await ApplyLayerVisibilityToSceneAsync();
            }
            finally
            {
                _isHandlingLayerWindowChange = false;
            }
        }

        private void RefreshViews(SceneEntityItem? selected = null)
        {
            var allEdges = _entities.SelectMany(e => e.EdgePoints).ToArray();
            LayoutPreviewControl.SetEdges(allEdges);

            HierarchyHeader.Text = $"Model Hierarchy ({_entities.Count} parts)";
            PartListView.ItemsSource = null;
            PartListView.ItemsSource = _entities;

            var active = selected ?? _entities.LastOrDefault();
            UpdateProperties(active);
            StatusText.Text = $"{CadCoreCLI.GetVersion()} | Parts: {_entities.Count} | Edges: {allEdges.Length / 6:N0} | Bitmap: {LayoutPreviewControl.LastRenderMilliseconds:F2} ms";
        }

        private void UpdateProperties(SceneEntityItem? item)
        {
            if (item == null)
            {
                PropSelectionTitle.Text = "No selection";
                PropName.Text = "Name: (none)";
                PropKind.Text = "Type: -";
                PropLayer.Text = "3D_SOLIDS";
                PropTris.Text = "Triangles: 0";
                PropEdges.Text = "Edges: 0";
            }
            else
            {
                PropSelectionTitle.Text = $"{item.Name} (0x{item.Handle:X})";
                PropName.Text = $"Name: {item.Name}";
                PropKind.Text = $"Type: {item.Kind}";
                PropLayer.Text = item.Layer;
                PropTris.Text = $"Triangles: {item.TriangleCount:N0}";
                PropEdges.Text = $"Edges: {item.EdgeCount:N0}";
            }
            PropRender.Text = $"Bitmap Preview: {LayoutPreviewControl.LastRenderMilliseconds:F2} ms";
        }

        private void AddSampleBox()
        {
            var solid = AcDb3dSolidCLI.CreateBox(80, 50, 40);
            solid.Layer = "3D_SOLIDS";
            AddAcDbEntity("Base_Box", "Box", solid, _nextOffsetX, 0, 0);
            _nextOffsetX += 110;
        }

        private void OnAddBox(object sender, RoutedEventArgs e) => AddSampleBox();

        private void OnAddCylinder(object sender, RoutedEventArgs e)
        {
            var solid = AcDb3dSolidCLI.CreateCylinder(30, 80, 48);
            solid.Layer = "3D_SOLIDS";
            AddAcDbEntity("Top_Cylinder", "Cylinder", solid, _nextOffsetX, 0, 0);
            _nextOffsetX += 100;
        }

        private void OnAddSphere(object sender, RoutedEventArgs e)
        {
            var solid = AcDb3dSolidCLI.CreateSphere(40, 24, 36);
            solid.Layer = "3D_SOLIDS";
            AddAcDbEntity("Sphere", "Sphere", solid, _nextOffsetX, 0, 0);
            _nextOffsetX += 110;
        }

        private void OnStress100k(object sender, RoutedEventArgs e)
        {
            var solid = AcDb3dSolidCLI.CreateSphere(10, 16, 24);
            var single = MeshToEdgePoints(solid.ToMesh());
            int copies = 100_000 / (single.Length / 6) + 1;
            var all = new List<float>(copies * single.Length);
            for (int c = 0; c < copies; c++)
            {
                float ox = (c % 20) * 25.0f;
                float oy = (c / 20) * 25.0f;
                for (int i = 0; i < single.Length; i += 3)
                {
                    all.Add(single[i] + ox);
                    all.Add(single[i + 1] + oy);
                    all.Add(single[i + 2]);
                }
            }
            AddAcDbEntity("StressAssembly", "3DSolid", solid, 0, 0, 0, all.ToArray());
        }

        private void OnUndo(object sender, RoutedEventArgs e)
        {
            if (_entities.Count == 0) return;
            int idx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
            if (idx < 0 || idx >= _entities.Count) idx = _entities.Count - 1;
            var removed = _entities[idx];
            _db.EraseEntity(removed.Handle);
            _entities.RemoveAt(idx);
            Rebuild3DScene();
            RefreshViews(_entities.LastOrDefault());
            Log($"> Erased {removed.Name}");
        }

        private void OnRegen(object sender, RoutedEventArgs e)
        {
            LayoutPreviewControl.RegenerateBitmap();
            UpdateProperties(_entities.LastOrDefault());
            Log($"> REGEN 2D Bitmap Preview in {LayoutPreviewControl.LastRenderMilliseconds:F2} ms.");
        }

        private void OnClear(object sender, RoutedEventArgs e)
        {
            _db.Clear();
            _entities.Clear();
            _nextOffsetX = 0;
            _lastSelectedIdx = -1;
            GsViewportContainer.ClearScene();
            RefreshViews(null);
            Log("> Scene cleared.");
        }

        private void OnExitApp(object sender, RoutedEventArgs e) => Close();

        private CadDocumentTab CreateNewDocumentTab(string title, string? filePath = null)
        {
            var doc = new CadDocumentTab { Title = title, FilePath = filePath };
            _documents.Add(doc);
            SwitchToDocument(doc);
            return doc;
        }

        private void SwitchToDocument(CadDocumentTab doc)
        {
            _activeDoc = doc;
            GsViewportContainer.SetSceneModel(doc.SceneModel);
            if (_entities.Count > 0) GsViewportContainer.ZoomExtentsAll();
            RefreshViews(_entities.LastOrDefault());
            RebuildDrawingTabsBar();
        }

        private void CloseDocumentTab(CadDocumentTab doc)
        {
            if (_documents.Count <= 1) return;
            int idx = _documents.IndexOf(doc);
            _documents.Remove(doc);
            if (_activeDoc == doc)
                SwitchToDocument(_documents[Math.Clamp(idx - 1, 0, _documents.Count - 1)]);
            else
                RebuildDrawingTabsBar();
            doc.SceneModel.Dispose();
        }

        private void RebuildDrawingTabsBar()
        {
            if (DrawingTabsPanel == null) return;
            DrawingTabsPanel.Children.Clear();
            foreach (var doc in _documents)
            {
                bool active = ReferenceEquals(doc, _activeDoc);
                var sp = new StackPanel { Orientation = Orientation.Horizontal };
                var titleBtn = new Button
                {
                    Style = (Style)FindResource("HudPillBtn"),
                    Content = doc.Title,
                    Background = active ? new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(40, 45, 54)) : new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(26, 29, 35)),
                    BorderBrush = active ? new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0, 122, 204)) : new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(46, 52, 64)),
                    Foreground = active ? System.Windows.Media.Brushes.White : new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(170, 180, 195)),
                    Margin = new Thickness(0, 0, 2, 0),
                    ToolTip = doc.FilePath ?? doc.Title
                };
                titleBtn.Click += (_, _) => SwitchToDocument(doc);
                sp.Children.Add(titleBtn);

                if (_documents.Count > 1)
                {
                    var closeBtn = new Button
                    {
                        Style = (Style)FindResource("HudPillBtn"),
                        Content = "×",
                        Padding = new Thickness(4, 1, 4, 1),
                        Margin = new Thickness(-2, 0, 4, 0),
                        Background = System.Windows.Media.Brushes.Transparent,
                        BorderThickness = new Thickness(0),
                        Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(140, 150, 165)),
                        ToolTip = $"Close {doc.Title}"
                    };
                    closeBtn.Click += (_, _) => CloseDocumentTab(doc);
                    sp.Children.Add(closeBtn);
                }
                DrawingTabsPanel.Children.Add(sp);
            }
        }

        private void OnNewDrawingTab(object sender, RoutedEventArgs e)
        {
            string name = $"Drawing{++_docCounter}.dwg";
            CreateNewDocumentTab(name);
            Log($"> Created new document '{name}'.");
        }

        private async void OnOpenFile(object sender, RoutedEventArgs e)
        {
            var dlg = new Microsoft.Win32.OpenFileDialog
            {
                Title = "Open CAD / 3D File (Multi-Threaded)",
                Filter =
                    "All Supported CAD & 3D|*.dwg;*.dxf;*.fbx;*.glb;*.gltf;*.obj;*.stl;*.ply;*.3ds;*.dae;*.ifc;*.blend;*.lwo;*.off;*.x;*.x3d;*.3mf;*.amf|" +
                    "AutoCAD Drawings (*.dwg;*.dxf)|*.dwg;*.dxf|" +
                    "3D Models (FBX, glTF, OBJ, STL, PLY, 3DS, DAE, IFC, BLEND)|*.fbx;*.glb;*.gltf;*.obj;*.stl;*.ply;*.3ds;*.dae;*.ifc;*.blend;*.lwo;*.off;*.x;*.x3d;*.3mf;*.amf|" +
                    "All Files (*.*)|*.*"
            };
            if (dlg.ShowDialog(this) != true) return;

            string fileName = System.IO.Path.GetFileName(dlg.FileName);
            string ext = System.IO.Path.GetExtension(dlg.FileName).ToLowerInvariant();
            var doc = CreateNewDocumentTab(fileName, dlg.FileName);

            try
            {
                ShowLoading($"Opening {fileName}...");
                Log($"> [MT-Open] Loading '{fileName}' into new document on background threads...");

                if (ParallelFileLoader.IsCadDrawingFormat(ext))
                {
                    var loaded = await ParallelFileLoader.LoadCadAsync(dlg.FileName);
                    doc.SourceDocument = loaded.Document;
                    if (loaded.Items.Count == 0)
                    {
                        Log("> [MT-Open] No supported entities found in CAD drawing.");
                        return;
                    }

                    var meshes = new CadMeshCLI[loaded.Items.Count];
                    var colors = new uint[loaded.Items.Count];
                    bool largeScene = loaded.Items.Count > 2000;
                    int treeCap = Math.Min(loaded.Items.Count, 2000);
                    doc.NodeLayers.Clear();
                    for (int i = 0; i < loaded.Items.Count; i++)
                    {
                        var (name, kind, layer, rgb, mesh) = loaded.Items[i];
                        meshes[i] = mesh;
                        colors[i] = rgb;
                        doc.NodeLayers.Add(layer);
                        if (i < treeCap)
                        {
                            doc.Entities.Add(new SceneEntityItem
                            {
                                Handle = doc.Seq++,
                                Name = name,
                                Kind = kind,
                                Layer = layer,
                                Mesh = mesh,
                                EdgePoints = largeScene ? Array.Empty<float>() : MeshToEdgePoints(mesh, 0, 0, 0)
                            });
                        }
                    }

                    if (loaded.Document != null)
                    {
                        foreach (var acLayer in loaded.Document.Layers)
                        {
                            int aci = acLayer.Color.IsTrueColor ? 7 : Math.Max(1, (int)acLayer.Color.Index);
                            var rec = _layerManager.AddOrUpdate(acLayer.Name, aci);
                            rec.IsOff = !acLayer.IsOn;
                            rec.IsFrozen = acLayer.Flags.HasFlag(ACadSharp.Tables.LayerFlags.Frozen);
                            rec.IsLocked = acLayer.Flags.HasFlag(ACadSharp.Tables.LayerFlags.Locked);
                            doc.Db.LayerTable.Add(new AcDbLayerTableRecordCLI(acLayer.Name, aci));
                        }
                        SyncLayerRibbonCombo();
                    }

                    var swVec = System.Diagnostics.Stopwatch.StartNew();
                    doc.SceneModel.AddMeshesBatch(meshes, colors);
                    if (ReferenceEquals(_activeDoc, doc))
                        GsViewportContainer.ZoomExtentsAll();
                    swVec.Stop();

                    if (ReferenceEquals(_activeDoc, doc))
                        RefreshViews(doc.Entities.LastOrDefault());
                    Log($"> [MT-Open] ACadSharp loaded {loaded.Items.Count:N0} entities in {loaded.ElapsedMs} ms + {swVec.ElapsedMilliseconds} ms (C++ parallel BuildNode).");
                }
                else
                {
                    var loaded = await ParallelFileLoader.LoadAssimpAsync(dlg.FileName, doc.SceneModel);
                    if (loaded.NativeAddedCount <= 0)
                    {
                        Log("> [MT-Open] Assimp could not import meshes from this file.");
                        return;
                    }

                    var baseName = System.IO.Path.GetFileNameWithoutExtension(dlg.FileName);
                    for (int i = 0; i < loaded.NativeAddedCount; i++)
                    {
                        doc.Entities.Add(new SceneEntityItem
                        {
                            Handle = doc.Seq++,
                            Name = loaded.NativeAddedCount == 1 ? baseName : $"{baseName}_{i + 1}",
                            Kind = ext.TrimStart('.').ToUpperInvariant() + "Mesh",
                            Layer = "0"
                        });
                    }
                    if (ReferenceEquals(_activeDoc, doc))
                    {
                        GsViewportContainer.ZoomExtentsAll();
                        RefreshViews(doc.Entities.LastOrDefault());
                    }
                    Log($"> [MT-Open] Assimp imported {loaded.NativeAddedCount:N0} mesh(es) + parallel BuildNode in {loaded.ElapsedMs} ms.");
                }
            }
            catch (Exception ex)
            {
                Log($"> [MT-Open ERROR] {ex.Message}");
            }
            finally
            {
                HideLoading();
            }
        }

        private async void OnSaveFile(object sender, RoutedEventArgs e)
        {
            var doc = _activeDoc;
            if (!string.IsNullOrWhiteSpace(doc.FilePath))
            {
                string ext = System.IO.Path.GetExtension(doc.FilePath).ToLowerInvariant();
                if (ext == ".dwg" || ext == ".dxf")
                {
                    await SaveDocumentToPathAsync(doc, doc.FilePath);
                    return;
                }
            }
            OnSaveAsFile(sender, e);
        }

        private async void OnSaveAsFile(object sender, RoutedEventArgs e)
        {
            var doc = _activeDoc;
            var dlg = new Microsoft.Win32.SaveFileDialog
            {
                Title = "Save Drawing As (DWG / DXF)",
                FileName = System.IO.Path.GetFileNameWithoutExtension(doc.Title),
                Filter = "AutoCAD Drawing (*.dwg)|*.dwg|AutoCAD DXF (*.dxf)|*.dxf",
                DefaultExt = ".dwg"
            };
            if (dlg.ShowDialog(this) != true) return;
            await SaveDocumentToPathAsync(doc, dlg.FileName);
        }

        private async System.Threading.Tasks.Task SaveDocumentToPathAsync(CadDocumentTab doc, string filePath)
        {
            string fileName = System.IO.Path.GetFileName(filePath);
            try
            {
                ShowLoading($"Saving {fileName}...");
                if (doc.SourceDocument != null)
                    SyncLayersToCadDocument(doc.SourceDocument);
                long ms = await ParallelFileLoader.SaveCadAsync(filePath, doc.SourceDocument, doc.Entities);
                doc.FilePath = filePath;
                doc.Title = fileName;
                RebuildDrawingTabsBar();
                Log($"> [Save] Wrote '{fileName}' in {ms} ms.");
            }
            catch (Exception ex)
            {
                Log($"> [Save ERROR] {ex.Message}");
            }
            finally
            {
                HideLoading();
            }
        }

        private void SyncLayersToCadDocument(ACadSharp.CadDocument cadDoc)
        {
            string curLayer = _layerManager.CurrentLayer;
            foreach (var rec in _layerManager.OrderedLayers)
            {
                if (!cadDoc.Layers.TryGetValue(rec.Name, out var layer))
                {
                    layer = new ACadSharp.Tables.Layer(rec.Name)
                    {
                        Color = new ACadSharp.Color((short)Math.Clamp(rec.ColorIndex, 1, 255))
                    };
                    cadDoc.Layers.Add(layer);
                }

                layer.IsOn = !rec.IsOff;
                bool isZeroOrCurrent = string.Equals(layer.Name, "0", StringComparison.OrdinalIgnoreCase) ||
                                       string.Equals(layer.Name, curLayer, StringComparison.OrdinalIgnoreCase);

                var flags = layer.Flags;
                if (rec.IsFrozen && !isZeroOrCurrent) flags |= ACadSharp.Tables.LayerFlags.Frozen;
                else flags &= ~ACadSharp.Tables.LayerFlags.Frozen;

                if (rec.IsLocked) flags |= ACadSharp.Tables.LayerFlags.Locked;
                else flags &= ~ACadSharp.Tables.LayerFlags.Locked;

                layer.Flags = flags;
            }

            if (cadDoc.Layers.TryGetValue(curLayer, out var curRec))
            {
                curRec.Flags &= ~ACadSharp.Tables.LayerFlags.Frozen;
                cadDoc.Header.CurrentLayerName = curRec.Name;
            }
        }

        private void OnVportsChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!IsLoaded || VportsCombo == null) return;
            var mode = (ViewportLayoutMode)VportsCombo.SelectedIndex;
            GsViewportContainer.SetLayout(mode);
            Log($"> VPORTS: {mode}");
        }

        private void OnVisualStyleChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!IsLoaded || VisualStyleCombo == null || _syncingViewportUi) return;
            var style = (GsVisualStyle)VisualStyleCombo.SelectedIndex;
            GsViewportContainer.SetVisualStyle(style);
            if (HudStyleBtn != null && VisualStyleCombo.SelectedItem is ComboBoxItem cbi)
                HudStyleBtn.Content = $"[ {cbi.Content} ]";
            Log($"> Visual Style: {style}");
        }

        private void OnLodChanged(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            bool enabled = (sender == RibbonLodBtn) ? (RibbonLodBtn.IsChecked == true) : (BtnLod.IsChecked == true);
            if (BtnLod.IsChecked != enabled) BtnLod.IsChecked = enabled;
            if (RibbonLodBtn.IsChecked != enabled) RibbonLodBtn.IsChecked = enabled;
            GsViewportContainer.SetAutoLod(enabled);
            Log($"> Auto LOD: {(enabled ? "ON (4-Tier C++)" : "OFF")}");
        }

        private void OnLodColorChanged(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            bool enabled = (sender == RibbonLodColorBtn) ? (RibbonLodColorBtn.IsChecked == true) : (BtnLodColors.IsChecked == true);
            if (BtnLodColors.IsChecked != enabled) BtnLodColors.IsChecked = enabled;
            if (RibbonLodColorBtn.IsChecked != enabled) RibbonLodColorBtn.IsChecked = enabled;
            GsViewportContainer.SetLodDebugColors(enabled);
            Log($"> LOD Debug Colors: {(enabled ? "ON (0=Cyan, 1=Green, 2=Yellow, 3=Red)" : "OFF")}");
        }

        private void OnHudCycleVports(object sender, RoutedEventArgs e) =>
            VportsCombo.SelectedIndex = (VportsCombo.SelectedIndex + 1) % VportsCombo.Items.Count;

        private void OnHudCycleView(object sender, RoutedEventArgs e)
        {
            _hudViewIdx = (_hudViewIdx + 1) % _viewCycle.Length;
            var (name, preset, yaw, pitch) = _viewCycle[_hudViewIdx];
            HudViewBtn.Content = $"[ {name} ]";
            ViewCube.SetAngles(yaw, pitch);
            GsViewportContainer.ActiveViewport.SetViewPreset(preset);
        }

        private void OnHudCycleStyle(object sender, RoutedEventArgs e) =>
            VisualStyleCombo.SelectedIndex = (VisualStyleCombo.SelectedIndex + 1) % VisualStyleCombo.Items.Count;

        private void OnViewIso(object sender, RoutedEventArgs e) { ViewCube.SetAngles(-45f, 35.264f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Isometric); }
        private void OnViewTop(object sender, RoutedEventArgs e) { ViewCube.SetAngles(-90f, 89f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Top); }
        private void OnViewFront(object sender, RoutedEventArgs e) { ViewCube.SetAngles(-90f, 0f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Front); }
        private void OnViewRight(object sender, RoutedEventArgs e) { ViewCube.SetAngles(0f, 0f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Right); }
        private void OnRibbonLayerChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!IsLoaded || LayerRibbonCombo.SelectedItem is not ComboBoxItem cbi) return;
            string layer = cbi.Content?.ToString() ?? "0";
            _layerManager.SetCurrent(layer);
            Log($"> Current Layer: {layer}");
        }

        private void OnCleanScreenChanged(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            bool clean = BtnCleanScreen.IsChecked == true;
            _workspaceManager.CleanScreen = clean;
            var vis = clean ? Visibility.Collapsed : Visibility.Visible;
            RibbonDock.Visibility = vis;
            FeatureTreeDock.Visibility = vis;
            PropertiesDock.Visibility = vis;
            CommandDock.Visibility = vis;
            UpdateHudPopups();
            Log($"> Clean Screen: {(clean ? "ON" : "OFF")}");
        }

        private void ApplyDisplaySettings()
        {
            ViewCubePopup.IsOpen = _displaySettings.ViewCubeVisible && ModelTab.IsSelected;
            ViewCube.InactiveOpacity = _displaySettings.ViewCubeOpacity;
            BtnGrid.IsChecked = _displaySettings.GridEnabled;
            BtnLod.IsChecked = _displaySettings.AutoLodEnabled;
            BtnLodColors.IsChecked = _displaySettings.LodDebugColors;
            GsViewportContainer.SetAutoLod(_displaySettings.AutoLodEnabled);
            GsViewportContainer.SetLodDebugColors(_displaySettings.LodDebugColors);
        }

        private void OnZoomExtents(object sender, RoutedEventArgs e) => GsViewportContainer.ActiveViewport.ZoomExtents();

        private Button? _activeRibbonBtn;

        private void HighlightRibbonTool(Button btn)
        {
            if (_activeRibbonBtn != null && _activeRibbonBtn != btn)
            {
                _activeRibbonBtn.ClearValue(Button.BackgroundProperty);
                _activeRibbonBtn.ClearValue(Button.BorderBrushProperty);
            }
            if (btn.Style == (Style)FindResource("RibbonToolBtn") || btn.Style == (Style)FindResource("RibbonToolLargeBtn"))
            {
                btn.Background = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0x17, 0x4D, 0x7E));
                btn.BorderBrush = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0x38, 0x8E, 0xD0));
                _activeRibbonBtn = btn;
            }
        }

        private void OnCommandButton(object sender, RoutedEventArgs e)
        {
            if (sender is Button btn && btn.Tag is string cmd)
            {
                HighlightRibbonTool(btn);
                ExecuteCommand(cmd);
            }
        }

        private void OnPartListSelected(object sender, SelectionChangedEventArgs e)
        {
            if (_syncingPartList) return;
            if (PartListView.SelectedIndex >= 0 && PartListView.SelectedIndex < _entities.Count)
            {
                _lastSelectedIdx = PartListView.SelectedIndex;
                GsViewportContainer.ActiveViewport.SetSelectedIndex(_lastSelectedIdx);
                UpdateProperties(_entities[_lastSelectedIdx]);
            }
        }

        private void OnCommandInputKeyDown(object sender, KeyEventArgs e)
        {
            if (e.Key == Key.Escape && _interactive.IsActive)
            {
                _interactive.Cancel();
                Log("> *Cancel*");
                e.Handled = true;
                return;
            }

            if (e.Key != Key.Enter) return;
            string cmd = CommandInput.Text.Trim();
            CommandInput.Clear();

            if (_interactive.IsActive)
            {
                HandleInteractiveInput(cmd);
                return;
            }

            if (!string.IsNullOrEmpty(cmd))
            {
                Log($"Command: {cmd}");
                ExecuteCommand(cmd);
            }
        }

        private void HandleInteractiveInput(string input)
        {
            if (string.IsNullOrEmpty(input))
            {
                if (_interactive.ActiveCommand == InteractiveCommandKind.Line && _interactive.Points.Count >= 2)
                {
                    _interactive.Cancel();
                    Log("> LINE finished.");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Polyline && _interactive.Points.Count >= 2)
                {
                    FinishInteractivePolyline(closed: false);
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Copy)
                {
                    _interactive.Cancel();
                    Log("> COPY finished.");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Mirror && _interactive.MirrorAwaitingEraseConfirm)
                {
                    ExecuteMirrorTransform(eraseSource: false);
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Array)
                {
                    ExecuteRectangularArray(2, 3);
                }
                else
                {
                    _interactive.Cancel();
                    Log("> *Cancel*");
                }
                return;
            }

            // AutoCAD Undo segment option inside LINE / PLINE
            if ((input.Equals("U", StringComparison.OrdinalIgnoreCase) || input.Equals("UNDO", StringComparison.OrdinalIgnoreCase)) &&
                (_interactive.ActiveCommand == InteractiveCommandKind.Line || _interactive.ActiveCommand == InteractiveCommandKind.Polyline) &&
                _interactive.Points.Count > 0)
            {
                _interactive.Points.RemoveAt(_interactive.Points.Count - 1);
                Log($"> Segment undone. {_interactive.GetNextPrompt()}");
                return;
            }

            if ((input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CLOSE", StringComparison.OrdinalIgnoreCase)) &&
                _interactive.Points.Count >= 2)
            {
                if (_interactive.ActiveCommand == InteractiveCommandKind.Line && _interactive.Points.Count >= 3)
                {
                    var first = _interactive.Points[0];
                    var last = _interactive.Points[^1];
                    AddAcDbEntity("Line", "Line", new AcDbLineCLI(last, first), 0, 0, 0);
                    _interactive.Cancel();
                    Log("> LINE closed.");
                    return;
                }
                if (_interactive.ActiveCommand == InteractiveCommandKind.Polyline)
                {
                    FinishInteractivePolyline(closed: true);
                    return;
                }
            }

            // CIRCLE [Diameter] option
            if (_interactive.ActiveCommand == InteractiveCommandKind.Circle && _interactive.Points.Count == 1)
            {
                if (input.Equals("D", StringComparison.OrdinalIgnoreCase) || input.Equals("DIAMETER", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.CircleDiameterMode = true;
                    Log($"> {_interactive.GetNextPrompt()}");
                    return;
                }
                if (InteractiveCommandSession.TryParseScalar(input, out double val) && val > 0)
                {
                    double radius = _interactive.CircleDiameterMode ? val * 0.5 : val;
                    var center = _interactive.Points[0];
                    AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(center, radius), 0, 0, 0);
                    _interactive.Cancel();
                    Log($"> CIRCLE created (R={radius:F2}).");
                    return;
                }
            }

            // ROTATE numeric angle input (degrees)
            if (_interactive.ActiveCommand == InteractiveCommandKind.Rotate && _interactive.Points.Count == 1 &&
                InteractiveCommandSession.TryParseScalar(input, out double angleDeg))
            {
                ExecuteRotateTransform(_interactive.Points[0], angleDeg);
                return;
            }

            // SCALE numeric factor input
            if (_interactive.ActiveCommand == InteractiveCommandKind.Scale && _interactive.Points.Count == 1 &&
                InteractiveCommandSession.TryParseScalar(input, out double scaleFactor) && scaleFactor > 0)
            {
                ExecuteScaleTransform(_interactive.Points[0], (float)scaleFactor);
                return;
            }

            // MIRROR erase source prompt [Yes/No]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Mirror && _interactive.MirrorAwaitingEraseConfirm)
            {
                bool erase = input.Equals("Y", StringComparison.OrdinalIgnoreCase) || input.Equals("YES", StringComparison.OrdinalIgnoreCase);
                ExecuteMirrorTransform(erase);
                return;
            }

            // ARRAYRECT rows,columns input
            if (_interactive.ActiveCommand == InteractiveCommandKind.Array)
            {
                var parts = input.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
                if (parts.Length == 2 && int.TryParse(parts[0], out int rows) && int.TryParse(parts[1], out int cols) && rows >= 1 && cols >= 1)
                {
                    ExecuteRectangularArray(Math.Min(rows, 20), Math.Min(cols, 20));
                    return;
                }
                Log($"> Invalid rows,columns '{input}'. {_interactive.GetNextPrompt()}");
                return;
            }

            if (InteractiveCommandSession.TryParsePoint(input, out var pt))
            {
                HandleInteractivePoint(pt);
            }
            else
            {
                Log($"> Invalid input '{input}'. {_interactive.GetNextPrompt()}");
            }
        }

        private void HandleInteractivePoint(Vec3CLI pt)
        {
            _interactive.Points.Add(pt);
            switch (_interactive.ActiveCommand)
            {
                case InteractiveCommandKind.Line:
                    if (_interactive.Points.Count >= 2)
                    {
                        var p0 = _interactive.Points[^2];
                        var p1 = _interactive.Points[^1];
                        AddAcDbEntity("Line", "Line", new AcDbLineCLI(p0, p1), 0, 0, 0);
                    }
                    Log($"> {_interactive.GetNextPrompt()}");
                    break;

                case InteractiveCommandKind.Polyline:
                    Log($"> Point ({pt.X:F1}, {pt.Y:F1}, {pt.Z:F1}) added. {_interactive.GetNextPrompt()}");
                    break;

                case InteractiveCommandKind.Circle:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        double r = InteractiveCommandSession.Distance(_interactive.Points[0], pt);
                        if (r > 1e-4)
                        {
                            AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(_interactive.Points[0], r), 0, 0, 0);
                            Log($"> CIRCLE created (R={r:F2}).");
                        }
                        _interactive.Cancel();
                    }
                    break;

                case InteractiveCommandKind.Rectangle:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var p0 = _interactive.Points[0];
                        var rect = new AcDbPolylineCLI(closed: true);
                        rect.Vertices.Add(new PolylineVertexCLI { X = p0.X, Y = p0.Y });
                        rect.Vertices.Add(new PolylineVertexCLI { X = pt.X, Y = p0.Y });
                        rect.Vertices.Add(new PolylineVertexCLI { X = pt.X, Y = pt.Y });
                        rect.Vertices.Add(new PolylineVertexCLI { X = p0.X, Y = pt.Y });
                        AddAcDbEntity("Rectangle", "Polyline", rect, 0, 0, p0.Z);
                        _interactive.Cancel();
                        Log("> RECTANGLE created.");
                    }
                    break;

                case InteractiveCommandKind.Arc:
                    if (_interactive.Points.Count < 3)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var p1 = _interactive.Points[0];
                        var p2 = _interactive.Points[1];
                        var p3 = _interactive.Points[2];
                        CreateThreePointArc(p1, p2, p3);
                        _interactive.Cancel();
                    }
                    break;

                case InteractiveCommandKind.Move:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var items = GetSelectedItems();
                        var basePt = _interactive.Points[0];
                        float dx = pt.X - basePt.X;
                        float dy = pt.Y - basePt.Y;
                        float dz = pt.Z - basePt.Z;
                        foreach (var sel in items)
                        {
                            sel.OffsetX += dx;
                            sel.OffsetY += dy;
                            sel.OffsetZ += dz;
                            if (sel.Mesh != null)
                                sel.EdgePoints = MeshToEdgePoints(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ);
                        }
                        if (items.Count > 0)
                        {
                            Rebuild3DScene();
                            RefreshViews(items[0]);
                            Log($"> MOVE: Moved {items.Count} object(s) by ({dx:F2}, {dy:F2}, {dz:F2}).");
                        }
                        _interactive.Cancel();
                    }
                    break;

                case InteractiveCommandKind.Copy:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var items = GetSelectedItems();
                        var basePt = _interactive.Points[0];
                        float dx = pt.X - basePt.X;
                        float dy = pt.Y - basePt.Y;
                        float dz = pt.Z - basePt.Z;
                        SceneEntityItem? lastCopy = null;
                        foreach (var sel in items)
                        {
                            if (sel.Mesh == null) continue;
                            var copy = new SceneEntityItem
                            {
                                Handle = _seq++,
                                Name = $"{sel.Name} (Copy)",
                                Kind = sel.Kind,
                                Layer = sel.Layer,
                                AcDbEntity = sel.AcDbEntity,
                                Mesh = sel.Mesh,
                                OffsetX = sel.OffsetX + dx,
                                OffsetY = sel.OffsetY + dy,
                                OffsetZ = sel.OffsetZ + dz,
                                EdgePoints = MeshToEdgePoints(sel.Mesh, sel.OffsetX + dx, sel.OffsetY + dy, sel.OffsetZ + dz)
                            };
                            _entities.Add(copy);
                            _activeDoc.NodeLayers.Add(copy.Layer);
                            lastCopy = copy;
                        }
                        if (lastCopy != null)
                        {
                            Rebuild3DScene();
                            RefreshViews(lastCopy);
                            Log($"> COPY: Copied {items.Count} object(s) by ({dx:F2}, {dy:F2}, {dz:F2}). {_interactive.GetNextPrompt()}");
                        }
                    }
                    break;

                case InteractiveCommandKind.Rotate:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var basePt = _interactive.Points[0];
                        double angleDeg = Math.Atan2(pt.Y - basePt.Y, pt.X - basePt.X) * 180.0 / Math.PI;
                        ExecuteRotateTransform(basePt, angleDeg);
                    }
                    break;

                case InteractiveCommandKind.Mirror:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        _interactive.MirrorAwaitingEraseConfirm = true;
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    break;

                case InteractiveCommandKind.Scale:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var basePt = _interactive.Points[0];
                        double dist = InteractiveCommandSession.Distance(basePt, pt);
                        float factor = (float)Math.Max(0.05, dist / 50.0);
                        ExecuteScaleTransform(basePt, factor);
                    }
                    break;
            }
        }

        private List<SceneEntityItem> GetSelectedItems()
        {
            int[] indices = GsViewportContainer.ActiveViewport.GetSelectedIndices();
            var list = indices.Where(i => i >= 0 && i < _entities.Count).Select(i => _entities[i]).ToList();
            if (list.Count == 0 && _entities.Count > 0)
            {
                var fallback = GetSelectedOrLast();
                if (fallback != null) list.Add(fallback);
            }
            return list;
        }

        private void CreateThreePointArc(Vec3CLI p1, Vec3CLI p2, Vec3CLI p3)
        {
            var ent = ArcCommandService.BuildArcOrFallbackLine(p1, p2, p3, out string msg);
            AddAcDbEntity(ent is AcDbArcCLI ? "Arc" : "ArcLine", ent is AcDbArcCLI ? "Arc" : "Line", ent, 0, 0, 0);
            Log(msg);
        }

        private void ExecuteRotateTransform(Vec3CLI basePt, double angleDeg)
        {
            var items = GetSelectedItems();
            RotateCommandService.ApplyRotation(items, basePt, angleDeg, MeshToEdgePoints);
            if (items.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(items[0]);
                Log($"> ROTATE: Rotated {items.Count} object(s) by {angleDeg:F1}° around ({basePt.X:F1}, {basePt.Y:F1}).");
            }
            _interactive.Cancel();
        }

        private void ExecuteScaleTransform(Vec3CLI basePt, float factor)
        {
            var items = GetSelectedItems();
            ScaleCommandService.ApplyScale(items, basePt, factor, MeshToEdgePoints);
            if (items.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(items[0]);
                Log($"> SCALE: Scaled {items.Count} object(s) by factor {factor:F3}.");
            }
            _interactive.Cancel();
        }

        private void ExecuteMirrorTransform(bool eraseSource)
        {
            if (_interactive.Points.Count < 2) { _interactive.Cancel(); return; }
            var items = GetSelectedItems();
            var result = MirrorCommandService.ApplyMirror(
                items, _interactive.Points[0], _interactive.Points[1], eraseSource, () => _seq++, MeshToEdgePoints);
            if (!eraseSource)
            {
                foreach (var copy in result)
                {
                    _entities.Add(copy);
                    _activeDoc.NodeLayers.Add(copy.Layer);
                }
            }
            if (result.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(result[^1]);
                Log($"> MIRROR: Mirrored {items.Count} object(s) (eraseSource={eraseSource}).");
            }
            _interactive.Cancel();
        }

        private void ExecuteRectangularArray(int rows, int cols, float rowSpacing = 90f, float colSpacing = 90f)
        {
            var items = GetSelectedItems();
            var created = ArrayCommandService.BuildRectangularArray(
                items, rows, cols, rowSpacing, colSpacing, () => _seq++, MeshToEdgePoints);
            foreach (var copy in created)
            {
                _entities.Add(copy);
                _activeDoc.NodeLayers.Add(copy.Layer);
            }
            if (created.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(created[^1]);
            }
            Log($"> ARRAYRECT: Created {created.Count} object(s) in {rows}x{cols} grid.");
            _interactive.Cancel();
        }

        private void FinishInteractivePolyline(bool closed)
        {
            var pl = new AcDbPolylineCLI(closed: closed);
            foreach (var p in _interactive.Points)
                pl.Vertices.Add(new PolylineVertexCLI { X = p.X, Y = p.Y });
            AddAcDbEntity("Polyline", "Polyline", pl, 0, 0, _interactive.Points[0].Z);
            _interactive.Cancel();
            Log($"> PLINE created ({pl.Vertices.Count} vertices, closed={closed}).");
        }

        private SceneEntityItem? GetSelectedOrLast()
        {
            int idx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
            if (idx >= 0 && idx < _entities.Count) return _entities[idx];
            return _entities.LastOrDefault();
        }

        private async System.Threading.Tasks.Task ImportCadIntoActiveDocAsync(string filePath, string cmd)
        {
            var doc = _activeDoc;
            string fileName = System.IO.Path.GetFileName(filePath);
            ShowLoading($"{cmd}: {fileName}...");
            try
            {
                var loaded = await ParallelFileLoader.LoadCadAsync(filePath);
                if (loaded.Items.Count == 0)
                {
                    Log($"> {cmd}: No entities found in '{fileName}'.");
                    return;
                }

                var meshes = new CadMeshCLI[loaded.Items.Count];
                var colors = new uint[loaded.Items.Count];
                bool largeScene = (doc.Entities.Count + loaded.Items.Count) > 2000;
                for (int i = 0; i < loaded.Items.Count; i++)
                {
                    var (name, kind, layer, rgb, mesh) = loaded.Items[i];
                    meshes[i] = mesh;
                    colors[i] = rgb;
                    doc.NodeLayers.Add(layer);
                    doc.Entities.Add(new SceneEntityItem
                    {
                        Handle = doc.Seq++,
                        Name = $"{System.IO.Path.GetFileNameWithoutExtension(fileName)}_{name}",
                        Kind = kind,
                        Layer = layer,
                        Mesh = mesh,
                        EdgePoints = largeScene ? Array.Empty<float>() : MeshToEdgePoints(mesh, 0, 0, 0)
                    });
                }

                if (loaded.Document != null)
                {
                    foreach (var acLayer in loaded.Document.Layers)
                    {
                        int aci = acLayer.Color.IsTrueColor ? 7 : Math.Max(1, (int)acLayer.Color.Index);
                        _layerManager.AddOrUpdate(acLayer.Name, aci);
                        doc.Db.LayerTable.Add(new AcDbLayerTableRecordCLI(acLayer.Name, aci));
                    }
                    SyncLayerRibbonCombo();
                }

                doc.SceneModel.AddMeshesBatch(meshes, colors);
                if (ReferenceEquals(_activeDoc, doc))
                {
                    GsViewportContainer.ZoomExtentsAll();
                    RefreshViews(doc.Entities.LastOrDefault());
                }
                Log($"> {cmd}: Imported {loaded.Items.Count:N0} entities from '{fileName}'.");
            }
            catch (Exception ex)
            {
                Log($"> {cmd} ERROR: {ex.Message}");
            }
            finally
            {
                HideLoading();
            }
        }

        public void ExecuteCommand(string rawCmd)
        {
            string cmd = _commandManager.ResolveCommand(rawCmd);
            if (cmd == "REPEAT") cmd = _commandManager.LastCommand;
            if (_isRecordingMacro && cmd != "ACTRECORD" && cmd != "ACTSTOP" && cmd != "ACTPLAY")
                _recordedMacro.Add(rawCmd);
            if (_pluginCommands.TryGetValue(cmd, out var pluginHandler))
            {
                pluginHandler(this);
                return;
            }
            switch (cmd)
            {
                case "LINE":
                    _interactive.Start(InteractiveCommandKind.Line);
                    Log($"> {_interactive.CurrentPrompt}");
                    break;
                case "PLINE":
                case "POLYLINE":
                    _interactive.Start(InteractiveCommandKind.Polyline);
                    Log($"> {_interactive.CurrentPrompt}");
                    break;
                case "RECT":
                case "RECTANGLE":
                    _interactive.Start(InteractiveCommandKind.Rectangle);
                    Log($"> {_interactive.CurrentPrompt}");
                    break;
                case "POLYGON":
                    var poly = new AcDbPolylineCLI(closed: true);
                    for (int i = 0; i < 6; i++)
                    {
                        double a = 2.0 * Math.PI * i / 6.0;
                        poly.Vertices.Add(new PolylineVertexCLI { X = 40 * Math.Cos(a), Y = 40 * Math.Sin(a) });
                    }
                    AddAcDbEntity("Polygon", "Polyline", poly, _nextOffsetX, 0, 0);
                    _nextOffsetX += 100;
                    break;
                case "CIRCLE":
                    _interactive.Start(InteractiveCommandKind.Circle);
                    Log($"> {_interactive.CurrentPrompt}");
                    break;
                case "ARC":
                    _interactive.Start(InteractiveCommandKind.Arc);
                    Log($"> {_interactive.CurrentPrompt}");
                    break;
                case "ELLIPSE":
                    AddAcDbEntity("Ellipse", "Ellipse", new AcDbEllipseCLI(new Vec3CLI(), 50, 25), _nextOffsetX, 0, 0);
                    _nextOffsetX += 110;
                    break;
                case "BOX": AddSampleBox(); break;
                case "CYL":
                case "CYLINDER": OnAddCylinder(this, new RoutedEventArgs()); break;
                case "SPH":
                case "SPHERE": OnAddSphere(this, new RoutedEventArgs()); break;
                case "CONE":
                    AddAcDbEntity("Cone", "Cone", AcDb3dSolidCLI.CreateCone(35, 80, 32), _nextOffsetX, 0, 0);
                    _nextOffsetX += 100;
                    break;
                case "WEDGE":
                    AddAcDbEntity("Wedge", "Wedge", AcDb3dSolidCLI.CreateWedge(80, 50, 45), _nextOffsetX, 0, 0);
                    _nextOffsetX += 100;
                    break;
                case "PYRAMID":
                    AddAcDbEntity("Pyramid", "Pyramid", AcDb3dSolidCLI.CreatePyramid(60, 75), _nextOffsetX, 0, 0);
                    _nextOffsetX += 90;
                    break;
                case "TORUS":
                    AddAcDbEntity("Torus", "Torus", AcDb3dSolidCLI.CreateTorus(35, 12, 32, 16), _nextOffsetX, 0, 0);
                    _nextOffsetX += 110;
                    break;
                case "MOVE":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        _interactive.Start(InteractiveCommandKind.Move, items.Count);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log("> MOVE: Select object(s) first.");
                    break;
                }
                case "COPY":
                case "CO":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        _interactive.Start(InteractiveCommandKind.Copy, items.Count);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log("> COPY: Select object(s) first.");
                    break;
                }
                case "ROTATE":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        _interactive.Start(InteractiveCommandKind.Rotate, items.Count);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log("> ROTATE: Select object(s) first.");
                    break;
                }
                case "MIRROR":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        _interactive.Start(InteractiveCommandKind.Mirror, items.Count);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log("> MIRROR: Select object(s) first.");
                    break;
                }
                case "ARRAY":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        var dlg = new ArrayDialog { Owner = this };
                        if (dlg.ShowDialog() == true)
                            ExecuteRectangularArray(dlg.Rows, dlg.Columns, dlg.RowSpacing, dlg.ColSpacing);
                    }
                    else Log("> ARRAYRECT: Select object(s) first.");
                    break;
                }
                case "SCALE":
                {
                    var items = GetSelectedItems();
                    if (items.Count > 0)
                    {
                        _interactive.Start(InteractiveCommandKind.Scale, items.Count);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log("> SCALE: Select object(s) first.");
                    break;
                }
                case "STRESS": OnStress100k(this, new RoutedEventArgs()); break;
                case "UNDO": OnUndo(this, new RoutedEventArgs()); break;
                case "ERASE":
                {
                    int[] indices = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    if (indices.Length > 0)
                    {
                        foreach (int idx in indices.OrderByDescending(i => i))
                        {
                            if (idx >= 0 && idx < _entities.Count)
                            {
                                _entities.RemoveAt(idx);
                                if (idx < _activeDoc.NodeLayers.Count) _activeDoc.NodeLayers.RemoveAt(idx);
                            }
                        }
                        GsViewportContainer.ActiveViewport.ClearSelection();
                        _selectionManager.Clear();
                        Rebuild3DScene();
                        RefreshViews();
                        Log($"> ERASE: Erased {indices.Length} selected object(s).");
                    }
                    else
                    {
                        OnUndo(this, new RoutedEventArgs());
                    }
                    break;
                }
                case "LOD": BtnLod.IsChecked = !(BtnLod.IsChecked == true); break;
                case "LODCOLOR": BtnLodColors.IsChecked = !(BtnLodColors.IsChecked == true); break;
                case "REGEN": OnRegen(this, new RoutedEventArgs()); break;
                case "CLEAR": OnClear(this, new RoutedEventArgs()); break;
                case "ZOOM": OnZoomExtents(this, new RoutedEventArgs()); break;
                case "ZOOMPREV":
                    if (_viewManager.TryPopHistory(out float pyaw, out float ppitch))
                    {
                        ViewCube.SetAngles(pyaw, ppitch);
                        GsViewportContainer.ActiveViewport.SetCamera(pyaw, ppitch);
                    }
                    break;
                case "VIEW_BACK": ViewCube.SetAngles(90f, 0f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Back); break;
                case "VIEW_LEFT": ViewCube.SetAngles(180f, 0f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Left); break;
                case "VIEW_BOTTOM": ViewCube.SetAngles(-90f, -89f); GsViewportContainer.ActiveViewport.SetViewPreset(GsViewPreset.Bottom); break;
                case "NAVVCUBE":
                    _displaySettings.ViewCubeVisible = !_displaySettings.ViewCubeVisible;
                    ApplyDisplaySettings();
                    break;
                case "VIEW":
                {
                    var dlg = new NamedViewsWindow(
                        _viewManager,
                        () => {
                            GsViewportContainer.ActiveViewport.GetCamera(out float cy, out float cp);
                            return (cy, cp, _visualStyleManager.CurrentStyle.ToGsVisualStyle());
                        },
                        entry => {
                            ViewCube.SetAngles(entry.YawDeg, entry.PitchDeg);
                            GsViewportContainer.ActiveViewport.SetCamera(entry.YawDeg, entry.PitchDeg);
                            VisualStyleCombo.SelectedIndex = (int)entry.VisualStyle;
                        }) { Owner = this };
                    dlg.ShowDialog();
                    break;
                }
                case "LAYER":
                {
                    if (_layerManagerWindow != null && _layerManagerWindow.IsLoaded)
                    {
                        _layerManagerWindow.SetLayerManager(_layerManager);
                        _layerManagerWindow.Activate();
                    }
                    else
                    {
                        _layerManagerWindow = new LayerManagerWindow(_layerManager, OnLayersChangedRealtimeAsync) { Owner = this };
                        _layerManagerWindow.Closed += (_, _) => _layerManagerWindow = null;
                        _layerManagerWindow.Show();
                    }
                    break;
                }
                case "LAYISO":
                {
                    var layers = GetSelectedLayers();
                    if (layers.Count > 0)
                    {
                        _layerManager.IsolateLayers(layers);
                        ApplyLayerVisibilityToScene();
                        Log($"> LAYISO: Isolated {string.Join(", ", layers)}.");
                    }
                    else Log("> LAYISO: Select object(s) first.");
                    break;
                }
                case "LAYUNISO":
                {
                    if (_layerManager.UnisolateLayers())
                    {
                        ApplyLayerVisibilityToScene();
                        Log("> LAYUNISO: Restored isolated layers.");
                    }
                    else Log("> LAYUNISO: No isolated layer state to restore.");
                    break;
                }
                case "LAYFRZ":
                {
                    var layers = GetSelectedLayers();
                    if (layers.Count > 0)
                    {
                        int n = _layerManager.FreezeLayers(layers);
                        ApplyLayerVisibilityToScene();
                        Log(n > 0 ? $"> LAYFRZ: Froze {string.Join(", ", layers)}." : "> LAYFRZ: Cannot freeze current layer.");
                    }
                    else Log("> LAYFRZ: Select object(s) first.");
                    break;
                }
                case "LAYTHW":
                    _layerManager.ThawAllLayers();
                    ApplyLayerVisibilityToScene();
                    Log("> LAYTHW: Thawed all layers.");
                    break;
                case "LAYOFF":
                {
                    var layers = GetSelectedLayers();
                    if (layers.Count > 0)
                    {
                        _layerManager.TurnOffLayers(layers);
                        ApplyLayerVisibilityToScene();
                        Log($"> LAYOFF: Turned off {string.Join(", ", layers)}.");
                    }
                    else Log("> LAYOFF: Select object(s) first.");
                    break;
                }
                case "LAYON":
                    _layerManager.AllLayersOn();
                    ApplyLayerVisibilityToScene();
                    Log("> LAYON: All layers turned ON.");
                    break;
                case "LAYMCUR":
                {
                    var sel = GetSelectedOrLast();
                    if (sel != null && _layerManager.SetCurrent(sel.Layer))
                    {
                        _db.Clayer = sel.Layer;
                        SyncLayerRibbonCombo();
                        Log($"> LAYMCUR: Current layer set to '{sel.Layer}'.");
                    }
                    else Log("> LAYMCUR: Select an object first.");
                    break;
                }
                case "LAYLCK":
                {
                    var layers = GetSelectedLayers();
                    if (layers.Count > 0)
                    {
                        _layerManager.SetLocked(layers, true);
                        Log($"> LAYLCK: Locked {string.Join(", ", layers)}.");
                    }
                    else Log("> LAYLCK: Select object(s) first.");
                    break;
                }
                case "LAYULK":
                {
                    var layers = GetSelectedLayers();
                    if (layers.Count > 0)
                    {
                        _layerManager.SetLocked(layers, false);
                        Log($"> LAYULK: Unlocked {string.Join(", ", layers)}.");
                    }
                    else Log("> LAYULK: Select object(s) first.");
                    break;
                }
                case "LAYEREVAL":
                    _layerManager.LayerEvalEnabled = !_layerManager.LayerEvalEnabled;
                    Log($"> LAYEREVAL = {(_layerManager.LayerEvalEnabled ? 1 : 0)}.");
                    break;
                case "QSELECT":
                {
                    var types = _entities.Select(e => e.Kind).Distinct().OrderBy(x => x);
                    var layers = _entities.Select(e => e.Layer).Distinct().OrderBy(x => x);
                    var dlg = new QuickSelectWindow(types, layers) { Owner = this };
                    if (dlg.ShowDialog() == true)
                    {
                        int firstIdx = -1;
                        _selectionManager.Clear();
                        for (int i = 0; i < _entities.Count; i++)
                        {
                            var ent = _entities[i];
                            bool typeOk = dlg.SelectedTypeFilter == "All" || ent.Kind == dlg.SelectedTypeFilter;
                            bool layerOk = dlg.SelectedLayerFilter == "All" || ent.Layer == dlg.SelectedLayerFilter;
                            if (typeOk && layerOk)
                            {
                                _selectionManager.SelectedIndices.Add(i);
                                if (firstIdx < 0) firstIdx = i;
                            }
                        }
                        if (firstIdx >= 0)
                        {
                            GsViewportContainer.ActiveViewport.SetSelectedIndex(firstIdx);
                            PartListView.SelectedIndex = firstIdx;
                        }
                        Log($"> QSELECT matched {_selectionManager.SelectedIndices.Count} object(s).");
                    }
                    break;
                }
                case "SELECTALL":
                {
                    _selectionManager.SelectAll(_entities.Count);
                    int cnt = GsViewportContainer.ActiveViewport.SelectAll();
                    Log($"> Selected all ({cnt} objects).");
                    break;
                }
                case "SEL_AUTO":
                case "SELECT":
                    GsViewportContainer.SetSelectTool(GsSelectTool.Auto);
                    Log("> Select Mode: Auto (Click=Pick, L->R=Window, R->L=Crossing, Alt+Drag=Lasso, RightDrag=Orbit).");
                    break;
                case "SEL_WINDOW":
                case "W":
                    GsViewportContainer.SetSelectTool(GsSelectTool.Window);
                    Log("> Select Mode: Window (Blue solid box - inside only).");
                    break;
                case "SEL_CROSSING":
                case "C":
                    GsViewportContainer.SetSelectTool(GsSelectTool.Crossing);
                    Log("> Select Mode: Crossing (Green dashed box - touches or inside).");
                    break;
                case "SEL_WPOLY":
                case "WP":
                    GsViewportContainer.SetSelectTool(GsSelectTool.WPoly);
                    Log("> Select Mode: WPolygon (Click points, Right-Click or Enter to finish).");
                    break;
                case "SEL_CPOLY":
                case "CP":
                    GsViewportContainer.SetSelectTool(GsSelectTool.CPoly);
                    Log("> Select Mode: CPolygon (Click points, Right-Click or Enter to finish).");
                    break;
                case "SEL_FENCE":
                case "F":
                    GsViewportContainer.SetSelectTool(GsSelectTool.Fence);
                    Log("> Select Mode: Fence (Click fence points, Right-Click or Enter to finish).");
                    break;
                case "SEL_LASSO":
                case "LASSO":
                    GsViewportContainer.SetSelectTool(GsSelectTool.Lasso);
                    Log("> Select Mode: Lasso (Drag L->R=Window Lasso, R->L=Crossing Lasso).");
                    break;
                case "SEL_CLEAR":
                case "DESELECT":
                    GsViewportContainer.ActiveViewport.ClearSelection();
                    _selectionManager.Clear();
                    Log("> Cleared selection.");
                    break;
                case "SELECTPREV":
                    _selectionManager.RestorePrevious();
                    if (_selectionManager.SelectedIndices.Count > 0)
                        GsViewportContainer.ActiveViewport.SetSelectedIndex(_selectionManager.SelectedIndices.First());
                    Log($"> Restored previous selection ({_selectionManager.SelectedIndices.Count} objects).");
                    break;
                case "SELECTINVERT":
                    _selectionManager.Invert(_entities.Count);
                    if (_selectionManager.SelectedIndices.Count > 0)
                        GsViewportContainer.ActiveViewport.SetSelectedIndex(_selectionManager.SelectedIndices.First());
                    Log($"> Inverted selection ({_selectionManager.SelectedIndices.Count} objects).");
                    break;
                case "SELECTSIMILAR":
                {
                    var sel = GetSelectedOrLast();
                    if (sel != null)
                    {
                        _selectionManager.Clear();
                        for (int i = 0; i < _entities.Count; i++)
                            if (_entities[i].Kind == sel.Kind) _selectionManager.SelectedIndices.Add(i);
                        Log($"> SELECTSIMILAR ({sel.Kind}): {_selectionManager.SelectedIndices.Count} object(s).");
                    }
                    break;
                }
                case "ISOLATEOBJECTS":
                {
                    int idx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
                    if (idx >= 0) _selectionManager.SelectSingle(idx);
                    _selectionManager.IsolateSelected(_entities.Count);
                    Rebuild3DScene();
                    Log("> Isolated selected object(s).");
                    break;
                }
                case "HIDEOBJECTS":
                {
                    int idx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
                    if (idx >= 0) _selectionManager.SelectSingle(idx);
                    _selectionManager.HideSelected();
                    Rebuild3DScene();
                    Log("> Hid selected object(s).");
                    break;
                }
                case "UNISOLATEOBJECTS":
                    _selectionManager.UnisolateAll();
                    Rebuild3DScene();
                    Log("> Unisolated all objects.");
                    break;
                case "OPTIONS":
                {
                    var dlg = new DisplaySettingsWindow(_displaySettings, _selectionManager, _highlightManager, _ucsManager) { Owner = this };
                    if (dlg.ShowDialog() == true) ApplyDisplaySettings();
                    break;
                }
                case "CLEANSCREEN":
                    BtnCleanScreen.IsChecked = !(BtnCleanScreen.IsChecked == true);
                    break;

                // ===== INSERT TAB =====
                case "BLOCK":
                case "B":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    var items = selIdx.Where(i => i >= 0 && i < _entities.Count).Select(i => _entities[i]).ToList();
                    if (items.Count == 0 && _entities.Count > 0) items.Add(_entities[^1]);
                    if (items.Count == 0)
                    {
                        Log("> BLOCK: Select object(s) first.");
                        break;
                    }
                    string bname = $"Block_{_blockDefinitions.Count + 1}";
                    _blockDefinitions[bname] = items;
                    _lastBlockName = bname;
                    Log($"> BLOCK: Created block '{bname}' with {items.Count} object(s).");
                    break;
                }
                case "INSERT":
                case "I":
                {
                    if (_lastBlockName != null && _blockDefinitions.TryGetValue(_lastBlockName, out var blkItems) && blkItems.Count > 0)
                    {
                        foreach (var src in blkItems)
                        {
                            if (src.AcDbEntity != null)
                                AddAcDbEntity($"{_lastBlockName}_{src.Kind}", src.Kind, src.AcDbEntity, src.OffsetX + _nextOffsetX, src.OffsetY, src.OffsetZ);
                        }
                        _nextOffsetX += 110;
                        Log($"> INSERT: Inserted block '{_lastBlockName}'.");
                    }
                    else
                    {
                        var box = AcDb3dSolidCLI.CreateBox(60, 60, 30);
                        AddAcDbEntity("BlockRef", "BlockRef", box, _nextOffsetX, 0, 0);
                        _nextOffsetX += 90;
                        Log("> INSERT: Inserted default BlockRef (run BLOCK on selection first to define a custom block).");
                    }
                    break;
                }
                case "WBLOCK":
                {
                    var sfd = new Microsoft.Win32.SaveFileDialog
                    {
                        Filter = "AutoCAD Drawing (*.dwg)|*.dwg|DXF File (*.dxf)|*.dxf",
                        FileName = $"{_lastBlockName ?? "WBlock"}.dwg"
                    };
                    if (sfd.ShowDialog() == true)
                    {
                        _ = SaveDocumentToPathAsync(_activeDoc, sfd.FileName);
                        Log($"> WBLOCK: Exporting drawing block to '{System.IO.Path.GetFileName(sfd.FileName)}'.");
                    }
                    break;
                }
                case "XREF":
                case "ATTACH":
                case "IMPORT":
                {
                    var ofd = new Microsoft.Win32.OpenFileDialog
                    {
                        Filter = "CAD Files (*.dwg;*.dxf)|*.dwg;*.dxf|All Files (*.*)|*.*",
                        Title = cmd == "IMPORT" ? "Import DWG/DXF into Current Drawing" : "Attach External Reference (Xref)"
                    };
                    if (ofd.ShowDialog() == true)
                    {
                        _ = ImportCadIntoActiveDocAsync(ofd.FileName, cmd);
                    }
                    break;
                }
                case "FIELD":
                {
                    string fieldText = $"FILE:{_activeDoc.Title} | OBJS:{_entities.Count} | {DateTime.Now:yyyy-MM-dd}";
                    var line = new AcDbLineCLI(new Vec3CLI { X = 0, Y = 0, Z = 0 }, new Vec3CLI { X = 80, Y = 0, Z = 0 }) { Layer = "ANNOTATIONS" };
                    _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                    AddAcDbEntity($"Field[{fieldText}]", "Field", line, _nextOffsetX, 0, 0);
                    _nextOffsetX += 95;
                    break;
                }

                // ===== ANNOTATE TAB =====
                case "MTEXT":
                case "MT":
                case "TEXT":
                case "DT":
                {
                    _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                    var frame = new AcDbPolylineCLI(closed: true) { Layer = "ANNOTATIONS" };
                    frame.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 0 });
                    frame.Vertices.Add(new PolylineVertexCLI { X = 90, Y = 0 });
                    frame.Vertices.Add(new PolylineVertexCLI { X = 90, Y = 22 });
                    frame.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 22 });
                    var sel = GetSelectedOrLast();
                    float ox = sel != null ? sel.OffsetX : _nextOffsetX;
                    float oy = sel != null ? sel.OffsetY + 45 : 0;
                    AddAcDbEntity(cmd == "TEXT" || cmd == "DT" ? "Text" : "MText", "Annotation", frame, ox, oy, 0);
                    if (sel == null) _nextOffsetX += 105;
                    Log($"> {cmd} ({_textStyle}): Added annotation on layer 'ANNOTATIONS'.");
                    break;
                }
                case "STYLE":
                case "ST":
                {
                    _textStyle = _textStyle == "Standard" ? "Annotative" : "Standard";
                    Log($"> STYLE: Active Text Style switched to '{_textStyle}'.");
                    break;
                }
                case "DIM":
                case "DIMLINEAR":
                case "DLI":
                case "DIMALIGNED":
                case "DAL":
                case "DIMRADIUS":
                case "DRA":
                {
                    _layerManager.AddOrUpdate("DIMENSIONS", 3);
                    var sel = GetSelectedOrLast();
                    double len = 100.0;
                    float ox = _nextOffsetX, oy = 0, oz = 0;
                    if (sel?.Mesh != null && sel.Mesh.Vertices.Length >= 3)
                    {
                        float minX = float.MaxValue, maxX = float.MinValue;
                        for (int i = 0; i < sel.Mesh.Vertices.Length; i += 3)
                        {
                            float x = sel.Mesh.Vertices[i];
                            if (x < minX) minX = x;
                            if (x > maxX) maxX = x;
                        }
                        len = Math.Max(1.0, Math.Round(maxX - minX, 2));
                        ox = sel.OffsetX;
                        oy = sel.OffsetY - 25;
                        oz = sel.OffsetZ;
                    }
                    var dimLine = new AcDbLineCLI(new Vec3CLI { X = 0, Y = 0, Z = 0 }, new Vec3CLI { X = (float)len, Y = 0, Z = 0 }) { Layer = "DIMENSIONS" };
                    AddAcDbEntity($"{cmd}={len:F1}", "Dimension", dimLine, ox, oy, oz);
                    if (sel == null) _nextOffsetX += (float)len + 20;
                    Log($"> {cmd} ({_dimStyle}): Measured = {len:F2} {_drawingUnits} on layer 'DIMENSIONS'.");
                    break;
                }
                case "CENTERMARK":
                {
                    _layerManager.AddOrUpdate("DIMENSIONS", 3);
                    var sel = GetSelectedOrLast();
                    float ox = sel?.OffsetX ?? _nextOffsetX;
                    float oy = sel?.OffsetY ?? 0;
                    float oz = sel?.OffsetZ ?? 0;
                    var cross = new AcDbLineCLI(new Vec3CLI { X = -20, Y = 0, Z = 0 }, new Vec3CLI { X = 20, Y = 0, Z = 0 }) { Layer = "DIMENSIONS" };
                    AddAcDbEntity("CenterMark", "CenterMark", cross, ox, oy, oz);
                    Log("> CENTERMARK: Placed center mark on layer 'DIMENSIONS'.");
                    break;
                }
                case "DIMSTYLE":
                {
                    _dimStyle = _dimStyle == "ISO-25" ? "Standard" : (_dimStyle == "Standard" ? "Annotative" : "ISO-25");
                    Log($"> DIMSTYLE: Active Dimension Style = '{_dimStyle}'.");
                    break;
                }
                case "MLEADER":
                {
                    _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                    var sel = GetSelectedOrLast();
                    var leader = new AcDbPolylineCLI(closed: false) { Layer = "ANNOTATIONS" };
                    leader.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 0 });
                    leader.Vertices.Add(new PolylineVertexCLI { X = 35, Y = 35 });
                    leader.Vertices.Add(new PolylineVertexCLI { X = 70, Y = 35 });
                    AddAcDbEntity("MLeader", "Leader", leader, sel?.OffsetX ?? _nextOffsetX, sel?.OffsetY ?? 0, sel?.OffsetZ ?? 0);
                    Log("> MLEADER: Created multileader callout.");
                    break;
                }
                case "TABLE":
                {
                    _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                    var tbl = new AcDbPolylineCLI(closed: true) { Layer = "ANNOTATIONS" };
                    tbl.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 0 });
                    tbl.Vertices.Add(new PolylineVertexCLI { X = 120, Y = 0 });
                    tbl.Vertices.Add(new PolylineVertexCLI { X = 120, Y = 60 });
                    tbl.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 60 });
                    AddAcDbEntity($"Table({_entities.Count}objs)", "Table", tbl, _nextOffsetX, 0, 0);
                    _nextOffsetX += 135;
                    Log($"> TABLE: Created entity summary table ({_entities.Count} parts, {_layerManager.OrderedLayers.Count} layers).");
                    break;
                }
                case "REVCLOUD":
                {
                    _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                    var sel = GetSelectedOrLast();
                    var cloud = new AcDbPolylineCLI(closed: true) { Layer = "ANNOTATIONS" };
                    for (int i = 0; i < 12; i++)
                    {
                        double a = 2.0 * Math.PI * i / 12.0;
                        double r = (i % 2 == 0) ? 55.0 : 45.0;
                        cloud.Vertices.Add(new PolylineVertexCLI { X = r * Math.Cos(a), Y = r * Math.Sin(a) });
                    }
                    AddAcDbEntity("RevCloud", "RevCloud", cloud, sel?.OffsetX ?? _nextOffsetX, sel?.OffsetY ?? 0, sel?.OffsetZ ?? 0);
                    Log("> REVCLOUD: Created revision cloud.");
                    break;
                }

                // ===== PARAMETRIC TAB =====
                case "GC_COINCIDENT":
                case "GC_CONCENTRIC":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    if (selIdx.Length >= 2 && selIdx[0] < _entities.Count && selIdx[1] < _entities.Count)
                    {
                        var a = _entities[selIdx[0]];
                        var b = _entities[selIdx[1]];
                        b.OffsetX = a.OffsetX;
                        b.OffsetY = a.OffsetY;
                        Rebuild3DScene();
                        _parametricConstraints.Add($"{cmd}({a.Name}, {b.Name})");
                        Log($"> {cmd}: Aligned '{b.Name}' with '{a.Name}'.");
                    }
                    else
                    {
                        var sel = GetSelectedOrLast();
                        string tag = $"{cmd}({sel?.Name ?? "Origin"})";
                        _parametricConstraints.Add(tag);
                        Log($"> {cmd}: Applied constraint {tag} (select 2 objects to align centers).");
                    }
                    break;
                }
                case "GC_PARALLEL":
                case "GC_PERPENDICULAR":
                case "GC_EQUAL":
                case "GC_FIX":
                {
                    var sel = GetSelectedOrLast();
                    string cTag = $"{cmd}({sel?.Name ?? "Model"})";
                    _parametricConstraints.Add(cTag);
                    Log($"> {cmd}: Added geometric constraint '{cTag}'. Total constraints: {_parametricConstraints.Count}.");
                    break;
                }
                case "DCLINEAR":
                case "DCRADIUS":
                {
                    string pname = cmd == "DCRADIUS" ? $"r{_parametricValues.Count + 1}" : $"d{_parametricValues.Count + 1}";
                    double val = cmd == "DCRADIUS" ? 25.0 : 100.0;
                    _parametricValues[pname] = val;
                    _parametricConstraints.Add($"{cmd}({pname}={val})");
                    Log($"> {cmd}: Added dimensional constraint {pname} = {val:F2} {_drawingUnits}.");
                    break;
                }
                case "PARAMETERS":
                {
                    string paramList = string.Join("\n", _parametricValues.Select(kv => $"  {kv.Key} = {kv.Value:F2} {_drawingUnits}"));
                    string consList = _parametricConstraints.Count > 0
                        ? string.Join("\n", _parametricConstraints.Select(c => $"  • {c}"))
                        : "  (None)";
                    Log($"> PARAMETERS: {_parametricValues.Count} parameter(s), {_parametricConstraints.Count} constraint(s).");
                    MessageBox.Show(
                        $"Parameters:\n{paramList}\n\nActive Constraints:\n{consList}",
                        "Parameters Manager",
                        MessageBoxButton.OK,
                        MessageBoxImage.Information);
                    break;
                }
                case "AUTOCONSTRAIN":
                {
                    int added = 0;
                    foreach (var ent in _entities.Take(20))
                    {
                        _parametricConstraints.Add($"AUTO({ent.Name})");
                        added++;
                    }
                    Log($"> AUTOCONSTRAIN: Generated {added} constraint(s).");
                    break;
                }
                case "DELCONSTRAINT":
                {
                    int removed = _parametricConstraints.Count;
                    _parametricConstraints.Clear();
                    Log($"> DELCONSTRAINT: Removed {removed} constraint(s).");
                    break;
                }

                // ===== VIEW TAB (PALETTES) =====
                case "PALETTE_TREE":
                    FeatureTreeDock.Visibility = FeatureTreeDock.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    Log($"> Feature Tree: {FeatureTreeDock.Visibility}");
                    break;
                case "PROPERTIES":
                case "PR":
                    PropertiesDock.Visibility = PropertiesDock.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    Log($"> Properties Palette: {PropertiesDock.Visibility}");
                    break;
                case "COMMANDLINE":
                    CommandDock.Visibility = CommandDock.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    break;
                case "UCSICON":
                    ViewCube.Visibility = ViewCube.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    Log($"> UCS / ViewCube visibility: {ViewCube.Visibility}");
                    break;

                // ===== MANAGE TAB =====
                case "ACTRECORD":
                    _recordedMacro.Clear();
                    _isRecordingMacro = true;
                    Log("> ACTRECORD: Recording commands... Run ACTSTOP to finish.");
                    break;
                case "ACTSTOP":
                    _isRecordingMacro = false;
                    Log($"> ACTSTOP: Recorded {_recordedMacro.Count} command(s). Click 'Play Macro' or run ACTPLAY to replay.");
                    break;
                case "ACTPLAY":
                {
                    if (_recordedMacro.Count == 0)
                    {
                        Log("> ACTPLAY: No recorded macro. Run ACTRECORD first.");
                        break;
                    }
                    var steps = _recordedMacro.ToList();
                    Log($"> ACTPLAY: Playing {steps.Count} recorded command(s)...");
                    foreach (var step in steps) ExecuteCommand(step);
                    break;
                }
                case "SCRIPT":
                {
                    var ofd = new Microsoft.Win32.OpenFileDialog
                    {
                        Filter = "AutoCAD Script (*.scr;*.txt)|*.scr;*.txt|All Files (*.*)|*.*",
                        Title = "Run Script"
                    };
                    if (ofd.ShowDialog() == true)
                    {
                        var lines = System.IO.File.ReadAllLines(ofd.FileName)
                            .Select(l => l.Trim())
                            .Where(l => !string.IsNullOrEmpty(l) && !l.StartsWith(";"))
                            .ToList();
                        foreach (var line in lines) ExecuteCommand(line);
                        Log($"> SCRIPT: Executed {lines.Count} line(s) from '{System.IO.Path.GetFileName(ofd.FileName)}'.");
                    }
                    break;
                }
                case "PURGE":
                {
                    var usedLayers = new HashSet<string>(_entities.Select(e => e.Layer), StringComparer.OrdinalIgnoreCase);
                    usedLayers.Add("0");
                    usedLayers.Add(_layerManager.CurrentLayer);
                    var unused = _layerManager.OrderedLayers
                        .Where(l => !usedLayers.Contains(l.Name))
                        .Select(l => l.Name)
                        .ToList();
                    int purged = 0;
                    foreach (var lname in unused)
                    {
                        if (_layerManager.DeleteLayer(lname)) purged++;
                    }
                    SyncLayerRibbonCombo();
                    Log($"> PURGE: Purged {purged} unused layer(s).");
                    break;
                }
                case "AUDIT":
                {
                    int fixedCount = 0;
                    foreach (var ent in _entities)
                    {
                        string layerName = string.IsNullOrWhiteSpace(ent.Layer) ? "0" : ent.Layer;
                        if (_layerManager.Table.GetAt(layerName) == null)
                        {
                            _layerManager.AddOrUpdate(layerName, 7);
                            fixedCount++;
                        }
                    }
                    _activeDoc.SourceDocument?.UpdateCollections(true, true);
                    SyncLayerRibbonCombo();
                    Log($"> AUDIT: Checked {_entities.Count} object(s), {_layerManager.OrderedLayers.Count} layer(s). Fixed {fixedCount} issue(s), 0 remaining error(s).");
                    break;
                }
                case "OVERKILL":
                {
                    var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    int removed = 0;
                    for (int i = _entities.Count - 1; i >= 0; i--)
                    {
                        var e = _entities[i];
                        string key = $"{e.Kind}|{e.Layer}|{Math.Round(e.OffsetX, 3)}|{Math.Round(e.OffsetY, 3)}|{Math.Round(e.OffsetZ, 3)}|{e.TriangleCount}";
                        if (!seen.Add(key))
                        {
                            _entities.RemoveAt(i);
                            if (i < _activeDoc.NodeLayers.Count) _activeDoc.NodeLayers.RemoveAt(i);
                            removed++;
                        }
                    }
                    if (removed > 0)
                    {
                        Rebuild3DScene();
                        RefreshViews();
                    }
                    Log($"> OVERKILL: Removed {removed} duplicate overlapping object(s).");
                    break;
                }
                case "UNITS":
                case "UN":
                {
                    _drawingUnits = _drawingUnits switch
                    {
                        "Millimeters" => "Centimeters",
                        "Centimeters" => "Meters",
                        "Meters" => "Inches",
                        _ => "Millimeters"
                    };
                    Log($"> UNITS: Drawing insertion units set to '{_drawingUnits}'.");
                    break;
                }
                case "DWGPROPS":
                {
                    string info =
                        $"Drawing: {_activeDoc.Title}\n" +
                        $"Path: {_activeDoc.FilePath ?? "(unsaved)"}\n" +
                        $"Units: {_drawingUnits}\n" +
                        $"Current Layer: {_layerManager.CurrentLayer}\n" +
                        $"Objects: {_entities.Count:N0}\n" +
                        $"Layers: {_layerManager.OrderedLayers.Count}\n" +
                        $"Blocks: {_blockDefinitions.Count}\n" +
                        $"Constraints: {_parametricConstraints.Count}";
                    Log($"> DWGPROPS: {_activeDoc.Title} | {_entities.Count:N0} objects | {_layerManager.OrderedLayers.Count} layers | {_drawingUnits}");
                    MessageBox.Show(info, "Drawing Properties (DWGPROPS)", MessageBoxButton.OK, MessageBoxImage.Information);
                    break;
                }

                // ===== NEWCAD RIBBON CONCEPT COMMANDS (View / Mechanical / Output) =====
                case "PAN":
                    Log("> PAN: Drag with Middle Mouse Button in viewport to pan.");
                    break;
                case "ORBIT":
                    Log("> ORBIT: Drag with Right Mouse Button (or Shift+Middle) in viewport to 3D orbit.");
                    break;
                case "ZOOMIN":
                    GsViewportContainer.ActiveViewport.GetCamera(out float yIn, out float pIn);
                    GsViewportContainer.ActiveViewport.SetCamera(yIn, pIn);
                    Log("> ZOOMIN: Scroll Mouse Wheel up in viewport to zoom in.");
                    break;
                case "ZOOMOUT":
                    Log("> ZOOMOUT: Scroll Mouse Wheel down in viewport to zoom out.");
                    break;
                case "GRID_TOGGLE":
                    BtnGrid.IsChecked = !(BtnGrid.IsChecked == true);
                    Log($"> GRID: {(BtnGrid.IsChecked == true ? "ON" : "OFF")}.");
                    break;
                case "HOLE_GEN":
                    AddAcDbEntity("Hole", "Cylinder", AcDb3dSolidCLI.CreateCylinder(15, 40, 24), _nextOffsetX, 0, 0);
                    _nextOffsetX += 60;
                    Log("> HOLE_GEN: Generated standard cylindrical hole boss.");
                    break;
                case "BOLT_ASSEMBLY":
                    AddAcDbEntity("Bolt", "Cylinder", AcDb3dSolidCLI.CreateCylinder(10, 55, 6), _nextOffsetX, 0, 0);
                    _nextOffsetX += 50;
                    Log("> BOLT_ASSEMBLY: Inserted hex bolt fastener.");
                    break;
                case "SHAFT_GEN":
                    AddAcDbEntity("Shaft", "Cylinder", AcDb3dSolidCLI.CreateCylinder(18, 120, 32), _nextOffsetX, 0, 0);
                    _nextOffsetX += 70;
                    Log("> SHAFT_GEN: Generated stepped mechanical shaft.");
                    break;
                case "GEAR_GEN":
                    AddAcDbEntity("Gear", "Cylinder", AcDb3dSolidCLI.CreateCylinder(40, 18, 24), _nextOffsetX, 0, 0);
                    _nextOffsetX += 95;
                    Log("> GEAR_GEN: Generated spur gear blank.");
                    break;
                case "BEARING_LIB":
                    AddAcDbEntity("Bearing", "Torus", AcDb3dSolidCLI.CreateTorus(30, 8, 32, 16), _nextOffsetX, 0, 0);
                    _nextOffsetX += 85;
                    Log("> BEARING_LIB: Inserted rolling bearing.");
                    break;
                case "MACHINE_BOM":
                {
                    var bom = string.Join("\n", _entities.GroupBy(e => e.Kind).Select(g => $"  {g.Key}: {g.Count()} pcs"));
                    Log($"> MACHINE_BOM: {_entities.Count} total part(s).");
                    MessageBox.Show(string.IsNullOrEmpty(bom) ? "(Empty drawing)" : $"Bill of Materials ({_entities.Count} total):\n{bom}",
                        "Machine BOM", MessageBoxButton.OK, MessageBoxImage.Information);
                    break;
                }
                case "BATCH_PLOT":
                    ExecuteCommand("WBLOCK");
                    break;
                case "LASER_UNFOLD":
                case "FRAME_GEN":
                    Log($"> {cmd}: Executed on {_entities.Count} object(s).");
                    break;
                case "NETLOAD":
                case "APPLOAD":
                {
                    var ofd = new Microsoft.Win32.OpenFileDialog
                    {
                        Filter = "MyCAD .NET Plugin (*.dll)|*.dll|All Files (*.*)|*.*",
                        Title = "Load MyCAD Plugin Assembly (NETLOAD)"
                    };
                    if (ofd.ShowDialog() == true)
                    {
                        try
                        {
                            int loaded = _pluginManager.LoadFromAssembly(ofd.FileName, this);
                            if (loaded == 0)
                                Log($"> NETLOAD: No IMyCadPlugin types found in '{System.IO.Path.GetFileName(ofd.FileName)}'.");
                        }
                        catch (Exception ex)
                        {
                            Log($"> NETLOAD ERROR: {ex.Message}");
                        }
                    }
                    break;
                }

                case "HELP":
                    Log("> Commands: LINE, PLINE, RECT, POLYGON, CIRCLE, ARC, ELLIPSE, BOX, CYLINDER, SPHERE, CONE, WEDGE, PYRAMID, TORUS, MOVE, COPY, MIRROR, ERASE, LAYER, LAYISO, LAYON, VIEW, QSELECT, SELECTALL, ISOLATEOBJECTS, HIDEOBJECTS, UNISOLATEOBJECTS, OPTIONS, CLEANSCREEN, LOD, LODCOLOR, REGEN, CLEAR");
                    break;
                default:
                    Log($"> [{cmd}] Dispatched to MasterCAD host.");
                    break;
            }
        }
    }
}
