using System;
using System.Collections.Generic;
using System.Globalization;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Presentation
{
    public enum InteractiveCommandKind
    {
        None,
        Line,
        Polyline,
        Circle,
        Rectangle,
        Arc,
        Polygon,
        Ellipse,
        MText,
        Move,
        Copy,
        Rotate,
        Mirror,
        Scale,
        Array,
        Offset,
        Fillet,
        Chamfer,
        Trim,
        Extend,
        MatchProp,
        DimLinear,
        DimAligned,
        Zoom,
        Box
    }

    public enum PlineArcSubMode
    {
        None,
        AwaitingAngle,
        AngleEndpoint,
        AwaitingCenter,
        CenterEndpoint,
        AwaitingDirection,
        DirectionEndpoint,
        AwaitingRadius,
        RadiusEndpoint,
        AwaitingSecondPt,
        SecondPtEndpoint
    }

    public enum ArcInputMode
    {
        ThreePoint,
        CenterFirst,
        CenterAfterStart,
        EndAfterStart,
        EndAfterStartAwaitingRadius
    }

    public enum BoxSubMode
    {
        None,
        CubeLength,
        LengthValue,
        WidthValue,
        TwoPointFirst,
        TwoPointSecond
    }

    public sealed class InteractiveCommandSession
    {
        public InteractiveCommandKind ActiveCommand { get; private set; } = InteractiveCommandKind.None;
        public bool IsActive => ActiveCommand != InteractiveCommandKind.None;
        public List<Vec3CLI> Points { get; } = new();
        public bool CircleDiameterMode { get; set; }
        public ArcInputMode ArcMode { get; set; } = ArcInputMode.ThreePoint;
        public bool BoxCenterMode { get; set; }
        public BoxSubMode BoxSubMode { get; set; } = BoxSubMode.None;
        public double BoxLength { get; set; }
        public bool MirrorAwaitingEraseConfirm { get; set; }
        public List<double> PlineBulges { get; } = new();
        public bool PlineArcMode { get; set; }
        public PlineArcSubMode PlineArcSubMode { get; set; } = PlineArcSubMode.None;
        public double PlineArcParamScalar { get; set; }
        public Vec3CLI PlineArcParamPoint { get; set; }
        public double PlineWidth { get; set; }
        public bool PlineAwaitingWidth { get; set; }
        public bool PlineAwaitingHalfwidth { get; set; }
        public bool PlineAwaitingLength { get; set; }
        public int PolygonSides { get; set; } = 6;
        public bool PolygonHasSides { get; set; }
        public bool PolygonCircumscribed { get; set; }
        public bool PolygonHasOption { get; set; }
        public bool MTextAwaitingText { get; set; }
        public double OffsetDistance { get; set; } = 10.0;
        public bool OffsetHasDistance { get; set; }
        public AcDbEntityCLI? OffsetSourceEntity { get; set; }

        public double FilletRadius { get; set; } = 5.0;
        public bool FilletAwaitingRadius { get; set; }

        public double ChamferDist1 { get; set; } = 5.0;
        public double ChamferDist2 { get; set; } = 5.0;
        public bool ChamferAwaitingDistances { get; set; }
        public IReadOnlyList<(CadMeshCLI Mesh, float Ox, float Oy, float Oz)>? TransformPreviewItems { get; set; }

        public string CurrentPrompt { get; private set; } = string.Empty;
        public CadJig? ActiveJig { get; private set; }

        public Vec3CLI? CurrentBasePoint => Points.Count > 0 ? Points[^1] : null;

        public void Start(InteractiveCommandKind kind, int selectedCount = 0)
        {
            ActiveCommand = kind;
            Points.Clear();
            PlineBulges.Clear();
            PlineArcMode = false;
            PlineArcSubMode = PlineArcSubMode.None;
            PlineArcParamScalar = 0;
            PlineArcParamPoint = new Vec3CLI();
            PlineAwaitingWidth = false;
            PlineAwaitingHalfwidth = false;
            PlineAwaitingLength = false;
            CircleDiameterMode = false;
            ArcMode = ArcInputMode.ThreePoint;
            BoxCenterMode = false;
            BoxSubMode = BoxSubMode.None;
            BoxLength = 0;
            MirrorAwaitingEraseConfirm = false;
            PolygonHasSides = false;
            PolygonHasOption = false;
            MTextAwaitingText = false;
            OffsetHasDistance = false;
            OffsetSourceEntity = null;
            FilletAwaitingRadius = false;
            ChamferAwaitingDistances = false;
            TransformPreviewItems = null;
            ActiveJig = null;
            CurrentPrompt = kind switch
            {
                InteractiveCommandKind.Line => "LINE Specify first point:",
                InteractiveCommandKind.Polyline => "PLINE Specify start point:",
                InteractiveCommandKind.Circle => "CIRCLE Specify center point for circle:",
                InteractiveCommandKind.Rectangle => "RECTANG Specify first corner point:",
                InteractiveCommandKind.Arc => "ARC Specify start point of arc or [Center]:",
                InteractiveCommandKind.Polygon => $"POLYGON Enter number of sides <{PolygonSides}>:",
                InteractiveCommandKind.Ellipse => "ELLIPSE Specify axis endpoint of ellipse:",
                InteractiveCommandKind.MText => "MTEXT Specify first corner:",
                InteractiveCommandKind.Move => $"MOVE ({selectedCount} found) Specify base point:",
                InteractiveCommandKind.Copy => $"COPY ({selectedCount} found) Specify base point:",
                InteractiveCommandKind.Rotate => $"ROTATE ({selectedCount} found) Specify base point:",
                InteractiveCommandKind.Mirror => $"MIRROR ({selectedCount} found) Specify first point of mirror line:",
                InteractiveCommandKind.Scale => $"SCALE ({selectedCount} found) Specify base point:",
                InteractiveCommandKind.Array => $"ARRAYRECT ({selectedCount} found) Enter rows,columns (e.g. 2,3) or Enter for 2x3:",
                InteractiveCommandKind.Offset => $"OFFSET Specify offset distance <{OffsetDistance:F1}>:",
                InteractiveCommandKind.Fillet => $"FILLET (R={FilletRadius:F1}) Click near corner or [Radius]:",
                InteractiveCommandKind.Chamfer => $"CHAMFER (D1={ChamferDist1:F1}, D2={ChamferDist2:F1}) Click near corner or [Distance]:",
                InteractiveCommandKind.Trim => "TRIM Click line segment to trim (Enter/Esc to finish):",
                InteractiveCommandKind.Extend => "EXTEND Click near line end to extend (Enter/Esc to finish):",
                InteractiveCommandKind.MatchProp => "MATCHPROP Select destination object(s) or Enter to finish:",
                InteractiveCommandKind.DimLinear => "DIMLINEAR Specify first extension line origin:",
                InteractiveCommandKind.DimAligned => "DIMALIGNED Specify first extension line origin:",
                InteractiveCommandKind.Zoom => "ZOOM Specify corner of window, or [Extents/In/Out] <Extents>:",
                InteractiveCommandKind.Box => "BOX Specify first corner or [Center]:",
                _ => string.Empty
            };
        }

        public void Cancel()
        {
            ActiveCommand = InteractiveCommandKind.None;
            Points.Clear();
            PlineBulges.Clear();
            PlineArcMode = false;
            PlineArcSubMode = PlineArcSubMode.None;
            PlineArcParamScalar = 0;
            PlineArcParamPoint = new Vec3CLI();
            PlineAwaitingWidth = false;
            PlineAwaitingHalfwidth = false;
            PlineAwaitingLength = false;
            CircleDiameterMode = false;
            ArcMode = ArcInputMode.ThreePoint;
            BoxCenterMode = false;
            BoxSubMode = BoxSubMode.None;
            BoxLength = 0;
            MirrorAwaitingEraseConfirm = false;
            PolygonHasSides = false;
            PolygonHasOption = false;
            MTextAwaitingText = false;
            OffsetHasDistance = false;
            OffsetSourceEntity = null;
            FilletAwaitingRadius = false;
            ChamferAwaitingDistances = false;
            TransformPreviewItems = null;
            ActiveJig = null;
            CurrentPrompt = string.Empty;
        }

        public void RefreshJig()
        {
            CurrentPrompt = GetNextPrompt();

            if (!IsActive)
            {
                ActiveJig = null;
                return;
            }

            if (ActiveCommand == InteractiveCommandKind.Offset)
            {
                ActiveJig = (OffsetHasDistance && OffsetSourceEntity != null)
                    ? new OffsetJig(OffsetSourceEntity, OffsetDistance)
                    : null;
                return;
            }

            if (Points.Count == 0)
            {
                ActiveJig = null;
                return;
            }

            ActiveJig = ActiveCommand switch
            {
                InteractiveCommandKind.Line => new LineJig(Points[^1]),
                InteractiveCommandKind.Polyline => new PolylineJig(
                    Points, PlineBulges, PlineArcMode, PlineArcSubMode, PlineArcParamScalar, PlineArcParamPoint,
                    freezePreview: PlineAwaitingWidth || PlineAwaitingHalfwidth || PlineAwaitingLength ||
                                   PlineArcSubMode is PlineArcSubMode.AwaitingAngle or PlineArcSubMode.AwaitingRadius),
                InteractiveCommandKind.Circle => new CircleJig(Points[0]) { DiameterMode = CircleDiameterMode },
                InteractiveCommandKind.Rectangle => new RectangleJig(Points[0]),
                InteractiveCommandKind.Box => Points.Count == 1
                    ? (BoxSubMode is BoxSubMode.LengthValue or BoxSubMode.WidthValue
                        ? new LineJig(Points[0])
                        : new BoxJig(Points[0], null, BoxCenterMode, BoxSubMode == BoxSubMode.CubeLength))
                    : new BoxJig(Points[0], Points[1], BoxCenterMode, false),
                InteractiveCommandKind.Zoom => new RectangleJig(Points[0]),
                InteractiveCommandKind.MText => MTextAwaitingText ? null : new RectangleJig(Points[0]),
                InteractiveCommandKind.Arc => Points.Count == 1
                    ? new ArcJig(Points[0], null, ArcMode)
                    : new ArcJig(Points[0], Points[1], ArcMode),
                InteractiveCommandKind.Polygon => PolygonHasOption
                    ? new PolygonJig(Points[0], PolygonSides, PolygonCircumscribed)
                    : null,
                InteractiveCommandKind.Ellipse => Points.Count == 1
                    ? new LineJig(Points[0])
                    : new EllipseJig(Points[0], Points[1]),
                InteractiveCommandKind.DimLinear => Points.Count == 1
                    ? new LineJig(Points[0])
                    : new DimPreviewJig("Linear", Points[0], Points[1]),
                InteractiveCommandKind.DimAligned => Points.Count == 1
                    ? new LineJig(Points[0])
                    : new DimPreviewJig("Aligned", Points[0], Points[1]),
                InteractiveCommandKind.Move or
                InteractiveCommandKind.Copy => (TransformPreviewItems != null && TransformPreviewItems.Count > 0)
                    ? new TransformPreviewJig(Points[0], TransformPreviewItems)
                    : new RubberBandJig(Points[0]),
                InteractiveCommandKind.Rotate or
                InteractiveCommandKind.Mirror or
                InteractiveCommandKind.Scale => MirrorAwaitingEraseConfirm ? null : new RubberBandJig(Points[0]),
                _ => null
            };
        }

        public static Vec3CLI ApplyOrtho(Vec3CLI basePt, Vec3CLI rawPt)
        {
            double dx = rawPt.X - basePt.X;
            double dy = rawPt.Y - basePt.Y;
            if (Math.Abs(dx) >= Math.Abs(dy))
                return new Vec3CLI { X = rawPt.X, Y = basePt.Y, Z = basePt.Z };
            return new Vec3CLI { X = basePt.X, Y = rawPt.Y, Z = basePt.Z };
        }

        public static bool TryParsePoint(string input, out Vec3CLI pt)
        {
            pt = new Vec3CLI();
            if (string.IsNullOrWhiteSpace(input)) return false;

            var parts = input.Split(new[] { ',', ';' }, StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length < 2 || parts.Length > 3) return false;

            if (!double.TryParse(parts[0], NumberStyles.Float, CultureInfo.InvariantCulture, out double x)) return false;
            if (!double.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out double y)) return false;
            double z = 0;
            if (parts.Length == 3 && !double.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out z)) return false;

            pt = new Vec3CLI { X = (float)x, Y = (float)y, Z = (float)z };
            return true;
        }

        public static bool TryResolvePointInput(
            string input,
            Vec3CLI? basePoint,
            Vec3CLI cursorPoint,
            bool orthoEnabled,
            out Vec3CLI resolvedPoint)
        {
            resolvedPoint = new Vec3CLI();
            if (string.IsNullOrWhiteSpace(input)) return false;

            string trimmed = input.Trim();
            if (trimmed.StartsWith("@", StringComparison.Ordinal))
            {
                Vec3CLI origin = basePoint ?? new Vec3CLI();
                string body = trimmed.Substring(1).Trim();

                int ltIdx = body.IndexOf('<');
                if (ltIdx > 0)
                {
                    string distStr = body.Substring(0, ltIdx).Trim();
                    string angStr = body.Substring(ltIdx + 1).Trim();
                    if (double.TryParse(distStr, NumberStyles.Float, CultureInfo.InvariantCulture, out double dist) &&
                        double.TryParse(angStr, NumberStyles.Float, CultureInfo.InvariantCulture, out double angDeg))
                    {
                        double rad = angDeg * Math.PI / 180.0;
                        resolvedPoint = new Vec3CLI
                        {
                            X = (float)(origin.X + dist * Math.Cos(rad)),
                            Y = (float)(origin.Y + dist * Math.Sin(rad)),
                            Z = origin.Z
                        };
                        return true;
                    }
                    return false;
                }

                if (TryParsePoint(body, out var delta))
                {
                    resolvedPoint = new Vec3CLI
                    {
                        X = origin.X + delta.X,
                        Y = origin.Y + delta.Y,
                        Z = origin.Z + delta.Z
                    };
                    return true;
                }
                return false;
            }

            if (TryParsePoint(trimmed, out resolvedPoint))
                return true;

            if (basePoint.HasValue && TryParseScalar(trimmed, out double directDist))
            {
                Vec3CLI bp = basePoint.Value;
                Vec3CLI target = orthoEnabled ? ApplyOrtho(bp, cursorPoint) : cursorPoint;
                double dx = target.X - bp.X;
                double dy = target.Y - bp.Y;
                double dz = target.Z - bp.Z;
                double len = Math.Sqrt(dx * dx + dy * dy + dz * dz);
                if (len < 1e-6) { dx = 1; dy = 0; dz = 0; len = 1; }
                double scale = directDist / len;
                resolvedPoint = new Vec3CLI
                {
                    X = (float)(bp.X + dx * scale),
                    Y = (float)(bp.Y + dy * scale),
                    Z = (float)(bp.Z + dz * scale)
                };
                return true;
            }

            return false;
        }

        public static bool TryParseScalar(string input, out double value)
        {
            return double.TryParse(input.Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out value);
        }

        public static double Distance(Vec3CLI a, Vec3CLI b)
        {
            double dx = b.X - a.X;
            double dy = b.Y - a.Y;
            double dz = b.Z - a.Z;
            return Math.Sqrt(dx * dx + dy * dy + dz * dz);
        }

        public IReadOnlyList<(string Label, string Keyword)> GetActiveKeywords()
        {
            var list = new List<(string, string)>();
            switch (ActiveCommand)
            {
                case InteractiveCommandKind.Line:
                    if (Points.Count >= 3) list.Add(("Close", "C"));
                    if (Points.Count >= 1) list.Add(("Undo", "U"));
                    break;
                case InteractiveCommandKind.Polyline:
                    if (PlineArcMode)
                    {
                        list.Add(("Angle", "A"));
                        list.Add(("CEnter", "CE"));
                        if (Points.Count >= 2) list.Add(("CLose", "CL"));
                        list.Add(("Direction", "D"));
                        list.Add(("Halfwidth", "H"));
                        list.Add(("Line", "L"));
                        list.Add(("Radius", "R"));
                        list.Add(("Second pt", "S"));
                        if (Points.Count >= 1) list.Add(("Undo", "U"));
                        list.Add(("Width", "W"));
                    }
                    else if (Points.Count >= 1)
                    {
                        list.Add(("Arc", "A"));
                        if (Points.Count >= 2) list.Add(("Close", "C"));
                        list.Add(("Halfwidth", "H"));
                        list.Add(("Length", "LEN"));
                        list.Add(("Undo", "U"));
                        list.Add(("Width", "W"));
                    }
                    break;
                case InteractiveCommandKind.Circle:
                    if (Points.Count == 1 && !CircleDiameterMode) list.Add(("Diameter", "D"));
                    break;
                case InteractiveCommandKind.Arc:
                    if (Points.Count == 0 && ArcMode == ArcInputMode.ThreePoint)
                    {
                        list.Add(("Center", "C"));
                    }
                    else if (Points.Count == 1 && ArcMode == ArcInputMode.ThreePoint)
                    {
                        list.Add(("Center", "C"));
                        list.Add(("End", "E"));
                    }
                    else if (Points.Count == 2 && ArcMode == ArcInputMode.EndAfterStart)
                    {
                        list.Add(("Radius", "R"));
                    }
                    break;
                case InteractiveCommandKind.Polygon:
                    if (Points.Count == 1 && !PolygonHasOption)
                    {
                        list.Add(("Inscribed", "I"));
                        list.Add(("Circumscribed", "C"));
                    }
                    break;
                case InteractiveCommandKind.Copy:
                    if (Points.Count >= 1) list.Add(("Exit", ""));
                    break;
                case InteractiveCommandKind.Mirror:
                    if (MirrorAwaitingEraseConfirm)
                    {
                        list.Add(("Yes", "Y"));
                        list.Add(("No", "N"));
                    }
                    break;
                case InteractiveCommandKind.Fillet:
                    if (!FilletAwaitingRadius) list.Add(("Radius", "R"));
                    break;
                case InteractiveCommandKind.Chamfer:
                    if (!ChamferAwaitingDistances) list.Add(("Distance", "D"));
                    break;
                case InteractiveCommandKind.Zoom:
                    if (Points.Count == 0)
                    {
                        list.Add(("Extents", "E"));
                        list.Add(("Window", "W"));
                        list.Add(("In", "I"));
                        list.Add(("Out", "O"));
                    }
                    break;
                case InteractiveCommandKind.Box:
                    if (Points.Count == 0 && !BoxCenterMode)
                    {
                        list.Add(("Center", "C"));
                    }
                    else if (Points.Count == 1 && BoxSubMode == BoxSubMode.None)
                    {
                        list.Add(("Cube", "C"));
                        list.Add(("Length", "L"));
                    }
                    else if (Points.Count == 2 && BoxSubMode == BoxSubMode.None)
                    {
                        list.Add(("2Point", "2P"));
                    }
                    break;
            }
            return list;
        }

        public string GetNextPrompt()
        {
            return ActiveCommand switch
            {
                InteractiveCommandKind.Line => Points.Count == 0
                    ? "LINE Specify first point:"
                    : (Points.Count == 1 ? "LINE Specify next point or [Undo]:" : "LINE Specify next point or [Close/Undo]:"),
                InteractiveCommandKind.Polyline => PlineAwaitingWidth
                    ? $"PLINE Specify line width <{PlineWidth:F4}>:"
                    : (PlineAwaitingHalfwidth
                        ? $"PLINE Specify half-width <{PlineWidth * 0.5:F4}>:"
                        : (PlineAwaitingLength
                            ? "PLINE Specify length of segment:"
                            : (Points.Count == 0
                                ? "PLINE Specify start point:"
                                : (PlineArcMode
                                    ? PlineArcSubMode switch
                                    {
                                        PlineArcSubMode.AwaitingAngle => "PLINE Specify included angle:",
                                        PlineArcSubMode.AngleEndpoint => "PLINE Specify endpoint of arc (with included angle):",
                                        PlineArcSubMode.AwaitingCenter => "PLINE Specify center point of arc:",
                                        PlineArcSubMode.CenterEndpoint => "PLINE Specify endpoint of arc (around center):",
                                        PlineArcSubMode.AwaitingDirection => "PLINE Specify tangent direction for start point of arc:",
                                        PlineArcSubMode.DirectionEndpoint => "PLINE Specify endpoint of arc:",
                                        PlineArcSubMode.AwaitingRadius => "PLINE Specify radius of arc:",
                                        PlineArcSubMode.RadiusEndpoint => "PLINE Specify endpoint of arc (with radius):",
                                        PlineArcSubMode.AwaitingSecondPt => "PLINE Specify second point on arc:",
                                        PlineArcSubMode.SecondPtEndpoint => "PLINE Specify end point of arc:",
                                        _ => Points.Count >= 2
                                            ? "PLINE Specify endpoint of arc (hold Ctrl to switch direction) or [Angle/CEnter/CLose/Direction/Halfwidth/Line/Radius/Second pt/Undo/Width]:"
                                            : "PLINE Specify endpoint of arc (hold Ctrl to switch direction) or [Angle/CEnter/Direction/Halfwidth/Line/Radius/Second pt/Undo/Width]:"
                                    }
                                    : (Points.Count >= 2 ? "PLINE Specify next point or [Arc/Close/Halfwidth/Length/Undo/Width]:" : "PLINE Specify next point or [Arc/Halfwidth/Length/Undo/Width]:"))))),
                InteractiveCommandKind.Circle => Points.Count == 0
                    ? "CIRCLE Specify center point for circle:"
                    : (CircleDiameterMode ? "CIRCLE Specify diameter of circle:" : "CIRCLE Specify radius of circle or [Diameter]:"),
                InteractiveCommandKind.Rectangle => Points.Count == 0
                    ? "RECTANG Specify first corner point:"
                    : "RECTANG Specify other corner point (or @X,Y):",
                InteractiveCommandKind.Box => Points.Count switch
                {
                    0 => BoxCenterMode
                        ? "BOX Specify center:"
                        : "BOX Specify first corner or [Center]:",
                    1 => BoxSubMode switch
                    {
                        BoxSubMode.CubeLength => "BOX Specify length:",
                        BoxSubMode.LengthValue => "BOX Specify length:",
                        BoxSubMode.WidthValue => "BOX Specify width:",
                        _ => "BOX Specify other corner or [Cube/Length]:"
                    },
                    _ => BoxSubMode switch
                    {
                        BoxSubMode.TwoPointFirst => "BOX Specify first point:",
                        BoxSubMode.TwoPointSecond => "BOX Specify second point:",
                        _ => "BOX Specify height or [2Point]:"
                    }
                },
                InteractiveCommandKind.Arc => Points.Count switch
                {
                    0 => ArcMode == ArcInputMode.CenterFirst
                        ? "ARC Specify center point of arc:"
                        : "ARC Specify start point of arc or [Center]:",
                    1 => ArcMode switch
                    {
                        ArcInputMode.CenterFirst => "ARC Specify start point of arc:",
                        ArcInputMode.CenterAfterStart => "ARC Specify center point of arc:",
                        ArcInputMode.EndAfterStart => "ARC Specify end point of arc:",
                        _ => "ARC Specify second point of arc or [Center/End]:"
                    },
                    _ => ArcMode switch
                    {
                        ArcInputMode.CenterFirst or ArcInputMode.CenterAfterStart
                            => "ARC Specify end point of arc (hold Ctrl to switch direction):",
                        ArcInputMode.EndAfterStart
                            => "ARC Specify center point of arc or [Radius] (hold Ctrl to switch direction):",
                        ArcInputMode.EndAfterStartAwaitingRadius
                            => "ARC Specify radius of arc (hold Ctrl to switch direction):",
                        _ => "ARC Specify end point of arc:"
                    }
                },
                InteractiveCommandKind.Polygon => !PolygonHasSides
                    ? $"POLYGON Enter number of sides <{PolygonSides}>:"
                    : (Points.Count == 0
                        ? "POLYGON Specify center of polygon:"
                        : (!PolygonHasOption
                            ? "POLYGON Enter an option [Inscribed/Circumscribed] <I>:"
                            : "POLYGON Specify radius of circle:")),
                InteractiveCommandKind.Ellipse => Points.Count switch
                {
                    0 => "ELLIPSE Specify axis endpoint of ellipse:",
                    1 => "ELLIPSE Specify other endpoint of axis:",
                    _ => "ELLIPSE Specify distance to other axis:"
                },
                InteractiveCommandKind.MText => MTextAwaitingText
                    ? "MTEXT Enter text content:"
                    : (Points.Count == 0 ? "MTEXT Specify first corner:" : "MTEXT Specify opposite corner:"),
                InteractiveCommandKind.Move => Points.Count == 0
                    ? "MOVE Specify base point:"
                    : "MOVE Specify second point:",
                InteractiveCommandKind.Copy => Points.Count == 0
                    ? "COPY Specify base point:"
                    : "COPY Specify second point or [Exit]:",
                InteractiveCommandKind.Rotate => Points.Count == 0
                    ? "ROTATE Specify base point:"
                    : "ROTATE Specify rotation angle (deg) or pick point:",
                InteractiveCommandKind.Mirror => MirrorAwaitingEraseConfirm
                    ? "MIRROR Erase source objects? [Yes/No] <N>:"
                    : (Points.Count == 0 ? "MIRROR Specify first point of mirror line:" : "MIRROR Specify second point of mirror line:"),
                InteractiveCommandKind.Scale => Points.Count == 0
                    ? "SCALE Specify base point:"
                    : "SCALE Specify scale factor (e.g. 2 or 0.5):",
                InteractiveCommandKind.Array => "ARRAYRECT Enter rows,columns (e.g. 2,3):",
                InteractiveCommandKind.Offset => !OffsetHasDistance
                    ? $"OFFSET Specify offset distance <{OffsetDistance:F1}>:"
                    : "OFFSET Specify point on side to offset:",
                InteractiveCommandKind.Fillet => FilletAwaitingRadius
                    ? $"FILLET Specify fillet radius <{FilletRadius:F1}>:"
                    : $"FILLET (R={FilletRadius:F1}) Click near corner or [Radius]:",
                InteractiveCommandKind.Chamfer => ChamferAwaitingDistances
                    ? $"CHAMFER Specify chamfer distances <{ChamferDist1:F1},{ChamferDist2:F1}>:"
                    : $"CHAMFER (D1={ChamferDist1:F1}, D2={ChamferDist2:F1}) Click near corner or [Distance]:",
                InteractiveCommandKind.Trim => "TRIM Click line segment to trim (Enter/Esc to finish):",
                InteractiveCommandKind.Extend => "EXTEND Click near line end to extend (Enter/Esc to finish):",
                InteractiveCommandKind.MatchProp => "MATCHPROP Click destination object or Enter to finish:",
                InteractiveCommandKind.DimLinear => Points.Count switch
                {
                    0 => "DIMLINEAR Specify first extension line origin:",
                    1 => "DIMLINEAR Specify second extension line origin:",
                    _ => "DIMLINEAR Specify dimension line location:"
                },
                InteractiveCommandKind.DimAligned => Points.Count switch
                {
                    0 => "DIMALIGNED Specify first extension line origin:",
                    1 => "DIMALIGNED Specify second extension line origin:",
                    _ => "DIMALIGNED Specify dimension line location:"
                },
                InteractiveCommandKind.Zoom => Points.Count == 0
                    ? "ZOOM Specify corner of window, or [Extents/In/Out] <Extents>:"
                    : "ZOOM Specify opposite corner:",
                _ => string.Empty
            };
        }
    }
}
