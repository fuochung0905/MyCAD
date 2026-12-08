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
        Move,
        Copy,
        Rotate,
        Mirror,
        Scale,
        Array
    }

    public sealed class InteractiveCommandSession
    {
        public InteractiveCommandKind ActiveCommand { get; private set; } = InteractiveCommandKind.None;
        public bool IsActive => ActiveCommand != InteractiveCommandKind.None;
        public List<Vec3CLI> Points { get; } = new();
        public bool CircleDiameterMode { get; set; }
        public bool MirrorAwaitingEraseConfirm { get; set; }
        public string CurrentPrompt { get; private set; } = string.Empty;

        public void Start(InteractiveCommandKind kind, int selectedCount = 0)
        {
            ActiveCommand = kind;
            Points.Clear();
            CircleDiameterMode = false;
            MirrorAwaitingEraseConfirm = false;
            CurrentPrompt = kind switch
            {
                InteractiveCommandKind.Line => "LINE Specify first point (or X,Y[,Z]):",
                InteractiveCommandKind.Polyline => "PLINE Specify start point (or X,Y[,Z]):",
                InteractiveCommandKind.Circle => "CIRCLE Specify center point for circle (or X,Y[,Z]):",
                InteractiveCommandKind.Rectangle => "RECTANG Specify first corner point (or X,Y[,Z]):",
                InteractiveCommandKind.Arc => "ARC Specify start point of arc (or X,Y[,Z]):",
                InteractiveCommandKind.Move => $"MOVE ({selectedCount} found) Specify base point (or X,Y[,Z]):",
                InteractiveCommandKind.Copy => $"COPY ({selectedCount} found) Specify base point (or X,Y[,Z]):",
                InteractiveCommandKind.Rotate => $"ROTATE ({selectedCount} found) Specify base point (or X,Y[,Z]):",
                InteractiveCommandKind.Mirror => $"MIRROR ({selectedCount} found) Specify first point of mirror line:",
                InteractiveCommandKind.Scale => $"SCALE ({selectedCount} found) Specify base point (or X,Y[,Z]):",
                InteractiveCommandKind.Array => $"ARRAYRECT ({selectedCount} found) Enter rows,columns (e.g. 2,3) or Enter for 2x3:",
                _ => string.Empty
            };
        }

        public void Cancel()
        {
            ActiveCommand = InteractiveCommandKind.None;
            Points.Clear();
            CircleDiameterMode = false;
            MirrorAwaitingEraseConfirm = false;
            CurrentPrompt = string.Empty;
        }

        public static bool TryParsePoint(string input, out Vec3CLI pt)
        {
            pt = new Vec3CLI();
            if (string.IsNullOrWhiteSpace(input)) return false;

            var parts = input.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length < 2 || parts.Length > 3) return false;

            if (!double.TryParse(parts[0], NumberStyles.Float, CultureInfo.InvariantCulture, out double x)) return false;
            if (!double.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out double y)) return false;
            double z = 0;
            if (parts.Length == 3 && !double.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out z)) return false;

            pt = new Vec3CLI { X = (float)x, Y = (float)y, Z = (float)z };
            return true;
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

        public string GetNextPrompt()
        {
            return ActiveCommand switch
            {
                InteractiveCommandKind.Line => Points.Count == 0
                    ? "LINE Specify first point:"
                    : (Points.Count == 1 ? "LINE Specify next point or [Undo]:" : "LINE Specify next point or [Close/Undo]:"),
                InteractiveCommandKind.Polyline => Points.Count == 0
                    ? "PLINE Specify start point:"
                    : "PLINE Specify next point or [Close/Undo]:",
                InteractiveCommandKind.Circle => Points.Count == 0
                    ? "CIRCLE Specify center point for circle:"
                    : (CircleDiameterMode ? "CIRCLE Specify diameter of circle:" : "CIRCLE Specify radius of circle or [Diameter]:"),
                InteractiveCommandKind.Rectangle => Points.Count == 0
                    ? "RECTANG Specify first corner point:"
                    : "RECTANG Specify other corner point (or Width,Height):",
                InteractiveCommandKind.Arc => Points.Count switch
                {
                    0 => "ARC Specify start point of arc:",
                    1 => "ARC Specify second point of arc:",
                    _ => "ARC Specify end point of arc:"
                },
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
                _ => string.Empty
            };
        }
    }
}
