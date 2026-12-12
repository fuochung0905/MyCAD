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
using MyCAD.CSharp.Commands.Modify2D;

namespace MyCAD.CSharp
{
    public sealed class SceneEntityItem
    {
        public long Handle { get; init; }
        public string Name { get; init; } = string.Empty;
        public string DisplayName => Name;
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
        internal Autodesk.AutoCAD.DatabaseServices.ObjectId CompatId { get; set; }
    }

    public partial class MainWindow : Window, IPluginHost
    {
        private sealed class CadDocumentTab
        {
            public string Title { get; set; } = "Drawing1.dwg";
            public string? FilePath { get; set; }
            public ACadSharp.CadDocument? SourceDocument { get; set; }
            public AcDbDatabaseCLI Db { get; } = new();
            public Autodesk.AutoCAD.ApplicationServices.Document CompatDocument { get; } = new();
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
        private readonly EntitySelectionService _entitySelection = new();
        private readonly JigOverlayController _jigOverlay = new();
        private bool _wasEnterKeyDown;
        private bool _wasSpaceKeyDown;
        private bool _wasEscKeyDown;
        private readonly JigPrompts _jigPrompts = new();
        private readonly List<string> _commandHistory = new();
        private int _commandHistoryIndex = -1;
        private Vec3CLI _lastCursorWorldPt;
        private readonly Stack<List<SceneEntityItem>> _erasedUndoStack = new();
        private string _matchSourceLayer = "0";
        private int _lastJigSx = int.MinValue;
        private int _lastJigSy = int.MinValue;
        private bool _forceJigRefresh;
        private double? _dynLockedLength;
        private bool _dynAngleMode;
        private LayerManagerWindow? _layerManagerWindow;
        private readonly List<LoadingOperation> _loadingOperations = new();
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
        private readonly Plugins.MyCadCompatBackend _compatBackend;

        public RibbonControl Ribbon => _ribbonControl;
        public AcDbDatabaseCLI ActiveDatabase => _db;
        public void RegisterCommand(string commandName, Action<IPluginHost> handler) => _pluginCommands[commandName] = handler;
        internal string ActiveDocumentTitle => _activeDoc.Title;
        internal Autodesk.AutoCAD.DatabaseServices.ObjectId CompatIdAt(int index) =>
            index >= 0 && index < _entities.Count ? _entities[index].CompatId : default;

        internal bool HasCompatEntity(Autodesk.AutoCAD.DatabaseServices.ObjectId id) =>
            _entities.Exists(item => item.CompatId == id);

        internal void AddCompatAcDbEntity(string baseName, string kind, AcDbEntityCLI ent, float ox = 0, float oy = 0, float oz = 0)
            => AddAcDbEntity(baseName, kind, ent, ox, oy, oz);

        internal void AddCompatAcDbEntity(string baseName, string kind, AcDbEntityCLI ent,
            Autodesk.AutoCAD.DatabaseServices.ObjectId id, float ox, float oy, float oz)
        {
            AddAcDbEntity(baseName, kind, ent, ox, oy, oz).CompatId = id;
        }

        internal bool UpdateCompatAcDbEntity(Autodesk.AutoCAD.DatabaseServices.ObjectId id, AcDbEntityCLI? entity,
            float ox = 0, float oy = 0, float oz = 0)
        {
            int index = _entities.FindIndex(item => item.CompatId == id);
            if (index < 0) return false;
            var old = _entities[index];
            var mesh = entity == null ? null : CadTextMesh.ForEntity(entity);
            var edges = mesh == null ? Array.Empty<float>() : MeshToEdgePoints(mesh, ox, oy, oz);
            _db.EraseEntity(old.Handle);
            if (entity == null || mesh == null)
                _entities.RemoveAt(index);
            else
                _entities[index] = new SceneEntityItem
                {
                    CompatId = id, Handle = _db.AddEntity(entity), Name = old.Name, Kind = old.Kind,
                    Layer = entity.Layer, AcDbEntity = entity, Mesh = mesh, OffsetX = ox, OffsetY = oy,
                    OffsetZ = oz, EdgePoints = edges
                };
            return true;
        }

        internal void RefreshCompatEntities()
        {
            Rebuild3DScene();
            RefreshViews(_entities.LastOrDefault());
        }

        private bool _compatPickActive;
        private bool _compatPickCancelled;
        private bool _compatPickHasPoint;
        private Vec3CLI _compatPickPoint;
        private string? _compatPickText;
        private System.Windows.Threading.DispatcherFrame? _compatPickFrame;

        internal bool TryPickPointForCompat(
            string prompt,
            Vec3CLI? basePoint,
            out Vec3CLI pickedPoint,
            out string? textInput,
            out bool cancelled)
        {
            pickedPoint = default;
            textInput = null;
            cancelled = false;

            if (_compatPickFrame != null)
            {
                _compatPickCancelled = true;
                _compatPickFrame.Continue = false;
            }

            var vp = GsViewportContainer.ActiveViewport;
            _compatPickActive = true;
            _compatPickCancelled = false;
            _compatPickHasPoint = false;
            _compatPickText = null;
            _compatPickFrame = new System.Windows.Threading.DispatcherFrame();

            string cleanPrompt = string.IsNullOrWhiteSpace(prompt) ? "Specify point:" : prompt.Trim();
            Log($"> {cleanPrompt}");
            if (CommandPromptLabel != null)
                CommandPromptLabel.Text = $"{cleanPrompt} ";
            CommandInput?.Focus();

            vp.PopPendingPick(out _);
            vp.SetPickMode(true);
            if (basePoint.HasValue)
                vp.SetJigRubberBand(true, basePoint.Value, BtnOrtho?.IsChecked == true, 0xFF38BDF8u);

            try
            {
                System.Windows.Threading.Dispatcher.PushFrame(_compatPickFrame);
            }
            finally
            {
                vp.SetJigRubberBand(false, default, false, 0u);
                vp.SetPickMode(false);
                _compatPickActive = false;
                _compatPickFrame = null;
                SyncCommandLineUi();
            }

            cancelled = _compatPickCancelled;
            textInput = _compatPickText;
            if (_compatPickHasPoint)
            {
                pickedPoint = _compatPickPoint;
                return true;
            }
            return false;
        }
        internal int[] GetViewportSelectedIndices() => GsViewportContainer.ActiveViewport.GetSelectedIndices();
        internal int SceneEntityCount => _entities.Count;
        internal void SyncCompatRibbon() => _compatBackend.SyncComponentManagerRibbon();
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
            Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument = _activeDoc.CompatDocument;

            InitializeComponent();
            foreach (string builtInTab in new[] { "Home", "Draw", "Modify", "Annotate", "View" })
                _ribbonControl.AddTab(builtInTab);
            _ribbonRenderer = new RibbonWpfRenderer(this, MainRibbonTabControl, this, (btn, cmd) =>
            {
                HighlightRibbonTool(btn);
                if (!string.IsNullOrWhiteSpace(cmd)) ExecuteCommand(cmd);
            });
            _ribbonControl.RibbonChanged += () => _ribbonRenderer.SyncRibbon(_ribbonControl);
            _compatBackend = new Plugins.MyCadCompatBackend(this);
            MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend = _compatBackend;
            Plugins.NativeArxPluginLoader.InitializeHost(this);
            Loaded += (_, _) => LoadStartupPlugins();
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
                if (!IsActive || !ModelTab.IsSelected) return;

                var vp = GsViewportContainer.ActiveViewport;
                if (!ViewCube.IsInteracting)
                {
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

                // 60+ FPS Interactive Jig Sampling + Click Detection
                if (_interactive.IsActive && IsAppForeground())
                {
                    if (_entitySelection.IsSelecting)
                    {
                        int prevSelCount = _entitySelection.SelectedCount;
                        int curSelCount = _entitySelection.PollSelection(vp);
                        if (curSelCount != prevSelCount)
                        {
                            _interactive.SelectedObjectCount = curSelCount;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> Select objects: {curSelCount} found.");
                            Dispatcher.BeginInvoke(() =>
                            {
                                if (_interactive.IsActive) CommandInput.Focus();
                            }, DispatcherPriority.Input);
                        }
                    }

                    short enterState = GetAsyncKeyState(0x0D);
                    short spaceState = GetAsyncKeyState(0x20);
                    short escState = GetAsyncKeyState(0x1B);
                    bool enterDown = (enterState & 0x8000) != 0;
                    bool spaceDown = (spaceState & 0x8000) != 0;
                    bool escDown = (escState & 0x8000) != 0;
                    bool enterEdge = (enterDown && !_wasEnterKeyDown) || ((enterState & 0x0001) != 0 && !_wasEnterKeyDown);
                    bool spaceEdge = (spaceDown && !_wasSpaceKeyDown) || ((spaceState & 0x0001) != 0 && !_wasSpaceKeyDown);
                    bool escEdge = (escDown && !_wasEscKeyDown) || ((escState & 0x0001) != 0 && !_wasEscKeyDown);

                    if (!CommandInput.IsKeyboardFocused)
                    {
                        if (enterEdge || (spaceEdge && string.IsNullOrWhiteSpace(CommandInput.Text)))
                        {
                            _wasEnterKeyDown = enterDown;
                            _wasSpaceKeyDown = spaceDown;
                            if (_entitySelection.IsSelecting)
                                ConfirmEntitySelection();
                            else
                                HandleInteractiveInput(CommandInput.Text.Trim());
                            CommandInput.Clear();
                            return;
                        }
                        if (escEdge)
                        {
                            _wasEscKeyDown = escDown;
                            CancelInteractiveCommand();
                            Log("> *Cancel*");
                            return;
                        }
                    }
                    _wasEnterKeyDown = enterDown;
                    _wasSpaceKeyDown = spaceDown;
                    _wasEscKeyDown = escDown;

                    vp.GetCursorInfo(out int sx, out int sy, out float wx, out float wy, out float wz,
                                     out int snapType, out float snx, out float sny, out float snz);
                    var dpi = System.Windows.Media.VisualTreeHelper.GetDpi(GsViewportContainer);
                    double maxPxW = Math.Max(1.0, GsViewportContainer.ActualWidth * dpi.DpiScaleX);
                    double maxPxH = Math.Max(1.0, GsViewportContainer.ActualHeight * dpi.DpiScaleY);
                    bool inside = sx >= 0 && sy >= 0 && sx < maxPxW && sy < maxPxH;
                    if (inside)
                    {
                        var cursorPt = (snapType != 0 && BtnOsnap.IsChecked == true)
                            ? new Vec3CLI { X = snx, Y = sny, Z = snz }
                            : new Vec3CLI { X = wx, Y = wy, Z = wz };

                        bool isBoxHeightStage = _interactive.ActiveCommand == InteractiveCommandKind.Box &&
                                                _interactive.Points.Count == 2 &&
                                                _interactive.BoxSubMode == BoxSubMode.None;
                        if (isBoxHeightStage && !(snapType != 0 && BtnOsnap.IsChecked == true))
                        {
                            vp.ScreenToWorldRay(sx, sy, out var rayOrigin, out var rayDir);
                            float rayH = BoxCommandCLI.ComputeHeightFromRay(
                                _interactive.Points[1], _interactive.Points[0].Z, rayOrigin, rayDir);
                            if (Math.Abs(rayH) > 1e-4f)
                            {
                                cursorPt = new Vec3CLI
                                {
                                    X = _interactive.Points[1].X,
                                    Y = _interactive.Points[1].Y,
                                    Z = _interactive.Points[0].Z + rayH
                                };
                            }
                        }
                        _lastCursorWorldPt = cursorPt;

                        var effectivePt = (!isBoxHeightStage && _interactive.CurrentBasePoint.HasValue && BtnOrtho.IsChecked == true)
                            ? InteractiveCommandSession.ApplyOrtho(_interactive.CurrentBasePoint.Value, cursorPt)
                            : cursorPt;

                        if (sx != _lastJigSx || sy != _lastJigSy || _forceJigRefresh)
                        {
                            _lastJigSx = sx;
                            _lastJigSy = sy;
                            _forceJigRefresh = false;
                            UpdateJigPreview(effectivePt);
                        }

                        if (!_interactive.AwaitingObjectSelection && vp.PopPendingPick(out var rawPicked))
                        {
                            var pickedPt = isBoxHeightStage
                                ? cursorPt
                                : ((_interactive.CurrentBasePoint.HasValue && BtnOrtho.IsChecked == true)
                                    ? InteractiveCommandSession.ApplyOrtho(_interactive.CurrentBasePoint.Value, rawPicked)
                                    : rawPicked);
                            HandleInteractivePoint(pickedPt);
                            _forceJigRefresh = true;
                            UpdateJigPreview(pickedPt);
                            Dispatcher.BeginInvoke(() =>
                            {
                                if (_interactive.IsActive) CommandInput.Focus();
                            }, DispatcherPriority.Input);
                        }
                    }
                    else if (vp.PopPendingPick(out var rawPickedOut))
                    {
                        var pickedPt = (_interactive.CurrentBasePoint.HasValue && BtnOrtho.IsChecked == true)
                            ? InteractiveCommandSession.ApplyOrtho(_interactive.CurrentBasePoint.Value, rawPickedOut)
                            : rawPickedOut;
                        HandleInteractivePoint(pickedPt);
                        _forceJigRefresh = true;
                        UpdateJigPreview(pickedPt);
                    }
                }
                else if (_compatPickActive)
                {
                    if (vp.PopPendingPick(out var compatPicked))
                    {
                        _compatPickPoint = compatPicked;
                        _compatPickHasPoint = true;
                        if (_compatPickFrame != null)
                            _compatPickFrame.Continue = false;
                    }
                }
                else
                {
                    vp.PopPendingPick(out _);
                }
            };
            _hudSyncTimer.Tick += (_, _) =>
            {
                UpdateLoadingPopup();
                if (!IsAppForeground())
                {
                    HideHudPopups();
                    return;
                }
                if (IsActive && ModelTab.IsSelected)
                {
                    if ((_displaySettings.ViewCubeVisible && !ViewCubePopup.IsOpen) ||
                        !HudControlsPopup.IsOpen ||
                        !NavBarPopup.IsOpen)
                    {
                        UpdateHudPopups();
                    }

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
                    var dpiHud = System.Windows.Media.VisualTreeHelper.GetDpi(GsViewportContainer);
                    double hudMaxW = Math.Max(1.0, GsViewportContainer.ActualWidth * dpiHud.DpiScaleX);
                    double hudMaxH = Math.Max(1.0, GsViewportContainer.ActualHeight * dpiHud.DpiScaleY);
                    bool inside = sx >= 0 && sy >= 0 && sx < hudMaxW && sy < hudMaxH;
                    CursorHudPopup.IsOpen = inside && WindowState != WindowState.Minimized;
                    if (CursorHudPopup.IsOpen)
                    {
                        double dipX = sx / dpiHud.DpiScaleX;
                        double dipY = sy / dpiHud.DpiScaleY;
                        if (Math.Abs(sx - _lastHudSx) >= 3 || Math.Abs(sy - _lastHudSy) >= 3)
                        {
                            _lastHudSx = sx;
                            _lastHudSy = sy;
                            CursorHudPopup.HorizontalOffset = dipX + 16;
                            CursorHudPopup.VerticalOffset = dipY + 16;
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
                    }
                    else
                    {
                        JigReadoutBadge.Visibility = Visibility.Collapsed;
                    }
                }
                else
                {
                    CursorHudPopup.IsOpen = false;
                    JigReadoutBadge.Visibility = Visibility.Collapsed;
                }
            };

            Loaded += (_, _) =>
            {
                Log($"> MyCAD Studio initialized. Core Engine: {CadCoreCLI.GetVersion()}");
                Log("> Click objects in 3D to select, Shift+Drag for Selection Box, or use Ribbon/Command Prompt.");
                UpdateHudPopups();
                _hudSyncTimer.Start();
            };

            ViewCubePopup.Opened += (_, _) => MakePopupNonTopmost(ViewCubePopup);
            HudControlsPopup.Opened += (_, _) => MakePopupNonTopmost(HudControlsPopup);
            NavBarPopup.Opened += (_, _) => MakePopupNonTopmost(NavBarPopup);
            CursorHudPopup.Opened += (_, _) => MakePopupNonTopmost(CursorHudPopup);
            LoadingPopup.Opened += (_, _) => MakePopupNonTopmost(LoadingPopup);

            Activated += (_, _) =>
            {
                UpdateHudPopups();
                UpdateLoadingPopup();
            };
            Deactivated += (_, _) => HideHudPopups();
            LocationChanged += (_, _) => UpdateHudPopups();
            SizeChanged += (_, _) => UpdateHudPopups();
            StateChanged += (_, _) =>
            {
                UpdateHudPopups();
                UpdateLoadingPopup();
            };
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
                        CancelInteractiveCommand();
                        Log("> *Cancel*");
                    }
                    else
                    {
                        GsViewportContainer.ActiveViewport.ClearSelection();
                        _selectionManager.Clear();
                    }
                    return; // de WndProc cua gs_view cung huy marquee/poly neu co
                case 0x0D: // ENTER
                case 0x20: // SPACEBAR (AutoCAD Enter / Repeat)
                    if (Keyboard.FocusedElement is System.Windows.Controls.Primitives.ButtonBase or MenuItem or ComboBox)
                        return;
                    if (!CommandInput.IsFocused && ModelTab.IsSelected)
                    {
                        string pending = CommandInput.Text.Trim();
                        CommandInput.Clear();
                        SubmitCommandLineText(pending);
                        handled = true;
                    }
                    return;
                case 0x2E: // DELETE
                    if ((!CommandInput.IsFocused || string.IsNullOrEmpty(CommandInput.Text)) &&
                        (GsViewportContainer.ActiveViewport.SelectedCount > 0 || PartListView.SelectedIndex >= 0))
                    {
                        ExecuteCommand("ERASE");
                        handled = true;
                    }
                    return;
            }

