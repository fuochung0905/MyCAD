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
        Move,
        Copy
    }

    public sealed class InteractiveCommandSession
    {
        public InteractiveCommandKind ActiveCommand { get; private set; } = InteractiveCommandKind.None;
        public bool IsActive => ActiveCommand != InteractiveCommandKind.None;
        public List<Vec3CLI> Points { get; } = new();
        public string CurrentPrompt { get; private set; } = string.Empty;

        public void Start(InteractiveCommandKind kind, int selectedCount = 0)
        {
            ActiveCommand = kind;
            Points.Clear();
            CurrentPrompt = kind switch
            {
                InteractiveCommandKind.Line => "LINE: Specify first point (or X,Y[,Z]):",
                InteractiveCommandKind.Polyline => "PLINE: Specify start point (or X,Y[,Z]):",
                InteractiveCommandKind.Circle => "CIRCLE: Specify center point (or X,Y[,Z]):",
                InteractiveCommandKind.Rectangle => "RECTANGLE: Specify first corner point (or X,Y[,Z]):",
                InteractiveCommandKind.Move => $"MOVE ({selectedCount} selected): Specify base point (or X,Y[,Z]):",
                InteractiveCommandKind.Copy => $"COPY ({selectedCount} selected): Specify base point (or X,Y[,Z]):",
                _ => string.Empty
            };
        }

        public void Cancel()
        {
            ActiveCommand = InteractiveCommandKind.None;
            Points.Clear();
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

            pt = new Vec3CLI { X = x, Y = y, Z = z };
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
                    ? "LINE: Specify first point:"
                    : "LINE: Specify next point (Enter to finish, C to close):",
                InteractiveCommandKind.Polyline => Points.Count == 0
                    ? "PLINE: Specify start point:"
                    : "PLINE: Specify next point (Enter to finish, C to close):",
                InteractiveCommandKind.Circle => Points.Count == 0
                    ? "CIRCLE: Specify center point:"
                    : "CIRCLE: Specify radius or pick point on circle:",
                InteractiveCommandKind.Rectangle => Points.Count == 0
                    ? "RECTANGLE: Specify first corner:"
                    : "RECTANGLE: Specify other corner:",
                InteractiveCommandKind.Move => Points.Count == 0
                    ? "MOVE: Specify base point:"
                    : "MOVE: Specify second point (displacement):",
                InteractiveCommandKind.Copy => Points.Count == 0
                    ? "COPY: Specify base point:"
                    : "COPY: Specify second point (displacement):",
                _ => string.Empty
            };
        }
    }
}
