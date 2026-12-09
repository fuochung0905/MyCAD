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

    public enum CircleInputMode
    {
        CenterRadius,
        TwoPoint,
        ThreePoint
    }

    public enum RectSubMode
    {
        None,
        AwaitingFillet,
        AwaitingChamfer1,
        AwaitingChamfer2,
        AwaitingLength,
        AwaitingWidth,
        DimensionsCorner
    }

    public enum RefTransformSubMode
    {
        None,
        AwaitingRef1,
        AwaitingRef2,
        AwaitingNewTarget
    }

    public sealed class InteractiveCommandSession
    {
        public InteractiveCommandKind ActiveCommand { get; private set; } = InteractiveCommandKind.None;
        public bool IsActive => ActiveCommand != InteractiveCommandKind.None;
        public List<Vec3CLI> Points { get; } = new();
        public bool CircleDiameterMode { get; set; }
        public CircleInputMode CircleMode { get; set; } = CircleInputMode.CenterRadius;
        public RectSubMode RectSubMode { get; set; } = RectSubMode.None;
        public double RectFilletRadius { get; set; }
        public double RectChamferD1 { get; set; }
        public double RectChamferD2 { get; set; }
        public double RectLength { get; set; }
        public double RectWidth { get; set; }
        public bool EllipseCenterMode { get; set; }
        public RefTransformSubMode RotateSubMode { get; set; } = RefTransformSubMode.None;
        public double RotateRefAngle { get; set; }
        public RefTransformSubMode ScaleSubMode { get; set; } = RefTransformSubMode.None;
        public double ScaleRefLength { get; set; } = 1.0;
        public bool CopyAwaitingArrayCount { get; set; }
        public int CopyArrayCount { get; set; }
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
        public bool OffsetThroughMode { get; set; }
        public bool OffsetEraseSource { get; set; }
        public AcDbEntityCLI? OffsetSourceEntity { get; set; }

        public double FilletRadius { get; set; } = 5.0;
        public bool FilletAwaitingRadius { get; set; }
        public bool FilletMultipleMode { get; set; }

        public double ChamferDist1 { get; set; } = 5.0;
        public double ChamferDist2 { get; set; } = 5.0;
        public bool ChamferAwaitingDistances { get; set; }
        public bool AwaitingObjectSelection { get; set; }
        public int SelectedObjectCount { get; set; }
        public IReadOnlyList<(CadMeshCLI Mesh, float Ox, float Oy, float Oz)>? TransformPreviewItems { get; set; }
        public object? TransformSourceItemsTag { get; set; }

        public string CurrentPrompt { get; private set; } = string.Empty;
        public CadJig? ActiveJig { get; private set; }

        public Vec3CLI? CurrentBasePoint => Points.Count > 0
            ? (ActiveCommand == InteractiveCommandKind.Copy ? Points[0] : Points[^1])
            : null;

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
            CircleMode = CircleInputMode.CenterRadius;
            RectSubMode = RectSubMode.None;
            RectLength = 0;
            RectWidth = 0;
            EllipseCenterMode = false;
            RotateSubMode = RefTransformSubMode.None;
            RotateRefAngle = 0;
            ScaleSubMode = RefTransformSubMode.None;
            ScaleRefLength = 1.0;
            CopyAwaitingArrayCount = false;
            CopyArrayCount = 0;
            ArcMode = ArcInputMode.ThreePoint;
            BoxCenterMode = false;
            BoxSubMode = BoxSubMode.None;
            BoxLength = 0;
            MirrorAwaitingEraseConfirm = false;
            PolygonHasSides = false;
            PolygonHasOption = false;
            MTextAwaitingText = false;
            OffsetHasDistance = false;
            OffsetThroughMode = false;
            OffsetEraseSource = false;
            OffsetSourceEntity = null;
            FilletAwaitingRadius = false;
            FilletMultipleMode = false;
            ChamferAwaitingDistances = false;
            AwaitingObjectSelection = false;
            SelectedObjectCount = 0;
            TransformPreviewItems = null;
            TransformSourceItemsTag = null;
            ActiveJig = null;
            CurrentPrompt = kind switch
            {
                InteractiveCommandKind.Line => "LINE Specify first point:",
                InteractiveCommandKind.Polyline => "PLINE Specify start point:",
                InteractiveCommandKind.Circle => "CIRCLE Specify center point for circle or [3P/2P]:",
                InteractiveCommandKind.Rectangle => "RECTANG Specify first corner point or [Chamfer/Fillet]:",
                InteractiveCommandKind.Arc => "ARC Specify start point of arc or [Center]:",
                InteractiveCommandKind.Polygon => $"POLYGON Enter number of sides <{PolygonSides}>:",
                InteractiveCommandKind.Ellipse => "ELLIPSE Specify axis endpoint of ellipse or [Center]:",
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
            CircleMode = CircleInputMode.CenterRadius;
            RectSubMode = RectSubMode.None;
            RectLength = 0;
            RectWidth = 0;
            EllipseCenterMode = false;
            RotateSubMode = RefTransformSubMode.None;
            RotateRefAngle = 0;
            ScaleSubMode = RefTransformSubMode.None;
            ScaleRefLength = 1.0;
            CopyAwaitingArrayCount = false;
            CopyArrayCount = 0;
            ArcMode = ArcInputMode.ThreePoint;
            BoxCenterMode = false;
            BoxSubMode = BoxSubMode.None;
            BoxLength = 0;
            MirrorAwaitingEraseConfirm = false;
            PolygonHasSides = false;
            PolygonHasOption = false;
            MTextAwaitingText = false;
            OffsetHasDistance = false;
            OffsetThroughMode = false;
            OffsetEraseSource = false;
            OffsetSourceEntity = null;
            FilletAwaitingRadius = false;
            FilletMultipleMode = false;
            ChamferAwaitingDistances = false;
            AwaitingObjectSelection = false;
            SelectedObjectCount = 0;
            TransformPreviewItems = null;
            TransformSourceItemsTag = null;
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

            if (AwaitingObjectSelection || Points.Count == 0)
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
                InteractiveCommandKind.Circle => CircleMode == CircleInputMode.ThreePoint && Points.Count == 1
                    ? new LineJig(Points[0])
                    : new CircleJig(Points[0], Points.Count >= 2 ? Points[1] : null, CircleMode) { DiameterMode = CircleDiameterMode },
                InteractiveCommandKind.Rectangle => RectSubMode is RectSubMode.AwaitingLength or RectSubMode.AwaitingWidth
                    ? new LineJig(Points[0])
                    : new RectangleJig(Points[0])
                    {
                        FilletRadius = RectFilletRadius,
                        ChamferD1 = RectChamferD1,
                        ChamferD2 = RectChamferD2,
                        FixedLength = RectSubMode == RectSubMode.DimensionsCorner ? RectLength : 0,
                        FixedWidth = RectSubMode == RectSubMode.DimensionsCorner ? RectWidth : 0
                    },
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
                    : new EllipseJig(Points[0], Points[1], EllipseCenterMode),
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
            if (AwaitingObjectSelection)
            {
                list.Add(("Done", ""));
                return list;
            }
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
                    if (Points.Count == 0 && CircleMode == CircleInputMode.CenterRadius)
                    {
                        list.Add(("3P", "3P"));
                        list.Add(("2P", "2P"));
                    }
                    else if (Points.Count == 1 && CircleMode == CircleInputMode.CenterRadius && !CircleDiameterMode)
                    {
                        list.Add(("Diameter", "D"));
                    }
                    break;
                case InteractiveCommandKind.Rectangle:
                    if (Points.Count == 0 && RectSubMode == RectSubMode.None)
                    {
                        list.Add(("Chamfer", "C"));
                        list.Add(("Fillet", "F"));
                    }
                    else if (Points.Count == 1 && RectSubMode == RectSubMode.None)
                    {
                        list.Add(("Dimensions", "D"));
                    }
                    break;
                case InteractiveCommandKind.Ellipse:
                    if (Points.Count == 0 && !EllipseCenterMode)
                    {
                        list.Add(("Center", "C"));
                    }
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
                    if (Points.Count == 1 && !CopyAwaitingArrayCount && CopyArrayCount == 0)
                        list.Add(("Array", "A"));
                    else if (Points.Count >= 1)
                        list.Add(("Exit", ""));
                    break;
                case InteractiveCommandKind.Rotate:
                    if (Points.Count == 1 && RotateSubMode == RefTransformSubMode.None)
                        list.Add(("Reference", "R"));
                    break;
                case InteractiveCommandKind.Scale:
                    if (Points.Count == 1 && ScaleSubMode == RefTransformSubMode.None)
                        list.Add(("Reference", "R"));
                    break;
                case InteractiveCommandKind.Mirror:
                    if (MirrorAwaitingEraseConfirm)
                    {
                        list.Add(("Yes", "Y"));
                        list.Add(("No", "N"));
                    }
                    break;
                case InteractiveCommandKind.Offset:
                    if (!OffsetHasDistance)
                    {
                        list.Add(("Through", "T"));
                        list.Add(("Erase", "E"));
                    }
                    break;
                case InteractiveCommandKind.Fillet:
                    if (!FilletAwaitingRadius)
                    {
                        list.Add(("Radius", "R"));
                        if (!FilletMultipleMode) list.Add(("Multiple", "M"));
                    }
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
            if (AwaitingObjectSelection)
                return $"{ActiveCommand.ToString().ToUpperInvariant()} Select objects ({SelectedObjectCount} found, Enter/Space to confirm):";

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
                InteractiveCommandKind.Circle => CircleMode switch
                {
                    CircleInputMode.TwoPoint => Points.Count == 0
                        ? "CIRCLE Specify first end point of circle's diameter:"
                        : "CIRCLE Specify second end point of circle's diameter:",
                    CircleInputMode.ThreePoint => Points.Count switch
                    {
                        0 => "CIRCLE Specify first point on circle:",
                        1 => "CIRCLE Specify second point on circle:",
                        _ => "CIRCLE Specify third point on circle:"
                    },
                    _ => Points.Count == 0
                        ? "CIRCLE Specify center point for circle or [3P/2P]:"
                        : (CircleDiameterMode ? "CIRCLE Specify diameter of circle:" : "CIRCLE Specify radius of circle or [Diameter]:")
                },
                InteractiveCommandKind.Rectangle => RectSubMode switch
                {
                    RectSubMode.AwaitingFillet => $"RECTANG Specify fillet radius for rectangles <{RectFilletRadius:F2}>:",
                    RectSubMode.AwaitingChamfer1 => $"RECTANG Specify first chamfer distance for rectangles <{RectChamferD1:F2}>:",
                    RectSubMode.AwaitingChamfer2 => $"RECTANG Specify second chamfer distance for rectangles <{RectChamferD2:F2}>:",
                    RectSubMode.AwaitingLength => $"RECTANG Specify length for rectangles <{RectLength:F2}>:",
                    RectSubMode.AwaitingWidth => $"RECTANG Specify width for rectangles <{RectWidth:F2}>:",
                    RectSubMode.DimensionsCorner => "RECTANG Specify other corner point (click quadrant):",
                    _ => Points.Count == 0
                        ? "RECTANG Specify first corner point or [Chamfer/Fillet]:"
                        : "RECTANG Specify other corner point or [Dimensions] (or @X,Y):"
                },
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
                    0 => EllipseCenterMode
                        ? "ELLIPSE Specify center of ellipse:"
                        : "ELLIPSE Specify axis endpoint of ellipse or [Center]:",
                    1 => EllipseCenterMode
                        ? "ELLIPSE Specify endpoint of axis:"
                        : "ELLIPSE Specify other endpoint of axis:",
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
                    : (CopyAwaitingArrayCount
                        ? "COPY Enter number of items to array:"
                        : (CopyArrayCount >= 2
                            ? $"COPY ({CopyArrayCount} items) Specify second point for array spacing:"
                            : "COPY Specify second point or [Array] (Enter to finish):")),
                InteractiveCommandKind.Rotate => Points.Count == 0
                    ? "ROTATE Specify base point:"
                    : RotateSubMode switch
                    {
                        RefTransformSubMode.AwaitingRef1 => "ROTATE Specify reference angle (or pick 1st reference point):",
                        RefTransformSubMode.AwaitingRef2 => "ROTATE Specify 2nd reference point:",
                        RefTransformSubMode.AwaitingNewTarget => "ROTATE Specify the new angle (or pick point):",
                        _ => "ROTATE Specify rotation angle or [Reference]:"
                    },
                InteractiveCommandKind.Mirror => MirrorAwaitingEraseConfirm
                    ? "MIRROR Erase source objects? [Yes/No] <N>:"
                    : (Points.Count == 0 ? "MIRROR Specify first point of mirror line:" : "MIRROR Specify second point of mirror line:"),
                InteractiveCommandKind.Scale => Points.Count == 0
                    ? "SCALE Specify base point:"
                    : ScaleSubMode switch
                    {
                        RefTransformSubMode.AwaitingRef1 => "SCALE Specify reference length (or pick 1st reference point):",
                        RefTransformSubMode.AwaitingRef2 => "SCALE Specify 2nd reference point:",
                        RefTransformSubMode.AwaitingNewTarget => "SCALE Specify new length (or pick point):",
                        _ => "SCALE Specify scale factor or [Reference]:"
                    },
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