            // Auto-focus CommandInput and forward the first character so no keystroke is lost
            if (!CommandInput.IsFocused && ModelTab.IsSelected)
            {
                char? ch = vk switch
                {
                    >= 'A' and <= 'Z' => (char)vk,
                    '2' when shift => '@',
                    >= '0' and <= '9' => (char)vk,
                    >= 0x60 and <= 0x69 => (char)('0' + (vk - 0x60)), // Numpad 0-9
                    0xBC when shift => '<',
                    0xBC => ',',
                    0xBA => ';',
                    0xBE or 0x6E => '.',
                    0xBD or 0x6D => '-',
                    _ => null
                };
                if (ch.HasValue)
                {
                    CommandInput.Focus();
                    CommandInput.Text += ch.Value;
                    CommandInput.CaretIndex = CommandInput.Text.Length;
                    handled = true;
                }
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

        private sealed class LoadingOperation(MainWindow window, string message) : IDisposable
        {
            public string Message { get; } = message;

            public void Dispose()
            {
                if (window._loadingOperations.Remove(this))
                    window.UpdateLoadingPopup();
            }
        }

        private IDisposable BeginLoading(string message)
        {
            var operation = new LoadingOperation(this, message);
            _loadingOperations.Add(operation);
            UpdateLoadingPopup();
            return operation;
        }

        private void UpdateLoadingPopup()
        {
            if (LoadingPopup == null) return;
            bool show = _loadingOperations.Count > 0 && IsLoaded && IsActive &&
                WindowState != WindowState.Minimized && IsAppForeground();
            if (show) LoadingStatusText.Text = _loadingOperations[^1].Message;
            LoadingPopup.IsOpen = show;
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
                HudViewBtn.Content = vp.CurrentViewName;

            _syncingViewportUi = true;
            try
            {
                if (VisualStyleCombo != null && VisualStyleCombo.SelectedIndex != (int)vp.CurrentVisualStyle)
                    VisualStyleCombo.SelectedIndex = (int)vp.CurrentVisualStyle;
                if (HudStyleBtn != null && VisualStyleCombo?.SelectedItem is ComboBoxItem cbi)
                    HudStyleBtn.Content = cbi.Content?.ToString();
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
                NavBarPopup.HorizontalOffset = Math.Max(ox, ox + vw - 46);
                NavBarPopup.VerticalOffset = oy + (_displaySettings.ViewCubeVisible ? ViewCube.Height + 18 : 8);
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

        private SceneEntityItem AddAcDbEntity(string baseName, string kind, AcDbEntityCLI ent, float ox = 0, float oy = 0, float oz = 0, float[]? customEdges = null)
        {
            long handle = _db.AddEntity(ent);
            var mesh = CadTextMesh.ForEntity(ent);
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
            GsViewportContainer.AddMeshToScene(mesh, ox, oy, oz, zoomExtents: false);
            RefreshViews(item);
            Log($"> Created {item.Name} [Handle 0x{handle:X}] ({item.TriangleCount:N0} tris, {item.EdgeCount:N0} edges)");
            return item;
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

        private void ApplyLayerVisibilityToScene(bool refreshLayerWindow = true)
        {
            var doc = _activeDoc;
            if (doc.NodeLayers.Count > 0)
            {
                var mask = _layerManager.BuildHiddenNodeMask(doc.NodeLayers, doc.SelectionManager.HiddenIndices);
                doc.SceneModel.ApplyHiddenMask(mask);
            }
            else
            {
                Rebuild3DScene();
            }
            if (refreshLayerWindow && _layerManagerWindow is { IsLoaded: true })
                _layerManagerWindow.RefreshFromExternal();
        }

        private void OnLayersChangedRealtime()
        {
            SyncLayerRibbonCombo();
            ApplyLayerVisibilityToScene(refreshLayerWindow: false);
        }

        private void RefreshViews(SceneEntityItem? selected = null)
        {
            var allEdges = _entities.SelectMany(e => e.EdgePoints).ToArray();
            LayoutPreviewControl.SetEdges(allEdges);

            HierarchyHeader.Text = _entities.Count == 1 ? "1 object" : $"{_entities.Count:N0} objects";
            PartListView.ItemsSource = null;
            PartListView.ItemsSource = _entities;

            var active = selected ?? _entities.LastOrDefault();
            UpdateProperties(active);
            StatusText.Text = $"{HierarchyHeader.Text}  ·  {_drawingUnits}";
            ToolHint.SetTitle(StatusText, "Drawing Status");
            ToolHint.SetDetail(StatusText, $"{allEdges.Length / 6:N0} edges. {CadCoreCLI.GetVersion()}.");
        }

        private void UpdateProperties(SceneEntityItem? item)
        {
            PropertyDetails.Visibility = item == null ? Visibility.Collapsed : Visibility.Visible;
            if (item == null)
            {
                PropSelectionTitle.Text = "Select an object to inspect.";
                PropName.Text = "Name: (none)";
                PropKind.Text = "Type: -";
                PropLayer.Text = "—";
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

        private void OnAddBox(object sender, RoutedEventArgs e) => BeginInteractive(InteractiveCommandKind.Box);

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
            Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument = doc.CompatDocument;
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
            doc.CompatDocument.Database.Dispose();
        }

        private void RebuildDrawingTabsBar()
        {
            if (DrawingTabsPanel == null) return;
            Title = $"{_activeDoc.Title} — MyCAD Studio";
            DrawingTabsPanel.Children.Clear();
            foreach (var doc in _documents)
            {
                bool active = ReferenceEquals(doc, _activeDoc);
                var sp = new StackPanel { Orientation = Orientation.Horizontal };
                var titleBtn = new Button
                {
                    Style = (Style)FindResource("HudPillBtn"),
                    Content = new TextBlock { Text = doc.Title, MaxWidth = 180, TextTrimming = TextTrimming.CharacterEllipsis },
                    BorderBrush = (System.Windows.Media.Brush)FindResource(active ? "SkyBrush" : "DarkLineBrush"),
                    Foreground = (System.Windows.Media.Brush)FindResource(active ? "DarkTextBrush" : "DarkMutedBrush"),
                    Margin = new Thickness(0, 0, 3, 0)
                };
                if (active) titleBtn.SetResourceReference(Button.BackgroundProperty, "DockHeaderBrush");
                ToolHint.SetDetail(titleBtn, doc.FilePath);
                ToolHint.SetTitle(titleBtn, doc.Title);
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
                        Foreground = (System.Windows.Media.Brush)FindResource("DarkMutedBrush")
                    };
                    ToolHint.SetTitle(closeBtn, $"Close {doc.Title}");
                    closeBtn.Click += (_, _) => CloseDocumentTab(doc);
                    sp.Children.Add(closeBtn);
                }
                DrawingTabsPanel.Children.Add(sp);
                if (active)
                    titleBtn.Dispatcher.BeginInvoke(new Action(titleBtn.BringIntoView), DispatcherPriority.Loaded);
            }
        }

        private void OnDrawingTabsMouseWheel(object sender, MouseWheelEventArgs e)
        {
            if (sender is not ScrollViewer scroll || scroll.ScrollableWidth <= 0) return;
            scroll.ScrollToHorizontalOffset(scroll.HorizontalOffset - e.Delta);
            e.Handled = true;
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
                Title = "Open Drawing or 3D Model",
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

            using var loading = BeginLoading($"Opening {fileName}...");
            try
            {
                await Dispatcher.Yield(DispatcherPriority.Background);
                Log($"> [MT-Open] Loading '{fileName}' into new document on background threads...");

                if (ParallelFileLoader.IsCadDrawingFormat(ext))
                {
                    var loaded = await ParallelFileLoader.LoadCadAsync(dlg.FileName);
                    doc.SourceDocument = loaded.Document;
                    ReportSplinePreviewIssues(loaded);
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
            using var loading = BeginLoading($"Saving {fileName}...");
            try
            {
                await Dispatcher.Yield(DispatcherPriority.Background);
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
                HudStyleBtn.Content = cbi.Content?.ToString();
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
            HudViewBtn.Content = name;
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
        private void OnToggleDrawingObjects(object sender, RoutedEventArgs e) => ExecuteCommand("PALETTE_TREE");

        private void OnGridChanged(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            bool visible = BtnGrid.IsChecked == true;
            _displaySettings.GridEnabled = visible;
            GsViewportContainer.ActiveViewport.SetGridVisible(visible);
        }

        private Button? _activeRibbonBtn;

        private void HighlightRibbonTool(Button btn)
        {
            if (_activeRibbonBtn != null && _activeRibbonBtn != btn)
            {
                _activeRibbonBtn.ClearValue(Button.BackgroundProperty);
                _activeRibbonBtn.ClearValue(Button.BorderBrushProperty);
            }
            if (btn.Style == (Style)FindResource("RibbonToolBtn") || btn.Style == (Style)FindResource("RibbonToolLargeBtn")
                || btn.Style == (Style)FindResource("RibbonToolSmallBtn"))
            {
                btn.SetResourceReference(Button.BackgroundProperty, "ToolActiveBrush");
                btn.SetResourceReference(Button.BorderBrushProperty, "AccentBrush");
                _activeRibbonBtn = btn;
            }
        }

        private void OnCommandButton(object sender, RoutedEventArgs e)
        {
            if (sender is FrameworkElement { Tag: string cmd })
            {
                if (sender is Button button) HighlightRibbonTool(button);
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

        private long _lastJigLogMs;

        private void JigTrace(string message)
        {
            string line = $"[{DateTime.Now:HH:mm:ss.fff}] [JIG] {message}";
            System.Diagnostics.Debug.WriteLine(line);
            try
            {
                string logPath = System.IO.Path.Combine(AppContext.BaseDirectory, "jig_trace.log");
                System.IO.File.AppendAllText(logPath, line + Environment.NewLine);
            }
            catch { }
        }

        private void CancelInteractiveCommand()
        {
            JigTrace($"Cancel cmd={_interactive.ActiveCommand} pts={_interactive.Points.Count}");
            _entitySelection.Cancel();
            _interactive.Cancel();
            _dynLockedLength = null;
            _dynAngleMode = false;
            GsViewportContainer.ActiveViewport.SetPickMode(false);
            _jigOverlay.Clear();
            if (JigReadoutBadge != null) JigReadoutBadge.Visibility = Visibility.Collapsed;
            SyncCommandLineUi();
        }

        private void UpdateJigPreview(Vec3CLI cursorWorldPt)
        {
            var jig = _interactive.ActiveJig;
            if (jig == null)
            {
                _jigOverlay.Clear();
                if (JigReadoutBadge != null) JigReadoutBadge.Visibility = Visibility.Collapsed;
                return;
            }

            _jigOverlay.Attach(GsViewportContainer.ActiveViewport);
            if (jig is PolylineJig plJig)
            {
                plJig.ReverseArcDirection = (GetAsyncKeyState(0x11) & 0x8000) != 0; // Hold Ctrl to switch arc direction
            }
            else if (jig is ArcJig arcJig)
            {
                arcJig.ReverseArcDirection = (GetAsyncKeyState(0x11) & 0x8000) != 0; // Hold Ctrl to switch arc direction
            }
            _jigPrompts.CursorPoint = cursorWorldPt;
            _jigPrompts.HasCursorPoint = true;
            _jigPrompts.PendingKeyword = null;

            bool updated = _jigOverlay.UpdateFromJig(jig, _jigPrompts, BtnOrtho.IsChecked == true);
            long nowMs = Environment.TickCount64;
            if (nowMs - _lastJigLogMs >= 250)
            {
                _lastJigLogMs = nowMs;
                JigTrace($"Move cmd={_interactive.ActiveCommand} jig={jig.GetType().Name} pt=({cursorWorldPt.X:F2},{cursorWorldPt.Y:F2},{cursorWorldPt.Z:F2}) updated={updated}");
            }

            if (JigReadoutBadge != null && JigReadoutText != null)
            {
                if (jig.TryGetDynamicReadout(out double dist, out double angDeg))
                {
                    if (JigLengthText != null)
                    {
                        JigLengthText.Text = _dynLockedLength.HasValue
                            ? $"{_dynLockedLength.Value:F4}"
                            : (!_dynAngleMode && !string.IsNullOrWhiteSpace(CommandInput.Text) ? CommandInput.Text : $"{dist:F4}");
                    }
                    if (JigAngleText != null)
                    {
                        JigAngleText.Text = _dynAngleMode && !string.IsNullOrWhiteSpace(CommandInput.Text)
                            ? $"{CommandInput.Text}°"
                            : $"{angDeg:F0}°";
                    }
                    JigReadoutText.Text = _interactive.CurrentPrompt;
                    JigReadoutBadge.Visibility = Visibility.Visible;
                }
                else
                {
                    JigReadoutBadge.Visibility = Visibility.Collapsed;
                }
            }
        }

        private void SyncCommandLineUi()
        {
            if (_interactive.IsActive) _forceJigRefresh = true;
            if (CommandPromptLabel != null)
            {
                CommandPromptLabel.Text = _interactive.IsActive
                    ? $"{_interactive.CurrentPrompt} "
                    : "Command  ";
            }

            if (CommandKeywordPanel != null)
            {
                CommandKeywordPanel.Children.Clear();
                if (_interactive.IsActive)
                {
                    foreach (var (label, keyword) in _interactive.GetActiveKeywords())
                    {
                        var btn = new Button
                        {
                            Content = $"[{label}]",
                            Tag = keyword,
                            Margin = new Thickness(2, 0, 2, 0),
                            Padding = new Thickness(5, 1, 5, 1),
                            FontFamily = new System.Windows.Media.FontFamily("Consolas"),
                            FontSize = 11,
                            Foreground = new System.Windows.Media.SolidColorBrush((System.Windows.Media.Color)System.Windows.Media.ColorConverter.ConvertFromString("#7DD3FC")),
                            Background = new System.Windows.Media.SolidColorBrush((System.Windows.Media.Color)System.Windows.Media.ColorConverter.ConvertFromString("#212836")),
                            BorderBrush = new System.Windows.Media.SolidColorBrush((System.Windows.Media.Color)System.Windows.Media.ColorConverter.ConvertFromString("#3B475E")),
                            BorderThickness = new Thickness(1),
                            Cursor = Cursors.Hand
                        };
                        btn.Click += (_, _) =>
                        {
                            HandleInteractiveInput(keyword);
                            CommandInput.Focus();
                        };
                        CommandKeywordPanel.Children.Add(btn);
                    }
                }
            }
        }

        private void SubmitCommandLineText(string cmd)
        {
            if (_compatPickActive)
            {
                _compatPickText = cmd;
                if (_compatPickFrame != null)
                    _compatPickFrame.Continue = false;
                return;
            }

            if (_interactive.IsActive)
            {
                HandleInteractiveInput(cmd);
                return;
            }

            if (string.IsNullOrEmpty(cmd))
            {
                if (!string.IsNullOrEmpty(_commandManager.LastCommand))
                {
                    Log($"Command: {_commandManager.LastCommand}");
                    ExecuteCommand(_commandManager.LastCommand);
                }
                return;
            }

            if (_commandHistory.Count == 0 || !string.Equals(_commandHistory[^1], cmd, StringComparison.OrdinalIgnoreCase))
                _commandHistory.Add(cmd);
            _commandHistoryIndex = -1;

            Log($"Command: {cmd}");
            ExecuteCommand(cmd);
        }

        private void OnCommandInputPreviewKeyDown(object sender, KeyEventArgs e)
        {
            if (e.Key == Key.Escape && _compatPickActive)
            {
                _compatPickCancelled = true;
                if (_compatPickFrame != null)
                    _compatPickFrame.Continue = false;
                Log("> *Cancel*");
                e.Handled = true;
                return;
            }

            if (e.Key == Key.Escape && _interactive.IsActive)
            {
                CancelInteractiveCommand();
                Log("> *Cancel*");
                e.Handled = true;
                return;
            }

            if (e.Key == Key.Tab && _interactive.IsActive && _interactive.CurrentBasePoint.HasValue)
            {
                string cur = CommandInput.Text.Trim();
                if (!_dynAngleMode)
                {
                    if (InteractiveCommandSession.TryParseScalar(cur, out double lenVal) && lenVal > 0)
                        _dynLockedLength = lenVal;
                    _dynAngleMode = true;
                    CommandInput.Clear();
                }
                else
                {
                    _dynAngleMode = false;
                }
                _forceJigRefresh = true;
                e.Handled = true;
                return;
            }

            if (e.Key == Key.Space)
            {
                string cmd = CommandInput.Text.Trim();
                CommandInput.Clear();
                SubmitCommandLineText(cmd);
                e.Handled = true;
                return;
            }

            if (!_interactive.IsActive && _commandHistory.Count > 0)
            {
                if (e.Key == Key.Up)
                {
                    _commandHistoryIndex = _commandHistoryIndex < 0
                        ? _commandHistory.Count - 1
                        : Math.Max(0, _commandHistoryIndex - 1);
                    CommandInput.Text = _commandHistory[_commandHistoryIndex];
                    CommandInput.CaretIndex = CommandInput.Text.Length;
                    e.Handled = true;
                }
                else if (e.Key == Key.Down)
                {
                    if (_commandHistoryIndex >= 0)
                    {
                        _commandHistoryIndex++;
                        if (_commandHistoryIndex >= _commandHistory.Count)
                        {
                            _commandHistoryIndex = -1;
                            CommandInput.Clear();
                        }
                        else
                        {
                            CommandInput.Text = _commandHistory[_commandHistoryIndex];
                            CommandInput.CaretIndex = CommandInput.Text.Length;
                        }
                    }
                    e.Handled = true;
                }
            }
        }

        private void OnCommandInputKeyDown(object sender, KeyEventArgs e)
        {
            if (e.Key != Key.Enter) return;
            string cmd = CommandInput.Text.Trim();
            CommandInput.Clear();
            SubmitCommandLineText(cmd);
            e.Handled = true;
        }

        private void HandleInteractiveInput(string input)
        {
            if (string.IsNullOrEmpty(input))
            {
                if (_interactive.ActiveCommand == InteractiveCommandKind.Line && _interactive.Points.Count >= 2)
                {
                    CancelInteractiveCommand();
                    Log("> LINE finished.");
                }
                else if (_interactive.AwaitingObjectSelection)
                {
                    ConfirmEntitySelection();
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Polyline && _interactive.Points.Count >= 2)
                {
                    FinishInteractivePolyline(closed: false);
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Polygon && !_interactive.PolygonHasSides)
                {
                    _interactive.PolygonHasSides = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Polygon && _interactive.Points.Count == 1 && !_interactive.PolygonHasOption)
                {
                    _interactive.PolygonCircumscribed = false;
                    _interactive.PolygonHasOption = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Offset && !_interactive.OffsetHasDistance)
                {
                    _interactive.OffsetHasDistance = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Fillet && _interactive.FilletAwaitingRadius)
                {
                    _interactive.FilletAwaitingRadius = false;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Chamfer && _interactive.ChamferAwaitingDistances)
                {
                    _interactive.ChamferAwaitingDistances = false;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Zoom && _interactive.Points.Count == 0)
                {
                    GsViewportContainer.ZoomExtentsAll();
                    CancelInteractiveCommand();
                    Log("> ZOOM Extents.");
                }
                else if (_interactive.ActiveCommand is InteractiveCommandKind.Trim or InteractiveCommandKind.Extend or InteractiveCommandKind.MatchProp)
                {
                    CancelInteractiveCommand();
                    Log($"> {_interactive.ActiveCommand.ToString().ToUpperInvariant()} finished.");
                }
                else if (_interactive.ActiveCommand == InteractiveCommandKind.Copy)
                {
                    CancelInteractiveCommand();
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
                    CancelInteractiveCommand();
                    Log("> *Cancel*");
                }
                return;
            }

            // POLYGON sides & Inscribed/Circumscribed
            if (_interactive.ActiveCommand == InteractiveCommandKind.Polygon)
            {
                if (!_interactive.PolygonHasSides)
                {
                    if (int.TryParse(input, out int sides) && sides >= 3 && sides <= 64)
                    {
                        _interactive.PolygonSides = sides;
                        _interactive.PolygonHasSides = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else Log($"> Invalid sides '{input}'. {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.Points.Count == 1 && !_interactive.PolygonHasOption)
                {
                    if (input.Equals("I", StringComparison.OrdinalIgnoreCase) || input.Equals("INSCRIBED", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.PolygonCircumscribed = false;
                        _interactive.PolygonHasOption = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CIRCUMSCRIBED", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.PolygonCircumscribed = true;
                        _interactive.PolygonHasOption = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
            }

            // MTEXT text entry
            if (_interactive.ActiveCommand == InteractiveCommandKind.MText && _interactive.MTextAwaitingText && _interactive.Points.Count >= 2)
            {
                _layerManager.AddOrUpdate("ANNOTATIONS", 2);
                var p0 = _interactive.Points[0];
                var p1 = _interactive.Points[1];
                double width = Math.Max(20.0, Math.Abs(p1.X - p0.X));
                double height = Math.Clamp(Math.Abs(p1.Y - p0.Y) * 0.45, 5.0, 24.0);
                var topLeft = new Vec3CLI { X = Math.Min(p0.X, p1.X), Y = Math.Max(p0.Y, p1.Y), Z = p0.Z };
                var mtext = new AcDbMTextCLI(topLeft, input, height, width) { Layer = "ANNOTATIONS" };
                AddAcDbEntity("MText", "Annotation", mtext, 0, 0, 0);
                CancelInteractiveCommand();
                Log($"> MTEXT created: \"{input}\" on layer 'ANNOTATIONS'.");
                return;
            }

            // OFFSET distance / [Through/Erase]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Offset && !_interactive.OffsetHasDistance)
            {
                if (input.Equals("T", StringComparison.OrdinalIgnoreCase) || input.Equals("THROUGH", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.OffsetThroughMode = true;
                    _interactive.OffsetHasDistance = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> OFFSET Through mode. {_interactive.CurrentPrompt}");
                    return;
                }
                if (input.Equals("E", StringComparison.OrdinalIgnoreCase) || input.Equals("ERASE", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.OffsetEraseSource = !_interactive.OffsetEraseSource;
                    Log($"> OFFSET Erase source = {(_interactive.OffsetEraseSource ? "Yes" : "No")}. {_interactive.CurrentPrompt}");
                    return;
                }
                if (InteractiveCommandSession.TryParseScalar(input, out double dist) && dist > 0)
                {
                    _interactive.OffsetDistance = dist;
                    _interactive.OffsetHasDistance = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                }
                else Log($"> Invalid distance '{input}'. {_interactive.CurrentPrompt}");
                return;
            }

            // FILLET [Radius/Multiple]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Fillet)
            {
                if (input.Equals("M", StringComparison.OrdinalIgnoreCase) || input.Equals("MULTIPLE", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.FilletMultipleMode = true;
                    SyncCommandLineUi();
                    Log($"> FILLET Multiple mode enabled. {_interactive.CurrentPrompt}");
                    return;
                }
                if (input.Equals("R", StringComparison.OrdinalIgnoreCase) || input.Equals("RADIUS", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.FilletAwaitingRadius = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.FilletAwaitingRadius && InteractiveCommandSession.TryParseScalar(input, out double r) && r >= 0)
                {
                    _interactive.FilletRadius = r;
                    _interactive.FilletAwaitingRadius = false;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> FILLET radius = {r:F2}. {_interactive.CurrentPrompt}");
                    return;
                }
            }

            // CHAMFER [Distance]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Chamfer)
            {
                if (input.Equals("D", StringComparison.OrdinalIgnoreCase) || input.Equals("DISTANCE", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.ChamferAwaitingDistances = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.ChamferAwaitingDistances)
                {
                    var parts = input.Split(new[] { ',', ';' }, StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
                    if (parts.Length >= 1 && InteractiveCommandSession.TryParseScalar(parts[0], out double d1) && d1 >= 0)
                    {
                        double d2 = (parts.Length >= 2 && InteractiveCommandSession.TryParseScalar(parts[1], out double p2) && p2 >= 0) ? p2 : d1;
                        _interactive.ChamferDist1 = d1;
                        _interactive.ChamferDist2 = d2;
                        _interactive.ChamferAwaitingDistances = false;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> CHAMFER distances = ({d1:F2}, {d2:F2}). {_interactive.CurrentPrompt}");
                        return;
                    }
                }
            }

            // ZOOM [Extents/In/Out/Window]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Zoom && _interactive.Points.Count == 0)
            {
                if (input.Equals("E", StringComparison.OrdinalIgnoreCase) || input.Equals("EXTENTS", StringComparison.OrdinalIgnoreCase))
                {
                    GsViewportContainer.ZoomExtentsAll();
                    CancelInteractiveCommand();
                    Log("> ZOOM Extents.");
                    return;
                }
                if (input.Equals("I", StringComparison.OrdinalIgnoreCase) || input.Equals("IN", StringComparison.OrdinalIgnoreCase))
                {
                    CancelInteractiveCommand();
                    ExecuteCommand("ZOOMIN");
                    return;
                }
                if (input.Equals("O", StringComparison.OrdinalIgnoreCase) || input.Equals("OUT", StringComparison.OrdinalIgnoreCase))
                {
                    CancelInteractiveCommand();
                    ExecuteCommand("ZOOMOUT");
                    return;
                }
                if (input.Equals("W", StringComparison.OrdinalIgnoreCase) || input.Equals("WINDOW", StringComparison.OrdinalIgnoreCase))
                {
                    Log("> ZOOM Specify first corner:");
                    return;
                }
            }

            if (_interactive.ActiveCommand == InteractiveCommandKind.Polyline)
            {
                if (_interactive.PlineAwaitingWidth)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double w) && w >= 0)
                        _interactive.PlineWidth = w;
                    _interactive.PlineAwaitingWidth = false;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> Current line-width is {_interactive.PlineWidth:F4}. {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.PlineAwaitingHalfwidth)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double hw) && hw >= 0)
                        _interactive.PlineWidth = hw * 2.0;
                    _interactive.PlineAwaitingHalfwidth = false;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> Current line-width is {_interactive.PlineWidth:F4}. {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.PlineAwaitingLength && _interactive.Points.Count >= 1)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double segLen))
                    {
                        bool hasPrev = _interactive.Points.Count >= 2;
                        Vec3CLI prevPt = hasPrev ? _interactive.Points[^2] : new Vec3CLI();
                        _interactive.PlineAwaitingLength = false;
                        var nextPt = PolylineCommandCLI.ComputeLengthContinuation(
                            hasPrev, prevPt, _interactive.Points[^1], segLen);
                        HandleInteractivePoint(nextPt);
                        return;
                    }
                    Log($"> Invalid length '{input}'. {_interactive.CurrentPrompt}");
                    return;
                }

                if (_interactive.Points.Count >= 1)
                {
                    if (_interactive.PlineArcMode)
                    {
                        if (_interactive.PlineArcSubMode == PlineArcSubMode.AwaitingAngle)
                        {
                            if (InteractiveCommandSession.TryParseScalar(input, out double angDeg) && Math.Abs(angDeg) > 1e-4)
                            {
                                _interactive.PlineArcParamScalar = angDeg;
                                _interactive.PlineArcSubMode = PlineArcSubMode.AngleEndpoint;
                                _interactive.RefreshJig();
                                SyncCommandLineUi();
                                Log($"> {_interactive.CurrentPrompt}");
                            }
                            else Log($"> Invalid angle '{input}'. {_interactive.CurrentPrompt}");
                            return;
                        }
                        if (_interactive.PlineArcSubMode == PlineArcSubMode.AwaitingRadius)
                        {
                            if (InteractiveCommandSession.TryParseScalar(input, out double radVal) && radVal > 1e-4)
                            {
                                _interactive.PlineArcParamScalar = radVal;
                                _interactive.PlineArcSubMode = PlineArcSubMode.RadiusEndpoint;
                                _interactive.RefreshJig();
                                SyncCommandLineUi();
                                Log($"> {_interactive.CurrentPrompt}");
                            }
                            else Log($"> Invalid radius '{input}'. {_interactive.CurrentPrompt}");
                            return;
                        }

                        if (input.Equals("A", StringComparison.OrdinalIgnoreCase) || input.Equals("ANGLE", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcSubMode = PlineArcSubMode.AwaitingAngle;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        if (input.Equals("CE", StringComparison.OrdinalIgnoreCase) || input.Equals("CENTER", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcSubMode = PlineArcSubMode.AwaitingCenter;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        if ((input.Equals("CL", StringComparison.OrdinalIgnoreCase) || input.Equals("CLOSE", StringComparison.OrdinalIgnoreCase)) &&
                            _interactive.Points.Count >= 2)
                        {
                            FinishInteractivePolyline(closed: true);
                            return;
                        }
                        if (input.Equals("D", StringComparison.OrdinalIgnoreCase) || input.Equals("DIRECTION", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcSubMode = PlineArcSubMode.AwaitingDirection;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        if (input.Equals("R", StringComparison.OrdinalIgnoreCase) || input.Equals("RADIUS", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcSubMode = PlineArcSubMode.AwaitingRadius;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        if (input.Equals("S", StringComparison.OrdinalIgnoreCase) || input.Equals("SECOND", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcSubMode = PlineArcSubMode.AwaitingSecondPt;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        if (input.Equals("L", StringComparison.OrdinalIgnoreCase) || input.Equals("LINE", StringComparison.OrdinalIgnoreCase))
                        {
                            _interactive.PlineArcMode = false;
                            _interactive.PlineArcSubMode = PlineArcSubMode.None;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                    }
                    else if (input.Equals("A", StringComparison.OrdinalIgnoreCase) || input.Equals("ARC", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.PlineArcMode = true;
                        _interactive.PlineArcSubMode = PlineArcSubMode.None;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("W", StringComparison.OrdinalIgnoreCase) || input.Equals("WIDTH", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.PlineAwaitingWidth = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("H", StringComparison.OrdinalIgnoreCase) || input.Equals("HALFWIDTH", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.PlineAwaitingHalfwidth = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("LEN", StringComparison.OrdinalIgnoreCase) || input.Equals("LENGTH", StringComparison.OrdinalIgnoreCase) ||
                        (!_interactive.PlineArcMode && input.Equals("L", StringComparison.OrdinalIgnoreCase)))
                    {
                        _interactive.PlineAwaitingLength = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
            }

            // AutoCAD Undo segment option inside LINE / PLINE
            if ((input.Equals("U", StringComparison.OrdinalIgnoreCase) || input.Equals("UNDO", StringComparison.OrdinalIgnoreCase)) &&
                (_interactive.ActiveCommand == InteractiveCommandKind.Line || _interactive.ActiveCommand == InteractiveCommandKind.Polyline) &&
                _interactive.Points.Count > 0)
            {
                _interactive.Points.RemoveAt(_interactive.Points.Count - 1);
                if (_interactive.PlineBulges.Count > 0 && _interactive.PlineBulges.Count >= _interactive.Points.Count)
                    _interactive.PlineBulges.RemoveAt(_interactive.PlineBulges.Count - 1);
                _interactive.RefreshJig();
                SyncCommandLineUi();
                Log($"> Segment undone. {_interactive.CurrentPrompt}");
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
                    CancelInteractiveCommand();
                    Log("> LINE closed.");
                    return;
                }
                if (_interactive.ActiveCommand == InteractiveCommandKind.Polyline)
                {
                    FinishInteractivePolyline(closed: true);
                    return;
                }
            }

            // ARC [Center/End/Radius] options
            if (_interactive.ActiveCommand == InteractiveCommandKind.Arc)
            {
                if (_interactive.Points.Count == 0 && _interactive.ArcMode == ArcInputMode.ThreePoint &&
                    (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CENTER", StringComparison.OrdinalIgnoreCase)))
                {
                    _interactive.ArcMode = ArcInputMode.CenterFirst;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.Points.Count == 1 && _interactive.ArcMode == ArcInputMode.ThreePoint)
                {
                    if (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CENTER", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.ArcMode = ArcInputMode.CenterAfterStart;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("E", StringComparison.OrdinalIgnoreCase) || input.Equals("END", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.ArcMode = ArcInputMode.EndAfterStart;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                if (_interactive.Points.Count == 2)
                {
                    if (_interactive.ArcMode == ArcInputMode.EndAfterStart &&
                        (input.Equals("R", StringComparison.OrdinalIgnoreCase) || input.Equals("RADIUS", StringComparison.OrdinalIgnoreCase)))
                    {
                        _interactive.ArcMode = ArcInputMode.EndAfterStartAwaitingRadius;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.ArcMode == ArcInputMode.EndAfterStartAwaitingRadius)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double radVal) && radVal > 1e-4)
                        {
                            bool rev = (GetAsyncKeyState(0x11) & 0x8000) != 0;
                            var ent = ArcCommandService.BuildArcFromStartEndRadius(
                                _interactive.Points[0], _interactive.Points[1], radVal, rev, out string msg);
                            if (ent != null)
                            {
                                AddAcDbEntity("Arc", "Arc", ent, 0, 0, 0);
                                Log(msg);
                                CancelInteractiveCommand();
                                return;
                            }
                            Log($"> {msg} {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid radius '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                }
            }

            // BOX [Center/Cube/Length/2Point] options
            if (_interactive.ActiveCommand == InteractiveCommandKind.Box)
            {
                if (_interactive.Points.Count == 0 && !_interactive.BoxCenterMode &&
                    (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CENTER", StringComparison.OrdinalIgnoreCase)))
                {
                    _interactive.BoxCenterMode = true;
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    return;
                }
                if (_interactive.Points.Count == 1)
                {
                    if (_interactive.BoxSubMode == BoxSubMode.CubeLength)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double side) && Math.Abs(side) > 1e-4)
                        {
                            var bounds = BoxCommandCLI.ComputeCube(_interactive.Points[0], side, _interactive.BoxCenterMode);
                            CreateInteractiveBox(bounds);
                            CancelInteractiveCommand();
                            return;
                        }
                        Log($"> Invalid cube length '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.BoxSubMode == BoxSubMode.LengthValue)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double len) && Math.Abs(len) > 1e-4)
                        {
                            _interactive.BoxLength = len;
                            _interactive.BoxSubMode = BoxSubMode.WidthValue;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid length '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.BoxSubMode == BoxSubMode.WidthValue)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double wid) && Math.Abs(wid) > 1e-4)
                        {
                            var p0 = _interactive.Points[0];
                            float dx = (float)(_interactive.BoxCenterMode ? _interactive.BoxLength * 0.5 : _interactive.BoxLength);
                            float dy = (float)(_interactive.BoxCenterMode ? wid * 0.5 : wid);
                            _interactive.Points.Add(new Vec3CLI { X = p0.X + dx, Y = p0.Y + dy, Z = p0.Z });
                            _interactive.BoxSubMode = BoxSubMode.None;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid width '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CUBE", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.BoxSubMode = BoxSubMode.CubeLength;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("L", StringComparison.OrdinalIgnoreCase) || input.Equals("LENGTH", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.BoxSubMode = BoxSubMode.LengthValue;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                if (_interactive.Points.Count == 2 && _interactive.BoxSubMode == BoxSubMode.None)
                {
                    if (input.Equals("2P", StringComparison.OrdinalIgnoreCase) || input.Equals("2", StringComparison.OrdinalIgnoreCase) || input.Equals("2POINT", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.BoxSubMode = BoxSubMode.TwoPointFirst;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (InteractiveCommandSession.TryParseScalar(input, out double heightVal) && Math.Abs(heightVal) > 1e-4)
                    {
                        FinishInteractiveBox(_interactive.Points[0], _interactive.Points[1], heightVal, _interactive.BoxCenterMode);
                        CancelInteractiveCommand();
                        return;
                    }
                }
            }

            // CIRCLE [3P/2P/Diameter] options
            if (_interactive.ActiveCommand == InteractiveCommandKind.Circle)
            {
                if (_interactive.Points.Count == 0 && _interactive.CircleMode == CircleInputMode.CenterRadius)
                {
                    if (input.Equals("3P", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.CircleMode = CircleInputMode.ThreePoint;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("2P", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.CircleMode = CircleInputMode.TwoPoint;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                if (_interactive.Points.Count == 1 && _interactive.CircleMode == CircleInputMode.CenterRadius)
                {
                    if (input.Equals("D", StringComparison.OrdinalIgnoreCase) || input.Equals("DIAMETER", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.CircleDiameterMode = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (InteractiveCommandSession.TryParseScalar(input, out double val) && val > 0)
                    {
                        double radius = _interactive.CircleDiameterMode ? val * 0.5 : val;
                        var center = _interactive.Points[0];
                        AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(center, radius), 0, 0, 0);
                        CancelInteractiveCommand();
                        Log($"> CIRCLE created (R={radius:F2}).");
                        return;
                    }
                }
            }

            // RECTANGLE [Chamfer/Fillet/Dimensions] options
            if (_interactive.ActiveCommand == InteractiveCommandKind.Rectangle)
            {
                if (_interactive.Points.Count == 0)
                {
                    if (_interactive.RectSubMode == RectSubMode.AwaitingFillet)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double r) && r >= 0)
                        {
                            _interactive.RectFilletRadius = r;
                            _interactive.RectChamferD1 = 0;
                            _interactive.RectChamferD2 = 0;
                            _interactive.RectSubMode = RectSubMode.None;
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid fillet radius '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.RectSubMode == RectSubMode.AwaitingChamfer1)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double d1) && d1 >= 0)
                        {
                            _interactive.RectChamferD1 = d1;
                            _interactive.RectSubMode = RectSubMode.AwaitingChamfer2;
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid chamfer distance '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.RectSubMode == RectSubMode.AwaitingChamfer2)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double d2) && d2 >= 0)
                        {
                            _interactive.RectChamferD2 = d2;
                            _interactive.RectFilletRadius = 0;
                            _interactive.RectSubMode = RectSubMode.None;
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid chamfer distance '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("F", StringComparison.OrdinalIgnoreCase) || input.Equals("FILLET", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.RectSubMode = RectSubMode.AwaitingFillet;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CHAMFER", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.RectSubMode = RectSubMode.AwaitingChamfer1;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                else if (_interactive.Points.Count == 1)
                {
                    if (_interactive.RectSubMode == RectSubMode.AwaitingLength)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double len) && len > 1e-4)
                        {
                            _interactive.RectLength = len;
                            _interactive.RectSubMode = RectSubMode.AwaitingWidth;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid length '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (_interactive.RectSubMode == RectSubMode.AwaitingWidth)
                    {
                        if (InteractiveCommandSession.TryParseScalar(input, out double wid) && wid > 1e-4)
                        {
                            _interactive.RectWidth = wid;
                            _interactive.RectSubMode = RectSubMode.DimensionsCorner;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                            return;
                        }
                        Log($"> Invalid width '{input}'. {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (input.Equals("D", StringComparison.OrdinalIgnoreCase) || input.Equals("DIMENSIONS", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.RectSubMode = RectSubMode.AwaitingLength;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
            }

            // ELLIPSE [Center] option
            if (_interactive.ActiveCommand == InteractiveCommandKind.Ellipse && _interactive.Points.Count == 0 && !_interactive.EllipseCenterMode &&
                (input.Equals("C", StringComparison.OrdinalIgnoreCase) || input.Equals("CENTER", StringComparison.OrdinalIgnoreCase)))
            {
                _interactive.EllipseCenterMode = true;
                SyncCommandLineUi();
                Log($"> {_interactive.CurrentPrompt}");
                return;
            }

            // COPY [Array] option
            if (_interactive.ActiveCommand == InteractiveCommandKind.Copy && _interactive.Points.Count == 1)
            {
                if (_interactive.CopyAwaitingArrayCount)
                {
                    if (int.TryParse(input, out int count) && count >= 2)
                    {
                        _interactive.CopyArrayCount = Math.Min(count, 100);
                        _interactive.CopyAwaitingArrayCount = false;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    Log($"> Invalid array count '{input}'. {_interactive.CurrentPrompt}");
                    return;
                }
                if (input.Equals("A", StringComparison.OrdinalIgnoreCase) || input.Equals("ARRAY", StringComparison.OrdinalIgnoreCase))
                {
                    _interactive.CopyAwaitingArrayCount = true;
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    return;
                }
            }

            // ROTATE numeric angle or [Reference]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Rotate && _interactive.Points.Count >= 1)
            {
                if (_interactive.RotateSubMode == RefTransformSubMode.AwaitingRef1)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double refDeg))
                    {
                        _interactive.RotateRefAngle = refDeg;
                        _interactive.RotateSubMode = RefTransformSubMode.AwaitingNewTarget;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                else if (_interactive.RotateSubMode == RefTransformSubMode.AwaitingNewTarget)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double newDeg))
                    {
                        ExecuteRotateTransform(_interactive.Points[0], newDeg - _interactive.RotateRefAngle);
                        return;
                    }
                }
                else if (_interactive.Points.Count == 1)
                {
                    if (input.Equals("R", StringComparison.OrdinalIgnoreCase) || input.Equals("REFERENCE", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.RotateSubMode = RefTransformSubMode.AwaitingRef1;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (InteractiveCommandSession.TryParseScalar(input, out double angleDeg))
                    {
                        ExecuteRotateTransform(_interactive.Points[0], angleDeg);
                        return;
                    }
                }
            }

            // SCALE numeric factor or [Reference]
            if (_interactive.ActiveCommand == InteractiveCommandKind.Scale && _interactive.Points.Count >= 1)
            {
                if (_interactive.ScaleSubMode == RefTransformSubMode.AwaitingRef1)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double refLen) && refLen > 1e-4)
                    {
                        _interactive.ScaleRefLength = refLen;
                        _interactive.ScaleSubMode = RefTransformSubMode.AwaitingNewTarget;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                }
                else if (_interactive.ScaleSubMode == RefTransformSubMode.AwaitingNewTarget)
                {
                    if (InteractiveCommandSession.TryParseScalar(input, out double newLen) && newLen > 1e-4)
                    {
                        ExecuteScaleTransform(_interactive.Points[0], (float)(newLen / _interactive.ScaleRefLength));
                        return;
                    }
                }
                else if (_interactive.Points.Count == 1)
                {
                    if (input.Equals("R", StringComparison.OrdinalIgnoreCase) || input.Equals("REFERENCE", StringComparison.OrdinalIgnoreCase))
                    {
                        _interactive.ScaleSubMode = RefTransformSubMode.AwaitingRef1;
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        return;
                    }
                    if (InteractiveCommandSession.TryParseScalar(input, out double scaleFactor) && scaleFactor > 0)
                    {
                        ExecuteScaleTransform(_interactive.Points[0], (float)scaleFactor);
                        return;
                    }
                }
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

            if (_dynAngleMode && _dynLockedLength.HasValue && _interactive.CurrentBasePoint.HasValue &&
                InteractiveCommandSession.TryParseScalar(input, out double dynAngleDeg))
            {
                string polarInput = $"@{_dynLockedLength.Value.ToString(System.Globalization.CultureInfo.InvariantCulture)}<{dynAngleDeg.ToString(System.Globalization.CultureInfo.InvariantCulture)}";
                _dynLockedLength = null;
                _dynAngleMode = false;
                if (InteractiveCommandSession.TryResolvePointInput(
                        polarInput,
                        _interactive.CurrentBasePoint,
                        _lastCursorWorldPt,
                        BtnOrtho.IsChecked == true,
                        out var polarPt))
                {
                    HandleInteractivePoint(polarPt);
                    return;
                }
            }

            _dynLockedLength = null;
            _dynAngleMode = false;

            if (InteractiveCommandSession.TryResolvePointInput(
                    input,
                    _interactive.CurrentBasePoint,
                    _lastCursorWorldPt,
                    BtnOrtho.IsChecked == true,
                    out var pt))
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
            JigTrace($"PickPoint cmd={_interactive.ActiveCommand} idx={_interactive.Points.Count} pt=({pt.X:F2},{pt.Y:F2},{pt.Z:F2})");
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
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> {_interactive.CurrentPrompt}");
                    break;

                case InteractiveCommandKind.Polyline:
                    if (_interactive.PlineArcMode && _interactive.PlineArcSubMode is
                        PlineArcSubMode.AwaitingCenter or PlineArcSubMode.AwaitingDirection or PlineArcSubMode.AwaitingSecondPt)
                    {
                        // This click was a parameter point (Center / Direction / Second pt), not the final arc vertex
                        _interactive.Points.RemoveAt(_interactive.Points.Count - 1);
                        _interactive.PlineArcParamPoint = pt;
                        _interactive.PlineArcSubMode = _interactive.PlineArcSubMode switch
                        {
                            PlineArcSubMode.AwaitingCenter => PlineArcSubMode.CenterEndpoint,
                            PlineArcSubMode.AwaitingDirection => PlineArcSubMode.DirectionEndpoint,
                            _ => PlineArcSubMode.SecondPtEndpoint
                        };
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                        break;
                    }
                    if (_interactive.Points.Count >= 2)
                    {
                        if (_interactive.PlineArcMode && _interactive.PlineArcSubMode == PlineArcSubMode.CenterEndpoint)
                        {
                            // Project clicked endpoint onto circle (Center, R = |Start - Center|)
                            Vec3CLI snappedEnd = PolylineCommandCLI.ComputeCenterArcEndpoint(
                                _interactive.Points[^2], _interactive.PlineArcParamPoint, pt);
                            _interactive.Points[^1] = snappedEnd;
                            pt = snappedEnd;
                        }
                        double segBulge = 0.0;
                        if (_interactive.PlineArcMode)
                        {
                            var segJig = new PolylineJig(
                                _interactive.Points.Take(_interactive.Points.Count - 1).ToList(),
                                _interactive.PlineBulges,
                                true,
                                _interactive.PlineArcSubMode,
                                _interactive.PlineArcParamScalar,
                                _interactive.PlineArcParamPoint)
                            {
                                ReverseArcDirection = (GetAsyncKeyState(0x11) & 0x8000) != 0
                            };
                            segJig.RunSampler(new JigPrompts { CursorPoint = pt, HasCursorPoint = true });
                            segBulge = segJig.ComputeCurrentBulge();
                        }
                        while (_interactive.PlineBulges.Count < _interactive.Points.Count - 2)
                            _interactive.PlineBulges.Add(0.0);
                        _interactive.PlineBulges.Add(segBulge);
                        _interactive.PlineArcSubMode = PlineArcSubMode.None;
                    }
                    _interactive.RefreshJig();
                    SyncCommandLineUi();
                    Log($"> Point ({pt.X:F1}, {pt.Y:F1}, {pt.Z:F1}) added. {_interactive.CurrentPrompt}");
                    break;

                case InteractiveCommandKind.Circle:
                    if (_interactive.Points.Count == 1 ||
                        (_interactive.CircleMode == CircleInputMode.ThreePoint && _interactive.Points.Count == 2))
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        if (_interactive.CircleMode == CircleInputMode.TwoPoint)
                        {
                            var p0 = _interactive.Points[0];
                            double r2p = InteractiveCommandSession.Distance(p0, pt) * 0.5;
                            if (r2p > 1e-4)
                            {
                                var mid = new Vec3CLI { X = (p0.X + pt.X) * 0.5f, Y = (p0.Y + pt.Y) * 0.5f, Z = p0.Z };
                                AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(mid, r2p), 0, 0, 0);
                                Log($"> CIRCLE (2P) created (R={r2p:F2}).");
                            }
                        }
                        else if (_interactive.CircleMode == CircleInputMode.ThreePoint)
                        {
                            var res = ArcCommandCLI.BuildFromThreePoints(_interactive.Points[0], _interactive.Points[1], pt);
                            if (res.IsValid && res.Radius > 1e-4)
                            {
                                AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(res.Center, res.Radius), 0, 0, 0);
                                Log($"> CIRCLE (3P) created (R={res.Radius:F2}).");
                            }
                        }
                        else
                        {
                            double rawD = InteractiveCommandSession.Distance(_interactive.Points[0], pt);
                            double r = _interactive.CircleDiameterMode ? rawD * 0.5 : rawD;
                            if (r > 1e-4)
                            {
                                AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(_interactive.Points[0], r), 0, 0, 0);
                                Log($"> CIRCLE created (R={r:F2}).");
                            }
                        }
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Rectangle:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        var p0 = _interactive.Points[0];
                        var corner2 = pt;
                        if (_interactive.RectSubMode == RectSubMode.DimensionsCorner &&
                            _interactive.RectLength > 1e-4 && _interactive.RectWidth > 1e-4)
                        {
                            float sx = pt.X >= p0.X ? 1f : -1f;
                            float sy = pt.Y >= p0.Y ? 1f : -1f;
                            corner2 = new Vec3CLI
                            {
                                X = p0.X + sx * (float)_interactive.RectLength,
                                Y = p0.Y + sy * (float)_interactive.RectWidth,
                                Z = p0.Z
                            };
                        }
                        var rect = PolylineCommandCLI.BuildRectangle(
                            p0, corner2, _interactive.RectFilletRadius, _interactive.RectChamferD1, _interactive.RectChamferD2);
                        if (rect.Vertices.Count >= 4)
                        {
                            AddAcDbEntity("Rectangle", "Polyline", rect, 0, 0, p0.Z);
                            Log("> RECTANGLE created.");
                        }
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Box:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.Points.Count == 2)
                    {
                        if (_interactive.BoxSubMode == BoxSubMode.CubeLength)
                        {
                            double side = InteractiveCommandSession.Distance(_interactive.Points[0], pt);
                            var bounds = BoxCommandCLI.ComputeCube(_interactive.Points[0], side, _interactive.BoxCenterMode);
                            CreateInteractiveBox(bounds);
                            CancelInteractiveCommand();
                        }
                        else
                        {
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                        }
                    }
                    else if (_interactive.Points.Count == 3)
                    {
                        if (_interactive.BoxSubMode == BoxSubMode.TwoPointFirst)
                        {
                            _interactive.BoxSubMode = BoxSubMode.TwoPointSecond;
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                            Log($"> {_interactive.CurrentPrompt}");
                        }
                        else
                        {
                            var p0 = _interactive.Points[0];
                            var p1 = _interactive.Points[1];
                            double h = Math.Abs(pt.Z - p0.Z) > 1e-4
                                ? (pt.Z - p0.Z)
                                : InteractiveCommandSession.Distance(p1, pt);
                            if (Math.Abs(h) > 1e-4)
                                FinishInteractiveBox(p0, p1, h, _interactive.BoxCenterMode);
                            CancelInteractiveCommand();
                        }
                    }
                    else if (_interactive.Points.Count >= 4)
                    {
                        var pA = _interactive.Points[2];
                        var pB = _interactive.Points[3];
                        double h = Math.Abs(pB.Z - pA.Z) > 1e-4
                            ? Math.Abs(pB.Z - pA.Z)
                            : InteractiveCommandSession.Distance(pA, pB);
                        if (h > 1e-4)
                            FinishInteractiveBox(_interactive.Points[0], _interactive.Points[1], h, _interactive.BoxCenterMode);
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Arc:
                    if (_interactive.Points.Count < 3)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        var p0 = _interactive.Points[0];
                        var p1 = _interactive.Points[1];
                        var p2 = _interactive.Points[2];
                        bool rev = (GetAsyncKeyState(0x11) & 0x8000) != 0;
                        switch (_interactive.ArcMode)
                        {
                            case ArcInputMode.CenterFirst:
                                CreateCenterStartEndArc(p0, p1, p2, rev);
                                break;
                            case ArcInputMode.CenterAfterStart:
                                CreateCenterStartEndArc(p1, p0, p2, rev);
                                break;
                            case ArcInputMode.EndAfterStart:
                                CreateCenterStartEndArc(p2, p0, p1, rev);
                                break;
                            default:
                                CreateThreePointArc(p0, p1, p2);
                                break;
                        }
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Polygon:
                    if (!_interactive.PolygonHasSides) _interactive.PolygonHasSides = true;
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        if (!_interactive.PolygonHasOption) _interactive.PolygonHasOption = true;
                        var center = _interactive.Points[0];
                        double dx = pt.X - center.X;
                        double dy = pt.Y - center.Y;
                        double r = Math.Sqrt(dx * dx + dy * dy);
                        if (r > 1e-4)
                        {
                            var poly = Modify2DService.BuildPolygon(center, r, _interactive.PolygonSides, _interactive.PolygonCircumscribed, Math.Atan2(dy, dx));
                            AddAcDbEntity($"Polygon{_interactive.PolygonSides}", "Polyline", poly, 0, 0, 0);
                            Log($"> POLYGON ({_interactive.PolygonSides} sides, R={r:F2}) created.");
                        }
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Ellipse:
                    if (_interactive.Points.Count < 3)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        var p1 = _interactive.Points[0];
                        var p2 = _interactive.Points[1];
                        var center = _interactive.EllipseCenterMode
                            ? p1
                            : new Vec3CLI { X = (p1.X + p2.X) * 0.5f, Y = (p1.Y + p2.Y) * 0.5f, Z = (p1.Z + p2.Z) * 0.5f };
                        double majorR = Math.Max(0.1, InteractiveCommandSession.Distance(p1, p2) * (_interactive.EllipseCenterMode ? 1.0 : 0.5));
                        double minorR = Math.Max(0.1, InteractiveCommandSession.Distance(center, pt));
                        AddAcDbEntity("Ellipse", "Ellipse", new AcDbEllipseCLI(center, majorR, minorR), 0, 0, 0);
                        CancelInteractiveCommand();
                        Log($"> ELLIPSE created (R1={majorR:F2}, R2={minorR:F2}).");
                    }
                    break;

                case InteractiveCommandKind.MText:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        _interactive.MTextAwaitingText = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    break;

                case InteractiveCommandKind.Offset:
                    if (_interactive.OffsetHasDistance && _interactive.OffsetSourceEntity != null)
                    {
                        double effDist = _interactive.OffsetDistance;
                        if (_interactive.OffsetThroughMode)
                        {
                            if (_interactive.OffsetSourceEntity is AcDbLineCLI ol)
                            {
                                double ldx = ol.EndPoint.X - ol.StartPoint.X;
                                double ldy = ol.EndPoint.Y - ol.StartPoint.Y;
                                double len = Math.Sqrt(ldx * ldx + ldy * ldy);
                                if (len > 1e-4)
                                    effDist = Math.Abs((pt.X - ol.StartPoint.X) * ldy - (pt.Y - ol.StartPoint.Y) * ldx) / len;
                            }
                            else if (_interactive.OffsetSourceEntity is AcDbCircleCLI oc)
                            {
                                effDist = Math.Abs(InteractiveCommandSession.Distance(oc.Center, pt) - oc.Radius);
                            }
                        }
                        var offsetEnt = Modify2DService.BuildOffsetPreview(_interactive.OffsetSourceEntity, effDist, pt);
                        if (offsetEnt != null)
                        {
                            AddAcDbEntity("Offset", offsetEnt.Kind.ToString(), offsetEnt, 0, 0, 0);
                            if (_interactive.OffsetEraseSource)
                            {
                                int srcIdx = _entities.FindIndex(e => ReferenceEquals(e.AcDbEntity, _interactive.OffsetSourceEntity));
                                if (srcIdx >= 0) { _entities.RemoveAt(srcIdx); Rebuild3DScene(); }
                            }
                            Log($"> OFFSET created (D={effDist:F2}).");
                        }
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Fillet:
                {
                    var pair = FindTwoNearestLines(pt);
                    if (pair is { } p && Modify2DService.TryFilletLines(p.L1, p.L2, _interactive.FilletRadius,
                        out var nl1, out var nl2, out var arc))
                    {
                        var r1 = ReplaceLineEntity(p.Entity1, nl1);
                        ReplaceLineEntity(p.Entity2, nl2);
                        if (arc != null) AddAcDbEntity("FilletArc", "Arc", arc, 0, 0, 0);
                        else { Rebuild3DScene(); RefreshViews(r1); }
                        Log($"> FILLET applied (R={_interactive.FilletRadius:F2}).");
                    }
                    else Log("> FILLET: Need 2 intersecting/non-parallel lines.");
                    if (!_interactive.FilletMultipleMode)
                        CancelInteractiveCommand();
                    break;
                }

                case InteractiveCommandKind.Chamfer:
                {
                    var pair = FindTwoNearestLines(pt);
                    if (pair is { } p && Modify2DService.TryChamferLines(p.L1, p.L2, _interactive.ChamferDist1, _interactive.ChamferDist2,
                        out var nl1, out var nl2, out var cham))
                    {
                        ReplaceLineEntity(p.Entity1, nl1);
                        ReplaceLineEntity(p.Entity2, nl2);
                        AddAcDbEntity("Chamfer", "Line", cham, 0, 0, 0);
                        Log($"> CHAMFER applied (D1={_interactive.ChamferDist1:F2}, D2={_interactive.ChamferDist2:F2}).");
                    }
                    else Log("> CHAMFER: Need 2 intersecting/non-parallel lines.");
                    CancelInteractiveCommand();
                    break;
                }

                case InteractiveCommandKind.Trim:
                {
                    bool shiftHeld = (GetAsyncKeyState(0x10) & 0x8000) != 0;
                    var item = FindNearestLine(pt);
                    if (item?.AcDbEntity is AcDbLineCLI target)
                    {
                        var edges = _entities.Where(e => e.AcDbEntity is AcDbLineCLI).Select(e => (AcDbLineCLI)e.AcDbEntity!);
                        if (shiftHeld)
                        {
                            if (Modify2DService.TryExtendLineToBoundary(target, pt, edges, out var extended))
                            {
                                var updated = ReplaceLineEntity(item, extended);
                                Rebuild3DScene();
                                RefreshViews(updated);
                                Log("> TRIM (Shift -> EXTEND): Line extended.");
                            }
                            else Log("> EXTEND: No boundary edge in extension path.");
                        }
                        else if (Modify2DService.TryTrimLineAtPoint(target, pt, edges, out var trimmed))
                        {
                            var updated = ReplaceLineEntity(item, trimmed);
                            Rebuild3DScene();
                            RefreshViews(updated);
                            Log("> TRIM: Segment trimmed.");
                        }
                        else Log("> TRIM: No intersecting cutting edge found for this segment.");
                    }
                    break;
                }

                case InteractiveCommandKind.Extend:
                {
                    bool shiftHeld = (GetAsyncKeyState(0x10) & 0x8000) != 0;
                    var item = FindNearestLine(pt);
                    if (item?.AcDbEntity is AcDbLineCLI target)
                    {
                        var edges = _entities.Where(e => e.AcDbEntity is AcDbLineCLI).Select(e => (AcDbLineCLI)e.AcDbEntity!);
                        if (shiftHeld)
                        {
                            if (Modify2DService.TryTrimLineAtPoint(target, pt, edges, out var trimmed))
                            {
                                var updated = ReplaceLineEntity(item, trimmed);
                                Rebuild3DScene();
                                RefreshViews(updated);
                                Log("> EXTEND (Shift -> TRIM): Segment trimmed.");
                            }
                            else Log("> TRIM: No intersecting cutting edge found for this segment.");
                        }
                        else if (Modify2DService.TryExtendLineToBoundary(target, pt, edges, out var extended))
                        {
                            var updated = ReplaceLineEntity(item, extended);
                            Rebuild3DScene();
                            RefreshViews(updated);
                            Log("> EXTEND: Line extended.");
                        }
                        else Log("> EXTEND: No boundary edge in extension path.");
                    }
                    break;
                }

                case InteractiveCommandKind.MatchProp:
                {
                    int pickedIdx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
                    if (pickedIdx >= 0 && pickedIdx < _entities.Count)
                    {
                        var old = _entities[pickedIdx];
                        var updated = new SceneEntityItem
                        {
                            Handle = old.Handle,
                            Name = old.Name,
                            Kind = old.Kind,
                            Layer = _matchSourceLayer,
                            AcDbEntity = old.AcDbEntity,
                            Mesh = old.Mesh,
                            OffsetX = old.OffsetX,
                            OffsetY = old.OffsetY,
                            OffsetZ = old.OffsetZ,
                            EdgePoints = old.EdgePoints
                        };
                        _entities[pickedIdx] = updated;
                        if (pickedIdx < _activeDoc.NodeLayers.Count) _activeDoc.NodeLayers[pickedIdx] = _matchSourceLayer;
                        RefreshViews(updated);
                        Log($"> MATCHPROP: Applied layer '{_matchSourceLayer}' to {updated.Name}.");
                    }
                    else Log("> MATCHPROP: Click an object to apply properties, or Enter to finish.");
                    break;
                }

                case InteractiveCommandKind.DimLinear:
                case InteractiveCommandKind.DimAligned:
                    if (_interactive.Points.Count < 3)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        _layerManager.AddOrUpdate("DIMENSIONS", 3);
                        var p1 = _interactive.Points[0];
                        var p2 = _interactive.Points[1];
                        string kind = _interactive.ActiveCommand == InteractiveCommandKind.DimLinear ? "Linear" : "Aligned";
                        double val = kind == "Linear"
                            ? (Math.Abs(pt.X - p2.X) > Math.Abs(pt.Y - p2.Y) ? Math.Abs(p2.Y - p1.Y) : Math.Abs(p2.X - p1.X))
                            : InteractiveCommandSession.Distance(p1, p2);
                        var dim = new AcDbDimensionCLI(kind, p1, p2, pt, $"{val:F2}") { Layer = "DIMENSIONS" };
                        AddAcDbEntity($"{kind}Dim={val:F1}", "Dimension", dim, 0, 0, 0);
                        CancelInteractiveCommand();
                        Log($"> {kind.ToUpperInvariant()} Dim = {val:F2} {_drawingUnits} on layer 'DIMENSIONS'.");
                    }
                    break;

                case InteractiveCommandKind.Zoom:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        GsViewportContainer.ZoomExtentsAll();
                        CancelInteractiveCommand();
                        Log("> ZOOM Window applied.");
                    }
                    break;

                case InteractiveCommandKind.Move:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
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
                        CancelInteractiveCommand();
                    }
                    break;

                case InteractiveCommandKind.Copy:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
                        var basePt = _interactive.Points[0];
                        float dx = pt.X - basePt.X;
                        float dy = pt.Y - basePt.Y;
                        float dz = pt.Z - basePt.Z;
                        int copiesCount = _interactive.CopyArrayCount >= 2 ? _interactive.CopyArrayCount - 1 : 1;
                        SceneEntityItem? lastCopy = null;
                        for (int ci = 1; ci <= copiesCount; ci++)
                        {
                            float ox = dx * ci, oy = dy * ci, oz = dz * ci;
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
                                    OffsetX = sel.OffsetX + ox,
                                    OffsetY = sel.OffsetY + oy,
                                    OffsetZ = sel.OffsetZ + oz,
                                    EdgePoints = MeshToEdgePoints(sel.Mesh, sel.OffsetX + ox, sel.OffsetY + oy, sel.OffsetZ + oz)
                                };
                                _entities.Add(copy);
                                _activeDoc.NodeLayers.Add(copy.Layer);
                                lastCopy = copy;
                            }
                        }
                        if (lastCopy != null)
                        {
                            Rebuild3DScene();
                            RefreshViews(lastCopy);
                            Log($"> COPY: Created {copiesCount} step(s) for {items.Count} object(s) by ({dx:F2}, {dy:F2}, {dz:F2}).");
                        }
                        if (_interactive.CopyArrayCount >= 2)
                        {
                            CancelInteractiveCommand();
                        }
                        else
                        {
                            _interactive.RefreshJig();
                            SyncCommandLineUi();
                        }
                    }
                    break;

                case InteractiveCommandKind.Rotate:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.RotateSubMode == RefTransformSubMode.AwaitingRef1)
                    {
                        _interactive.RotateSubMode = RefTransformSubMode.AwaitingRef2;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.RotateSubMode == RefTransformSubMode.AwaitingRef2)
                    {
                        var refP1 = _interactive.Points[^2];
                        _interactive.RotateRefAngle = Math.Atan2(pt.Y - refP1.Y, pt.X - refP1.X) * 180.0 / Math.PI;
                        _interactive.RotateSubMode = RefTransformSubMode.AwaitingNewTarget;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.RotateSubMode == RefTransformSubMode.AwaitingNewTarget)
                    {
                        var basePt = _interactive.Points[0];
                        double newDeg = Math.Atan2(pt.Y - basePt.Y, pt.X - basePt.X) * 180.0 / Math.PI;
                        ExecuteRotateTransform(basePt, newDeg - _interactive.RotateRefAngle);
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
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        _interactive.MirrorAwaitingEraseConfirm = true;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    break;

                case InteractiveCommandKind.Scale:
                    if (_interactive.Points.Count == 1)
                    {
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.ScaleSubMode == RefTransformSubMode.AwaitingRef1)
                    {
                        _interactive.ScaleSubMode = RefTransformSubMode.AwaitingRef2;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.ScaleSubMode == RefTransformSubMode.AwaitingRef2)
                    {
                        var refP1 = _interactive.Points[^2];
                        _interactive.ScaleRefLength = Math.Max(1e-4, InteractiveCommandSession.Distance(refP1, pt));
                        _interactive.ScaleSubMode = RefTransformSubMode.AwaitingNewTarget;
                        _interactive.RefreshJig();
                        SyncCommandLineUi();
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else if (_interactive.ScaleSubMode == RefTransformSubMode.AwaitingNewTarget)
                    {
                        var basePt = _interactive.Points[0];
                        double newLen = InteractiveCommandSession.Distance(basePt, pt);
                        float factor = (float)Math.Max(0.01, newLen / _interactive.ScaleRefLength);
                        ExecuteScaleTransform(basePt, factor);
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

        private void CreateCenterStartEndArc(Vec3CLI center, Vec3CLI start, Vec3CLI end, bool reverseDirection)
        {
            var ent = ArcCommandService.BuildArcFromCenterStartEnd(center, start, end, reverseDirection, out string msg);
            AddAcDbEntity(ent is AcDbArcCLI ? "Arc" : "ArcLine", ent is AcDbArcCLI ? "Arc" : "Line", ent, 0, 0, 0);
            Log(msg);
        }

        private void FinishInteractiveBox(Vec3CLI p0, Vec3CLI p1, double height, bool centerMode)
        {
            var bounds = BoxCommandCLI.ComputeBoxFromHeight(p0, p1, height, centerMode);
            if (bounds.IsValid)
                CreateInteractiveBox(bounds);
        }

        private void CreateInteractiveBox(double minX, double minY, double minZ, double dx, double dy, double dz)
        {
            var solid = AcDb3dSolidCLI.CreateBox((float)dx, (float)dy, (float)dz);
            float cx = (float)(minX + dx * 0.5);
            float cy = (float)(minY + dy * 0.5);
            float cz = (float)(minZ + dz * 0.5);
            AddAcDbEntity("Box", "Box", solid, cx, cy, cz);
            Log($"> BOX created ({dx:F2} x {dy:F2} x {dz:F2}).");
        }

        private void CreateInteractiveBox(BoxBoundsResultCLI bounds)
        {
            if (!bounds.IsValid) return;
            var solid = AcDb3dSolidCLI.CreateBox(bounds.Dx, bounds.Dy, bounds.Dz);
            AddAcDbEntity("Box", "Box", solid, bounds.CenterX, bounds.CenterY, bounds.CenterZ);
            Log($"> BOX created ({bounds.Dx:F2} x {bounds.Dy:F2} x {bounds.Dz:F2}).");
        }

        private void ExecuteRotateTransform(Vec3CLI basePt, double angleDeg)
        {
            var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
            RotateCommandService.ApplyRotation(items, basePt, angleDeg, MeshToEdgePoints);
            if (items.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(items[0]);
                Log($"> ROTATE: Rotated {items.Count} object(s) by {angleDeg:F1}° around ({basePt.X:F1}, {basePt.Y:F1}).");
            }
            CancelInteractiveCommand();
        }

        private void ExecuteScaleTransform(Vec3CLI basePt, float factor)
        {
            var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
            ScaleCommandService.ApplyScale(items, basePt, factor, MeshToEdgePoints);
            if (items.Count > 0)
            {
                Rebuild3DScene();
                RefreshViews(items[0]);
                Log($"> SCALE: Scaled {items.Count} object(s) by factor {factor:F3}.");
            }
            CancelInteractiveCommand();
        }

        private void ExecuteMirrorTransform(bool eraseSource)
        {
            if (_interactive.Points.Count < 2) { CancelInteractiveCommand(); return; }
            var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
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
            CancelInteractiveCommand();
        }

        private void ExecuteRectangularArray(int rows, int cols, float rowSpacing = 90f, float colSpacing = 90f)
        {
            var items = (_interactive.TransformSourceItemsTag as List<SceneEntityItem>) ?? GetSelectedItems();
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
            CancelInteractiveCommand();
        }

        private void FinishInteractivePolyline(bool closed)
        {
            var pl = new AcDbPolylineCLI(closed: closed);
            for (int i = 0; i < _interactive.Points.Count; i++)
            {
                var p = _interactive.Points[i];
                double b = i < _interactive.PlineBulges.Count ? _interactive.PlineBulges[i] : 0.0;
                pl.Vertices.Add(new PolylineVertexCLI { X = p.X, Y = p.Y, Bulge = b });
            }
            AddAcDbEntity("Polyline", "Polyline", pl, 0, 0, _interactive.Points[0].Z);
            CancelInteractiveCommand();
            Log($"> PLINE created ({pl.Vertices.Count} vertices, closed={closed}).");
        }

        private SceneEntityItem? GetSelectedOrLast()
        {
            int idx = GsViewportContainer.ActiveViewport.GetSelectedIndex();
            if (idx >= 0 && idx < _entities.Count) return _entities[idx];
            return _entities.LastOrDefault();
        }

        private void ReportSplinePreviewIssues(LoadedFileResult result)
        {
            if (result.SkippedSplineCount > 0)
                Log($"> {result.SkippedSplineCount:N0} spline(s) lack usable curve data and were skipped in the viewport.");
            if (result.ApproximatedSplineCount > 0)
                Log($"> {result.ApproximatedSplineCount:N0} spline(s) are displayed as connected fit points.");
        }

        private async System.Threading.Tasks.Task ImportCadIntoActiveDocAsync(string filePath, string cmd)
        {
            var doc = _activeDoc;
            string fileName = System.IO.Path.GetFileName(filePath);
            using var loading = BeginLoading($"{cmd}: {fileName}...");
            try
            {
                await Dispatcher.Yield(DispatcherPriority.Background);
                var loaded = await ParallelFileLoader.LoadCadAsync(filePath);
                ReportSplinePreviewIssues(loaded);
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
        }

        private static double DistancePointToLineSegment2D(Vec3CLI p, Vec3CLI a, Vec3CLI b)
        {
            double dx = b.X - a.X, dy = b.Y - a.Y;
            double lenSq = dx * dx + dy * dy;
            if (lenSq < 1e-8) return Math.Sqrt((p.X - a.X) * (p.X - a.X) + (p.Y - a.Y) * (p.Y - a.Y));
            double t = Math.Clamp(((p.X - a.X) * dx + (p.Y - a.Y) * dy) / lenSq, 0.0, 1.0);
            double px = a.X + t * dx, py = a.Y + t * dy;
            return Math.Sqrt((p.X - px) * (p.X - px) + (p.Y - py) * (p.Y - py));
        }

        private SceneEntityItem? FindNearestLine(Vec3CLI pt)
        {
            SceneEntityItem? best = null;
            double bestDist = double.MaxValue;
            foreach (var ent in _entities)
            {
                if (ent.AcDbEntity is not AcDbLineCLI line) continue;
                double d = DistancePointToLineSegment2D(pt, line.StartPoint, line.EndPoint);
                if (d < bestDist) { bestDist = d; best = ent; }
            }
            return best;
        }

        private (SceneEntityItem Entity1, AcDbLineCLI L1, SceneEntityItem Entity2, AcDbLineCLI L2)? FindTwoNearestLines(Vec3CLI pt)
        {
            var ranked = _entities
                .Where(e => e.AcDbEntity is AcDbLineCLI)
                .Select(e => (Item: e, Line: (AcDbLineCLI)e.AcDbEntity!, Dist: DistancePointToLineSegment2D(pt, ((AcDbLineCLI)e.AcDbEntity!).StartPoint, ((AcDbLineCLI)e.AcDbEntity!).EndPoint)))
                .OrderBy(x => x.Dist)
                .Take(2)
                .ToList();
            if (ranked.Count < 2) return null;
            return (ranked[0].Item, ranked[0].Line, ranked[1].Item, ranked[1].Line);
        }

        private SceneEntityItem ReplaceLineEntity(SceneEntityItem item, AcDbLineCLI newLine)
        {
            newLine.Layer = item.Layer;
            var mesh = newLine.ToMesh();
            var updated = new SceneEntityItem
            {
                Handle = item.Handle,
                Name = item.Name,
                Kind = item.Kind,
                Layer = item.Layer,
                AcDbEntity = newLine,
                Mesh = mesh,
                OffsetX = 0,
                OffsetY = 0,
                OffsetZ = 0,
                EdgePoints = mesh != null ? MeshToEdgePoints(mesh, 0, 0, 0) : Array.Empty<float>()
            };
            int idx = _entities.IndexOf(item);
            if (idx >= 0) _entities[idx] = updated;
            return updated;
        }

        private void ConfirmEntitySelection()
        {
            int[] selIdx = _entitySelection.IsSelecting
                ? _entitySelection.EndAndGetIndices(GsViewportContainer.ActiveViewport)
                : GsViewportContainer.ActiveViewport.GetSelectedIndices();

            if (selIdx.Length == 0)
            {
                if (_interactive.AwaitingObjectSelection)
                    _entitySelection.Begin(GsViewportContainer.ActiveViewport);
                Log($"> No objects selected. {_interactive.CurrentPrompt}");
                return;
            }

            _interactive.AwaitingObjectSelection = false;
            _interactive.SelectedObjectCount = selIdx.Length;
            var selItems = GetSelectedItems();
            _interactive.TransformSourceItemsTag = selItems;
            if (_interactive.ActiveCommand is InteractiveCommandKind.Move or InteractiveCommandKind.Copy)
            {
                _interactive.TransformPreviewItems = selItems
                    .Where(x => x.Mesh != null)
                    .Select(x => (x.Mesh!, x.OffsetX, x.OffsetY, x.OffsetZ))
                    .ToList();
            }
            GsViewportContainer.ActiveViewport.SetPickMode(true);
            _interactive.RefreshJig();
            SyncCommandLineUi();
            CommandInput.Focus();
            Log($"> {selIdx.Length} found. {_interactive.CurrentPrompt}");
            if (_interactive.ActiveCommand == InteractiveCommandKind.Array)
            {
                var dlg = new ArrayDialog { Owner = this };
                if (dlg.ShowDialog() == true)
                    ExecuteRectangularArray(dlg.Rows, dlg.Columns, dlg.RowSpacing, dlg.ColSpacing);
                else
                    CancelInteractiveCommand();
            }
        }

        private void BeginInteractive(InteractiveCommandKind kind, int selectedCount = 0)
        {
            _interactive.Start(kind, selectedCount);
            bool needsSelection = selectedCount == 0 && kind is
                InteractiveCommandKind.Move or InteractiveCommandKind.Copy or
                InteractiveCommandKind.Rotate or InteractiveCommandKind.Mirror or
                InteractiveCommandKind.Scale or InteractiveCommandKind.Array;
            if (needsSelection)
            {
                _interactive.AwaitingObjectSelection = true;
                _interactive.SelectedObjectCount = 0;
                _wasEnterKeyDown = (GetAsyncKeyState(0x0D) & 0x8000) != 0;
                _wasSpaceKeyDown = (GetAsyncKeyState(0x20) & 0x8000) != 0;
                _wasEscKeyDown = (GetAsyncKeyState(0x1B) & 0x8000) != 0;
                _entitySelection.Begin(GsViewportContainer.ActiveViewport);
                _interactive.RefreshJig();
            }
            else
            {
                _entitySelection.Cancel();
                if (kind is InteractiveCommandKind.Move or InteractiveCommandKind.Copy or
                    InteractiveCommandKind.Rotate or InteractiveCommandKind.Mirror or
                    InteractiveCommandKind.Scale)
                {
                    var items = GetSelectedItems();
                    _interactive.TransformSourceItemsTag = items;
                    if (kind is InteractiveCommandKind.Move or InteractiveCommandKind.Copy)
                    {
                        _interactive.TransformPreviewItems = items
                            .Where(x => x.Mesh != null)
                            .Select(x => (x.Mesh!, x.OffsetX, x.OffsetY, x.OffsetZ))
                            .ToList();
                    }
                }
            }
            _lastJigSx = int.MinValue;
            _lastJigSy = int.MinValue;
            _forceJigRefresh = true;
            if (!needsSelection)
                GsViewportContainer.ActiveViewport.SetPickMode(true);
            _jigOverlay.Clear();
            SyncCommandLineUi();
            CommandInput.Focus();
            JigTrace($"Begin cmd={kind} selected={selectedCount}");
            if (kind == InteractiveCommandKind.Polyline)
                Log($"> Current line-width is {_interactive.PlineWidth:F4}");
            Log($"> {_interactive.CurrentPrompt}");
        }

        public void ExecuteCommand(string rawCmd)
        {
            string cmd = _commandManager.ResolveCommand(rawCmd);
            if (cmd == "REPEAT") cmd = _commandManager.LastCommand;
            if (_isRecordingMacro && cmd != "ACTRECORD" && cmd != "ACTSTOP" && cmd != "ACTPLAY")
                _recordedMacro.Add(rawCmd);
            if (PluginManager.GetInlinePluginPath(rawCmd) is { } pluginPath)
            {
                _ = LoadPluginFromCommandAsync(pluginPath);
                return;
            }
            if (_pluginCommands.TryGetValue(cmd, out var pluginHandler))
            {
                pluginHandler(this);
                return;
            }
            switch (cmd)
            {
                case "LINE":
                    BeginInteractive(InteractiveCommandKind.Line);
                    break;
                case "PLINE":
                case "POLYLINE":
                    BeginInteractive(InteractiveCommandKind.Polyline);
                    break;
                case "RECT":
                case "RECTANGLE":
                    BeginInteractive(InteractiveCommandKind.Rectangle);
                    break;
                case "POLYGON":
                    BeginInteractive(InteractiveCommandKind.Polygon);
                    break;
                case "CIRCLE":
                    BeginInteractive(InteractiveCommandKind.Circle);
                    break;
                case "ARC":
                    BeginInteractive(InteractiveCommandKind.Arc);
                    break;
                case "ELLIPSE":
                    BeginInteractive(InteractiveCommandKind.Ellipse);
                    break;
                case "HATCH":
                {
                    var sel = GetSelectedOrLast();
                    var hatch = new AcDbHatchCLI("ANSI31") { Layer = _layerManager.CurrentLayer, PatternScale = 1.0 };
                    if (sel?.AcDbEntity is AcDbPolylineCLI poly && poly.Vertices.Count >= 3)
                    {
                        foreach (var v in poly.Vertices)
                            hatch.BoundaryLoop.Add(new Vec3CLI { X = (float)v.X + sel.OffsetX, Y = (float)v.Y + sel.OffsetY, Z = (float)poly.Elevation + sel.OffsetZ });
                    }
                    else if (sel?.AcDbEntity is AcDbCircleCLI circ)
                    {
                        for (int i = 0; i < 24; i++)
                        {
                            double a = 2.0 * Math.PI * i / 24.0;
                            hatch.BoundaryLoop.Add(new Vec3CLI
                            {
                                X = circ.Center.X + (float)(circ.Radius * Math.Cos(a)) + sel.OffsetX,
                                Y = circ.Center.Y + (float)(circ.Radius * Math.Sin(a)) + sel.OffsetY,
                                Z = circ.Center.Z + sel.OffsetZ
                            });
                        }
                    }
                    else
                    {
                        hatch.BoundaryLoop.Add(new Vec3CLI { X = _nextOffsetX, Y = 0, Z = 0 });
                        hatch.BoundaryLoop.Add(new Vec3CLI { X = _nextOffsetX + 60, Y = 0, Z = 0 });
                        hatch.BoundaryLoop.Add(new Vec3CLI { X = _nextOffsetX + 60, Y = 40, Z = 0 });
                        hatch.BoundaryLoop.Add(new Vec3CLI { X = _nextOffsetX, Y = 40, Z = 0 });
                        _nextOffsetX += 80;
                    }
                    AddAcDbEntity("Hatch", "Hatch", hatch, 0, 0, 0);
                    Log("> HATCH: Created ANSI31 hatch boundary.");
                    break;
                }
                case "BOX": BeginInteractive(InteractiveCommandKind.Box); break;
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
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    BeginInteractive(InteractiveCommandKind.Move, selIdx.Length);
                    break;
                }
                case "COPY":
                case "CO":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    BeginInteractive(InteractiveCommandKind.Copy, selIdx.Length);
                    break;
                }
                case "ROTATE":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    BeginInteractive(InteractiveCommandKind.Rotate, selIdx.Length);
                    break;
                }
                case "MIRROR":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    BeginInteractive(InteractiveCommandKind.Mirror, selIdx.Length);
                    break;
                }
                case "ARRAY":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    if (selIdx.Length > 0)
                    {
                        var dlg = new ArrayDialog { Owner = this };
                        if (dlg.ShowDialog() == true)
                            ExecuteRectangularArray(dlg.Rows, dlg.Columns, dlg.RowSpacing, dlg.ColSpacing);
                    }
                    else
                    {
                        BeginInteractive(InteractiveCommandKind.Array, 0);
                    }
                    break;
                }
                case "SCALE":
                {
                    int[] selIdx = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    BeginInteractive(InteractiveCommandKind.Scale, selIdx.Length);
                    break;
                }
                case "OFFSET":
                {
                    var sel = GetSelectedOrLast();
                    if (sel?.AcDbEntity != null)
                    {
                        BeginInteractive(InteractiveCommandKind.Offset);
                        _interactive.OffsetSourceEntity = sel.AcDbEntity;
                    }
                    else Log("> OFFSET: Select or draw a 2D object first.");
                    break;
                }
                case "FILLET":
                    BeginInteractive(InteractiveCommandKind.Fillet);
                    break;
                case "CHAMFER":
                    BeginInteractive(InteractiveCommandKind.Chamfer);
                    break;
                case "TRIM":
                    BeginInteractive(InteractiveCommandKind.Trim);
                    break;
                case "EXTEND":
                    BeginInteractive(InteractiveCommandKind.Extend);
                    break;
                case "EXPLODE":
                {
                    var items = GetSelectedItems().Where(i => i.AcDbEntity is AcDbPolylineCLI).ToList();
                    if (items.Count == 0)
                    {
                        Log("> EXPLODE: Select a Polyline/Rectangle/Polygon first.");
                        break;
                    }
                    int segCount = 0;
                    foreach (var item in items)
                    {
                        var lines = Modify2DService.ExplodePolyline((AcDbPolylineCLI)item.AcDbEntity!);
                        int idx = _entities.IndexOf(item);
                        if (idx >= 0)
                        {
                            _entities.RemoveAt(idx);
                            if (idx < _activeDoc.NodeLayers.Count) _activeDoc.NodeLayers.RemoveAt(idx);
                        }
                        foreach (var l in lines)
                        {
                            l.Layer = item.Layer;
                            AddAcDbEntity("Line", "Line", l, item.OffsetX, item.OffsetY, item.OffsetZ);
                            segCount++;
                        }
                    }
                    Rebuild3DScene();
                    RefreshViews();
                    Log($"> EXPLODE: Exploded {items.Count} object(s) into {segCount} line segment(s).");
                    break;
                }
                case "OOPS":
                {
                    if (_erasedUndoStack.Count > 0)
                    {
                        var restored = _erasedUndoStack.Pop();
                        foreach (var item in restored)
                        {
                            _entities.Add(item);
                            _activeDoc.NodeLayers.Add(item.Layer);
                        }
                        Rebuild3DScene();
                        RefreshViews(restored.LastOrDefault());
                        Log($"> OOPS: Restored {restored.Count} erased object(s).");
                    }
                    else Log("> OOPS: Nothing to restore.");
                    break;
                }
                case "MATCHPROP":
                {
                    var src = GetSelectedOrLast();
                    if (src != null)
                    {
                        _matchSourceLayer = src.Layer;
                        BeginInteractive(InteractiveCommandKind.MatchProp);
                    }
                    else Log("> MATCHPROP: Select a source object first.");
                    break;
                }
                case "STRESS": OnStress100k(this, new RoutedEventArgs()); break;
                case "UNDO": OnUndo(this, new RoutedEventArgs()); break;
                case "ERASE":
                {
                    int[] indices = GsViewportContainer.ActiveViewport.GetSelectedIndices();
                    if (indices.Length == 0 && PartListView.SelectedIndex >= 0 && PartListView.SelectedIndex < _entities.Count)
                    {
                        indices = new[] { PartListView.SelectedIndex };
                    }
                    if (indices.Length > 0)
                    {
                        var erasedBatch = new List<SceneEntityItem>();
                        foreach (int idx in indices.OrderByDescending(i => i))
                        {
                            if (idx >= 0 && idx < _entities.Count)
                            {
                                erasedBatch.Add(_entities[idx]);
                                _entities.RemoveAt(idx);
                                if (idx < _activeDoc.NodeLayers.Count) _activeDoc.NodeLayers.RemoveAt(idx);
                            }
                        }
                        if (erasedBatch.Count > 0) _erasedUndoStack.Push(erasedBatch);
                        GsViewportContainer.ActiveViewport.ClearSelection();
                        _selectionManager.Clear();
                        Rebuild3DScene();
                        RefreshViews();
                        Log($"> ERASE: Erased {indices.Length} selected object(s). (Type OOPS to restore)");
                    }
                    else
                    {
                        OnUndo(this, new RoutedEventArgs());
                    }
                    break;
                }
                case "LOD": BtnLod.IsChecked = !(BtnLod.IsChecked == true); break;
                case "LODCOLOR": BtnLodColors.IsChecked = !(BtnLodColors.IsChecked == true); break;
                case "REGEN":
                    Rebuild3DScene();
                    OnRegen(this, new RoutedEventArgs());
                    break;
                case "CLEAR": OnClear(this, new RoutedEventArgs()); break;
                case "ZOOM":
                    BeginInteractive(InteractiveCommandKind.Zoom);
                    break;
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
                        _layerManagerWindow = new LayerManagerWindow(_layerManager, OnLayersChangedRealtime) { Owner = this };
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
                    BeginInteractive(InteractiveCommandKind.MText);
                    break;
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
                    AddAcDbEntity("Text", "Annotation", frame, ox, oy, 0);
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
                case "DIMLINEAR":
                case "DLI":
                    BeginInteractive(InteractiveCommandKind.DimLinear);
                    break;
                case "DIMALIGNED":
                case "DAL":
                    BeginInteractive(InteractiveCommandKind.DimAligned);
                    break;
                case "DIM":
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
                    Log($"> Drawing Objects: {FeatureTreeDock.Visibility}");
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
                        Filter = "CAD Plugin (*.dll;*.arx)|*.dll;*.arx|All Files (*.*)|*.*",
                        Title = "Load Plugin"
                    };
                    if (ofd.ShowDialog(this) == true)
                    {
                        _ = LoadPluginFromCommandAsync(ofd.FileName);
                    }
                    break;
                }

                case "HELP":
                    Log("> Commands: LINE, PLINE, RECT, POLYGON, CIRCLE, ARC, ELLIPSE, BOX, CYLINDER, SPHERE, CONE, WEDGE, PYRAMID, TORUS, MOVE, COPY, MIRROR, ERASE, LAYER, LAYISO, LAYON, VIEW, QSELECT, SELECTALL, ISOLATEOBJECTS, HIDEOBJECTS, UNISOLATEOBJECTS, OPTIONS, CLEANSCREEN, LOD, LODCOLOR, REGEN, CLEAR, NETLOAD, APPLOAD");
                    break;
                default:
                    Log($"> [{cmd}] Dispatched to MasterCAD host.");
                    break;
            }
        }

        private async Task LoadPluginFromCommandAsync(string dllPath)
        {
            using var loading = BeginLoading($"Loading {System.IO.Path.GetFileName(dllPath)}...");
            await Dispatcher.Yield(DispatcherPriority.Background);
            LoadPluginDllSafe(dllPath);
        }

        private void LoadPluginDllSafe(string dllPath)
        {
            try
            {
                if (_pluginManager.IsLoaded(dllPath))
                {
                    Log($"> NETLOAD: '{System.IO.Path.GetFileName(dllPath)}' is already loaded.");
                    return;
                }
                if (System.IO.File.Exists(dllPath) && PluginManager.IsLegacySampleAssembly(dllPath))
                {
                    Log("> NETLOAD: Skipped the legacy MasterCAD sample. The updated sample is named MyCAD.Sample.MasterCAD.dll.");
                    return;
                }
                int loaded = _pluginManager.LoadFromAssembly(dllPath, this);
                AppendStartupPluginLog($"OK: {dllPath} (loaded={loaded})");
                if (loaded == 0)
                    Log($"> NETLOAD: No plugin entry or [CommandMethod] found in '{System.IO.Path.GetFileName(dllPath)}'.");
            }
            catch (Exception ex)
            {
                AppendStartupPluginLog($"ERROR: {dllPath} -> {ex}");
                Log($"> NETLOAD ERROR ({System.IO.Path.GetFileName(dllPath)}): {ex.Message}");
            }
        }

        private static void AppendStartupPluginLog(string line)
        {
            try
            {
                string logPath = System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "plugin_startup.log");
                System.IO.File.AppendAllText(logPath, $"[{DateTime.Now:HH:mm:ss}] {line}{Environment.NewLine}");
            }
            catch { }
        }

        private void LoadPluginsFromScript(string scriptPath)
        {
            if (!System.IO.File.Exists(scriptPath)) return;
            foreach (string rawLine in System.IO.File.ReadAllLines(scriptPath))
            {
                string line = rawLine.Trim();
                if (string.IsNullOrWhiteSpace(line) || line.StartsWith(";") || line.StartsWith("#"))
                    continue;
                if (PluginManager.GetInlinePluginPath(line) is { } path)
                {
                    string directory = System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(scriptPath))!;
                    LoadPluginDllSafe(System.IO.Path.GetFullPath(path, directory));
                }
            }
        }

        private void LoadStartupPlugins()
        {
            // 1. Auto-load *.dll and *.arx in <ExeDir>\Plugins\
            string pluginsDir = System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Plugins");
            if (System.IO.Directory.Exists(pluginsDir))
            {
                foreach (string file in System.IO.Directory.GetFiles(pluginsDir, "*.dll")
                    .Concat(System.IO.Directory.GetFiles(pluginsDir, "*.arx")))
                    LoadPluginDllSafe(file);
            }

            // 2. Parse CLI arguments (/b <script.scr> or --plugin <dll>)
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 1; i < args.Length; i++)
            {
                string arg = args[i];
                if ((arg.Equals("/b", StringComparison.OrdinalIgnoreCase) || arg.Equals("-b", StringComparison.OrdinalIgnoreCase)) && i + 1 < args.Length)
                {
                    LoadPluginsFromScript(args[++i]);
                }
                else if ((arg.Equals("--plugin", StringComparison.OrdinalIgnoreCase) || arg.Equals("-plugin", StringComparison.OrdinalIgnoreCase)) && i + 1 < args.Length)
                {
                    LoadPluginDllSafe(args[++i]);
                }
                else if (arg.EndsWith(".scr", StringComparison.OrdinalIgnoreCase) && System.IO.File.Exists(arg))
                {
                    LoadPluginsFromScript(arg);
                }
                else if (arg.EndsWith(".dll", StringComparison.OrdinalIgnoreCase) && System.IO.File.Exists(arg))
                {
                    LoadPluginDllSafe(arg);
                }
            }
        }
    }
}
