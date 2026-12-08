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

    public partial class MainWindow : Window
    {
        private readonly AcDbDatabaseCLI _db = new();
        private readonly List<SceneEntityItem> _entities = new();
        private readonly ViewManager _viewManager = new();
        private readonly ViewportManager _viewportManager = new();
        private readonly InteractiveCommandSession _interactive = new();
        private bool _wasLeftDown;

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern short GetAsyncKeyState(int vKey);
        private readonly SelectionManager _selectionManager = new();
        private readonly HighlightManager _highlightManager = new();
        private readonly VisualStyleManager _visualStyleManager = new();
        private readonly DisplaySettingsManager _displaySettings = new();
        private readonly LayerManager _layerManager = new();
        private readonly UcsManager _ucsManager = new();
        private readonly WorkspaceManager _workspaceManager = new();
        private readonly Presentation.CommandManager _commandManager = new();
        private readonly DispatcherTimer _hudSyncTimer;
        private int _seq = 1;
        private int _lastSelectedIdx = -1;
        private float _nextOffsetX;
        private int _hudViewIdx;
        private static readonly (string Name, GsViewPreset Preset, float Yaw, float Pitch)[] _viewCycle =
        {
            ("SE Isometric", GsViewPreset.Isometric, -45f, 35.264f),
            ("Top",          GsViewPreset.Top,      -90f, 90f),
            ("Front",        GsViewPreset.Front,    -90f, 0f),
            ("Right",        GsViewPreset.Right,      0f, 0f),
        };

        public MainWindow()
        {
            InitializeComponent();

            // ViewCube kieu AutoCAD: chi bao huong nhin; viewport giu target/field/projection
            ViewCube.ViewChanging += ApplyViewCubeOrientation;
            ViewCube.ProjectionRequested += persp => GsViewportContainer.ActiveViewport.IsPerspective = persp;
            ViewCube.ZoomExtentsRequested += () => GsViewportContainer.ActiveViewport.ZoomExtents();

            _hudSyncTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(50) };
            _hudSyncTimer.Tick += (_, _) =>
            {
                if (IsActive && ModelTab.IsSelected)
                {
                    var vp = GsViewportContainer.ActiveViewport;
                    if (!ViewCube.IsInteracting &&
                        vp.GetView(out var vpos, out var vtgt, out var vup, out _, out _, out bool vpersp))
                    {
                        ViewCube.SyncCamera(vpos.X, vpos.Y, vpos.Z, vtgt.X, vtgt.Y, vtgt.Z, vup.X, vup.Y, vup.Z, vpersp);
                    }
                    vp.GetLodStats(out int l0, out int l1, out int l2, out int l3);
                    PropLod.Text = $"LOD Stats: L0:{l0}  L1:{l1}  L2:{l2}  L3:{l3}";

                    int selIdx = vp.GetSelectedIndex();
                    if (selIdx != _lastSelectedIdx)
                    {
                        _lastSelectedIdx = selIdx;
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

                    vp.GetCursorInfo(out int sx, out int sy, out float wx, out float wy, out float wz,
                                     out int snapType, out float snx, out float sny, out float snz);
                    bool inside = sx > 0 && sy > 0 && sx < GsViewportContainer.ActualWidth && sy < GsViewportContainer.ActualHeight;
                    CursorHudPopup.IsOpen = inside && WindowState != WindowState.Minimized;
                    if (CursorHudPopup.IsOpen)
                    {
                        CursorHudPopup.HorizontalOffset = sx + 16;
                        CursorHudPopup.VerticalOffset = sy + 16;
                        CoordXText.Text = $"X: {wx:F2}";
                        CoordYText.Text = $"Y: {wy:F2}";
                        CoordZText.Text = $"Z: {wz:F2}";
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

            LocationChanged += (_, _) => UpdateHudPopups();
            SizeChanged += (_, _) => UpdateHudPopups();
            StateChanged += (_, _) => UpdateHudPopups();
            GsViewportContainer.SizeChanged += (_, _) => UpdateHudPopups();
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
        }

        private void UpdateHudPopups()
        {
            if (!IsLoaded) return;
            bool show = ModelTab.IsSelected && WindowState != WindowState.Minimized && GsViewportContainer.ActualWidth > 220;
            ViewCubePopup.IsOpen = show;
            HudControlsPopup.IsOpen = show;
            if (show)
            {
                HudControlsPopup.HorizontalOffset = 14;
                HudControlsPopup.VerticalOffset = 12;
                ViewCubePopup.HorizontalOffset = Math.Max(0, GsViewportContainer.ActualWidth - ViewCube.Width - 14);
                ViewCubePopup.VerticalOffset = 12;
            }
        }

        private void OnWorkspaceTabChanged(object sender, SelectionChangedEventArgs e) => UpdateHudPopups();

        private void Log(string message)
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
        private void OnNewDrawingTab(object sender, RoutedEventArgs e) => Log("> New drawing tab requested.");

        private void OnVportsChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!IsLoaded || VportsCombo == null) return;
            var mode = (ViewportLayoutMode)VportsCombo.SelectedIndex;
            GsViewportContainer.SetLayout(mode);
            Log($"> VPORTS: {mode}");
        }

        private void OnVisualStyleChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!IsLoaded || VisualStyleCombo == null) return;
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

        private void OnCommandButton(object sender, RoutedEventArgs e)
        {
            if (sender is Button btn && btn.Tag is string cmd)
                ExecuteCommand(cmd);
        }

        private void OnPartListSelected(object sender, SelectionChangedEventArgs e)
        {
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
                else
                {
                    _interactive.Cancel();
                    Log("> *Cancel*");
                }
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

            if (_interactive.ActiveCommand == InteractiveCommandKind.Circle &&
                _interactive.Points.Count == 1 &&
                InteractiveCommandSession.TryParseScalar(input, out double radius) &&
                radius > 0)
            {
                var center = _interactive.Points[0];
                AddAcDbEntity("Circle", "Circle", new AcDbCircleCLI(center, radius), 0, 0, 0);
                _interactive.Cancel();
                Log($"> CIRCLE created (R={radius:F2}).");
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

                case InteractiveCommandKind.Move:
                    if (_interactive.Points.Count == 1)
                    {
                        Log($"> {_interactive.GetNextPrompt()}");
                    }
                    else
                    {
                        var sel = GetSelectedOrLast();
                        if (sel != null)
                        {
                            var basePt = _interactive.Points[0];
                            double dx = pt.X - basePt.X;
                            double dy = pt.Y - basePt.Y;
                            double dz = pt.Z - basePt.Z;
                            sel.OffsetX += dx;
                            sel.OffsetY += dy;
                            sel.OffsetZ += dz;
                            if (sel.Mesh != null)
                                sel.EdgePoints = MeshToEdgePoints(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ);
                            Rebuild3DScene();
                            RefreshViews(sel);
                            Log($"> Moved {sel.Name} by ({dx:F2}, {dy:F2}, {dz:F2})");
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
                        var sel = GetSelectedOrLast();
                        if (sel != null && sel.Mesh != null)
                        {
                            var basePt = _interactive.Points[0];
                            double dx = pt.X - basePt.X;
                            double dy = pt.Y - basePt.Y;
                            double dz = pt.Z - basePt.Z;
                            var copy = new SceneEntityItem
                            {
                                Name = $"{sel.Name} (Copy)",
                                TypeName = sel.TypeName,
                                Mesh = sel.Mesh,
                                OffsetX = sel.OffsetX + dx,
                                OffsetY = sel.OffsetY + dy,
                                OffsetZ = sel.OffsetZ + dz,
                                EdgePoints = MeshToEdgePoints(sel.Mesh, sel.OffsetX + dx, sel.OffsetY + dy, sel.OffsetZ + dz)
                            };
                            _entities.Add(copy);
                            PartListView.Items.Add($"{copy.Name} [{copy.TypeName}]");
                            Rebuild3DScene();
                            RefreshViews(copy);
                            Log($"> Copied {sel.Name} by ({dx:F2}, {dy:F2}, {dz:F2})");
                        }
                        _interactive.Cancel();
                    }
                    break;
            }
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

        private void ExecuteCommand(string rawCmd)
        {
            string cmd = _commandManager.ResolveCommand(rawCmd);
            if (cmd == "REPEAT") cmd = _commandManager.LastCommand;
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
                    AddAcDbEntity("Arc", "Arc", new AcDbArcCLI(new Vec3CLI(), 40, 0, Math.PI * 1.25), _nextOffsetX, 0, 0);
                    _nextOffsetX += 90;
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
                    var sel = GetSelectedOrLast();
                    if (sel != null)
                    {
                        _interactive.Start(InteractiveCommandKind.Move, 1);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        Log("> MOVE: No entity selected.");
                    }
                    break;
                }
                case "COPY":
                case "CO":
                {
                    var sel = GetSelectedOrLast();
                    if (sel != null)
                    {
                        _interactive.Start(InteractiveCommandKind.Copy, 1);
                        Log($"> {_interactive.CurrentPrompt}");
                    }
                    else
                    {
                        Log("> COPY: No entity selected.");
                    }
                    break;
                }
                case "COPY":
                {
                    var sel = GetSelectedOrLast();
                    if (sel?.AcDbEntity != null)
                    {
                        AddAcDbEntity(sel.Kind + "_Copy", sel.Kind, sel.AcDbEntity, sel.OffsetX, sel.OffsetY + 70, sel.OffsetZ);
                    }
                    break;
                }
                case "MIRROR":
                {
                    var sel = GetSelectedOrLast();
                    if (sel?.AcDbEntity != null)
                    {
                        AddAcDbEntity(sel.Kind + "_Mirror", sel.Kind, sel.AcDbEntity, sel.OffsetX, -sel.OffsetY - 60, sel.OffsetZ);
                    }
                    break;
                }
                case "STRESS": OnStress100k(this, new RoutedEventArgs()); break;
                case "UNDO":
                case "ERASE": OnUndo(this, new RoutedEventArgs()); break;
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
                    var dlg = new LayerManagerWindow(_layerManager) { Owner = this };
                    dlg.ShowDialog();
                    Rebuild3DScene();
                    break;
                }
                case "LAYISO":
                {
                    var sel = GetSelectedOrLast();
                    if (sel != null)
                    {
                        _layerManager.IsolateLayer(sel.Layer);
                        Rebuild3DScene();
                        Log($"> Isolated layer: {sel.Layer}");
                    }
                    break;
                }
                case "LAYON":
                    _layerManager.AllLayersOn();
                    Rebuild3DScene();
                    Log("> All layers turned ON.");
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
                    _selectionManager.SelectAll(_entities.Count);
                    if (_entities.Count > 0) GsViewportContainer.ActiveViewport.SetSelectedIndex(0);
                    Log($"> Selected all ({_selectionManager.SelectedIndices.Count} objects).");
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
