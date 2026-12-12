using System;
using System.Collections.Generic;
using System.Linq;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Presentation
{
    public sealed class NamedViewEntry
    {
        public string Name { get; set; } = "";
        public float YawDeg { get; set; }
        public float PitchDeg { get; set; }
        public GsVisualStyle VisualStyle { get; set; }
    }

    public sealed class ViewManager
    {
        private readonly Stack<(float Yaw, float Pitch)> _history = new();
        public List<NamedViewEntry> NamedViews { get; } = new();

        public ViewManager()
        {
            NamedViews.Add(new NamedViewEntry { Name = "Home (SE Isometric)", YawDeg = -45f, PitchDeg = 35.264f, VisualStyle = GsVisualStyle.ShadedWithEdges });
            NamedViews.Add(new NamedViewEntry { Name = "Top Plan", YawDeg = -90f, PitchDeg = 90f, VisualStyle = GsVisualStyle.Wireframe2D });
            NamedViews.Add(new NamedViewEntry { Name = "Front Elevation", YawDeg = -90f, PitchDeg = 0f, VisualStyle = GsVisualStyle.Hidden });
        }

        public void PushHistory(float yawDeg, float pitchDeg)
        {
            if (_history.Count > 32) return;
            _history.Push((yawDeg, pitchDeg));
        }

        public bool TryPopHistory(out float yawDeg, out float pitchDeg)
        {
            if (_history.Count > 0)
            {
                var prev = _history.Pop();
                yawDeg = prev.Yaw;
                pitchDeg = prev.Pitch;
                return true;
            }
            yawDeg = -45f;
            pitchDeg = 35.264f;
            return false;
        }

        public void SaveNamedView(string name, float yawDeg, float pitchDeg, GsVisualStyle style)
        {
            if (string.IsNullOrWhiteSpace(name)) return;
            NamedViews.RemoveAll(v => string.Equals(v.Name, name, StringComparison.OrdinalIgnoreCase));
            NamedViews.Add(new NamedViewEntry { Name = name.Trim(), YawDeg = yawDeg, PitchDeg = pitchDeg, VisualStyle = style });
        }

        public bool DeleteNamedView(string name) =>
            NamedViews.RemoveAll(v => string.Equals(v.Name, name, StringComparison.OrdinalIgnoreCase)) > 0;
    }

    public sealed class ViewportManager
    {
        public int LayoutMode { get; set; } = 0; // 0=Single, 1=2 Vertical, 2=2 Horizontal, 3=4 Equal
        public bool IsMaximized { get; set; } = false;
        public bool IsLocked { get; set; } = false;
        public string ScaleLabel { get; set; } = "1:1";
    }

    public sealed class SelectionManager
    {
        public HashSet<int> SelectedIndices { get; } = new();
        public List<int> PreviousSelection { get; } = new();
        public HashSet<int> HiddenIndices { get; } = new();

        public bool PickFirst { get; set; } = true;
        public bool PickAdd { get; set; } = true;
        public bool SelectionCycling { get; set; } = true;
        public int PickboxSize { get; set; } = 6;

        public void SelectSingle(int index)
        {
            SavePrevious();
            SelectedIndices.Clear();
            if (index >= 0) SelectedIndices.Add(index);
        }

        public void ToggleOrAdd(int index)
        {
            if (index < 0) return;
            SavePrevious();
            if (!PickAdd) SelectedIndices.Clear();
            SelectedIndices.Add(index);
        }

        public void SelectAll(int totalCount)
        {
            SavePrevious();
            SelectedIndices.Clear();
            for (int i = 0; i < totalCount; i++)
            {
                if (!HiddenIndices.Contains(i)) SelectedIndices.Add(i);
            }
        }

        public void Invert(int totalCount)
        {
            SavePrevious();
            var next = new HashSet<int>();
            for (int i = 0; i < totalCount; i++)
            {
                if (!SelectedIndices.Contains(i) && !HiddenIndices.Contains(i)) next.Add(i);
            }
            SelectedIndices.Clear();
            foreach (int i in next) SelectedIndices.Add(i);
        }

        public void RestorePrevious()
        {
            var current = SelectedIndices.ToList();
            SelectedIndices.Clear();
            foreach (int i in PreviousSelection) SelectedIndices.Add(i);
            PreviousSelection.Clear();
            PreviousSelection.AddRange(current);
        }

        public void IsolateSelected(int totalCount)
        {
            if (SelectedIndices.Count == 0) return;
            for (int i = 0; i < totalCount; i++)
            {
                if (!SelectedIndices.Contains(i)) HiddenIndices.Add(i);
            }
        }

        public void HideSelected()
        {
            foreach (int i in SelectedIndices) HiddenIndices.Add(i);
            SelectedIndices.Clear();
        }

        public void UnisolateAll() => HiddenIndices.Clear();

        public void Clear()
        {
            SavePrevious();
            SelectedIndices.Clear();
        }

        private void SavePrevious()
        {
            if (SelectedIndices.Count > 0)
            {
                PreviousSelection.Clear();
                PreviousSelection.AddRange(SelectedIndices);
            }
        }
    }

    public sealed class HighlightManager
    {
        public bool PreselectionEnabled { get; set; } = true;
        public bool SelectionHighlightEnabled { get; set; } = true;
        public int HoveredIndex { get; set; } = -1;
    }

    public sealed class VisualStyleManager
    {
        public AcGiVisualStyleCLI CurrentStyle { get; private set; } = new(AcGiVisualStyleTypeCLI.ShadedWithEdges);
        public bool ShowLineweights { get; set; } = true;
        public bool AntiAliasing { get; set; } = true;

        public void SetStyle(GsVisualStyle style)
        {
            CurrentStyle = AcGiVisualStyleCLI.FromGsVisualStyle(style);
        }
    }

    public sealed class DisplaySettingsManager
    {
        public bool GridEnabled { get; set; } = true;
        public bool SnapEnabled { get; set; } = false;
        public bool OrthoEnabled { get; set; } = false;
        public bool PolarEnabled { get; set; } = false;
        public bool OsnapEnabled { get; set; } = true;
        public bool Osnap3DEnabled { get; set; } = true;
        public bool OtrackEnabled { get; set; } = false;
        public bool DynamicInputEnabled { get; set; } = true;
        public bool DynamicUcsEnabled { get; set; } = true;
        public bool ViewCubeVisible { get; set; } = true;
        public double ViewCubeOpacity { get; set; } = 0.5;   // AutoCAD: ViewCube mo ~50% khi khong dung
        public bool AutoLodEnabled { get; set; } = true;
        public bool LodDebugColors { get; set; } = false;
        public int CrosshairSize { get; set; } = 16;

        public void ResetDefaults()
        {
            GridEnabled = true;
            SnapEnabled = false;
            OrthoEnabled = false;
            PolarEnabled = false;
            OsnapEnabled = true;
            Osnap3DEnabled = true;
            OtrackEnabled = false;
            DynamicInputEnabled = true;
            DynamicUcsEnabled = true;
            ViewCubeVisible = true;
            ViewCubeOpacity = 0.5;
            AutoLodEnabled = true;
            LodDebugColors = false;
            CrosshairSize = 16;
        }
    }

    public sealed class LayerManager
    {
        public AcDbLayerTableCLI Table { get; } = new();
        public List<AcDbLayerTableRecordCLI> OrderedLayers { get; } = new();

        internal byte[] BuildHiddenNodeMask(IReadOnlyList<string> nodeLayers, IReadOnlySet<int> individuallyHidden)
        {
            var hiddenLayers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var layer in OrderedLayers)
                if (layer.IsOff || layer.IsFrozen)
                    hiddenLayers.Add(layer.Name);

            var mask = new byte[nodeLayers.Count];
            if (hiddenLayers.Count > 0)
                for (int i = 0; i < mask.Length; ++i)
                    if (hiddenLayers.Contains(nodeLayers[i]))
                        mask[i] = 1;
            foreach (int index in individuallyHidden)
                if ((uint)index < (uint)mask.Length)
                    mask[index] = 1;
            return mask;
        }
        public string CurrentLayer { get; private set; } = "0";
        public bool LayerEvalEnabled { get; set; } = true;
        private readonly Dictionary<string, bool> _preIsolateOffState = new(StringComparer.OrdinalIgnoreCase);

        public LayerManager()
        {
            OrderedLayers.Add(AddOrUpdate("0", 7));
            AddOrUpdate("3D_SOLIDS", 4);
            AddOrUpdate("CUT_OUTER", 1);
            AddOrUpdate("DIMENSIONS", 3);
            AddOrUpdate("ANNOTATIONS", 2);
        }

        public AcDbLayerTableRecordCLI AddOrUpdate(string name, int colorIndex = 7)
        {
            var existing = Table.GetAt(name);
            if (existing != null)
            {
                existing.ColorIndex = colorIndex;
                return existing;
            }
            var rec = new AcDbLayerTableRecordCLI(name, colorIndex);
            Table.Add(rec);
            OrderedLayers.Add(rec);
            return rec;
        }

        public bool SetCurrent(string name)
        {
            if (!Table.Has(name)) return false;
            CurrentLayer = name;
            return true;
        }

        public bool DeleteLayer(string name)
        {
            if (string.Equals(name, "0", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(name, CurrentLayer, StringComparison.OrdinalIgnoreCase))
                return false;
            int idx = OrderedLayers.FindIndex(l => string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
            if (idx < 0) return false;
            OrderedLayers.RemoveAt(idx);
            return true;
        }

        public void IsolateLayer(string name) => IsolateLayers(new[] { name });

        public void IsolateLayers(IEnumerable<string> keepNames)
        {
            var keep = new HashSet<string>(keepNames, StringComparer.OrdinalIgnoreCase);
            _preIsolateOffState.Clear();
            foreach (var l in OrderedLayers)
            {
                _preIsolateOffState[l.Name] = l.IsOff;
                l.IsOff = !keep.Contains(l.Name);
            }
        }

        public bool UnisolateLayers()
        {
            if (_preIsolateOffState.Count == 0) return false;
            foreach (var l in OrderedLayers)
            {
                if (_preIsolateOffState.TryGetValue(l.Name, out bool wasOff))
                    l.IsOff = wasOff;
            }
            _preIsolateOffState.Clear();
            return true;
        }

        public int FreezeLayers(IEnumerable<string> names)
        {
            int count = 0;
            var set = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase);
            foreach (var l in OrderedLayers)
            {
                if (set.Contains(l.Name) && !string.Equals(l.Name, CurrentLayer, StringComparison.OrdinalIgnoreCase))
                {
                    l.IsFrozen = true;
                    count++;
                }
            }
            return count;
        }

        public void ThawAllLayers()
        {
            foreach (var l in OrderedLayers) l.IsFrozen = false;
        }

        public int TurnOffLayers(IEnumerable<string> names)
        {
            int count = 0;
            var set = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase);
            foreach (var l in OrderedLayers)
            {
                if (set.Contains(l.Name)) { l.IsOff = true; count++; }
            }
            return count;
        }

        public void AllLayersOn()
        {
            foreach (var l in OrderedLayers) l.IsOff = false;
        }

        public int SetLocked(IEnumerable<string> names, bool locked)
        {
            int count = 0;
            var set = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase);
            foreach (var l in OrderedLayers)
            {
                if (set.Contains(l.Name)) { l.IsLocked = locked; count++; }
            }
            return count;
        }
    }

    public sealed class UcsManager
    {
        public string CurrentUcsName { get; set; } = "WCS";
        public bool ShowUcsIcon { get; set; } = true;
        public Vec3CLI Origin { get; set; } = new() { X = 0, Y = 0, Z = 0 };
        public List<string> SavedUcs { get; } = new() { "WCS", "Top", "Front", "Right" };

        public void SetWorld()
        {
            CurrentUcsName = "WCS";
            Origin = new Vec3CLI { X = 0, Y = 0, Z = 0 };
        }
    }

    public sealed class WorkspaceManager
    {
        public string ActiveWorkspace { get; set; } = "3D Modeling";
        public bool CleanScreen { get; set; } = false;
        public bool ShowFeatureTree { get; set; } = true;
        public bool ShowProperties { get; set; } = true;
        public bool ShowCommandLine { get; set; } = true;
        public bool ShowRibbon { get; set; } = true;
    }

    public sealed class CommandManager
    {
        private readonly Dictionary<string, string> _aliases = new(StringComparer.OrdinalIgnoreCase)
        {
            ["L"] = "LINE",
            ["LA"] = "LAYER",
            ["PL"] = "PLINE",
            ["C"] = "CIRCLE",
            ["A"] = "ARC",
            ["REC"] = "RECT",
            ["RECTANG"] = "RECT",
            ["POL"] = "POLYGON",
            ["EL"] = "ELLIPSE",
            ["M"] = "MOVE",
            ["CO"] = "COPY",
            ["CP"] = "COPY",
            ["RO"] = "ROTATE",
            ["MI"] = "MIRROR",
            ["AR"] = "ARRAY",
            ["ARRAYRECT"] = "ARRAY",
            ["SC"] = "SCALE",
            ["O"] = "OFFSET",
            ["H"] = "HATCH",
            ["TR"] = "TRIM",
            ["EX"] = "EXTEND",
            ["F"] = "FILLET",
            ["CHA"] = "CHAMFER",
            ["X"] = "EXPLODE",
            ["MA"] = "MATCHPROP",
            ["E"] = "ERASE",
            ["U"] = "UNDO",
            ["P"] = "PAN",
            ["Z"] = "ZOOM",
            ["ZE"] = "ZOOM",
            ["3DO"] = "ORBIT",
            ["PR"] = "PROPERTIES",
            ["CH"] = "PROPERTIES",
            ["MO"] = "PROPERTIES",
            ["D"] = "DIMSTYLE",
            ["DLI"] = "DIMLINEAR",
            ["DAL"] = "DIMALIGNED",
            ["DRA"] = "DIMRADIUS",
            ["MT"] = "MTEXT",
            ["T"] = "MTEXT",
            ["DT"] = "TEXT",
            ["B"] = "BLOCK",
            ["I"] = "INSERT",
            ["W"] = "WBLOCK",
            ["XR"] = "XREF",
            ["PU"] = "PURGE",
            ["UN"] = "UNITS",
            ["OP"] = "OPTIONS",
            ["VS"] = "VSCURRENT",
            ["HI"] = "HIDEOBJECTS",
            ["ISO"] = "ISOLATEOBJECTS",
            ["UNISO"] = "UNISOLATEOBJECTS",
            ["QS"] = "QSELECT",
            ["RE"] = "REGEN"
        };

        public List<string> History { get; } = new();
        public string LastCommand { get; private set; } = "BOX";

        public string ResolveCommand(string raw)
        {
            string cmd = CommandLineCLI.ResolveAlias(raw ?? "");
            if (string.IsNullOrEmpty(cmd)) return "";
            History.Add(cmd);
            LastCommand = cmd;
            return cmd;
        }
    }
}
