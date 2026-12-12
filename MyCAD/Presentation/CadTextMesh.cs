using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Media3D;
using ACadSharp.Entities;
using CSMath;
using MyCAD.NativeCLI;
using Point = System.Windows.Point;

namespace MyCAD.CSharp.Presentation;

internal static class CadTextMesh
{
    private static readonly Typeface DefaultTypeface = new("Segoe UI");
    private static readonly Lazy<IReadOnlyDictionary<string, Typeface>> InstalledTypefaces = new(() =>
    {
        var result = new Dictionary<string, Typeface>(StringComparer.OrdinalIgnoreCase);
        foreach (var family in Fonts.SystemFontFamilies)
        {
            result.TryAdd(family.Source, new Typeface(family, FontStyles.Normal, FontWeights.Normal, FontStretches.Normal));
            foreach (var typeface in family.GetTypefaces())
            {
                if (typeface.TryGetGlyphTypeface(out var glyphs) && glyphs.FontUri.IsFile)
                    result.TryAdd(Path.GetFileName(glyphs.FontUri.LocalPath), typeface);
            }
        }
        return result;
    });

    internal static CadMeshCLI ForEntity(AcDbEntityCLI entity) => entity switch
    {
        AcDbTextCLI text => ForText(new TextEntity(text.TextString ?? string.Empty)
        {
            InsertPoint = ToXyz(text.Position), Height = text.Height, Rotation = text.Rotation
        }, point => point),
        AcDbMTextCLI text => ForMultiline(new MText(text.Contents ?? string.Empty)
        {
            InsertPoint = ToXyz(text.Location), Height = text.TextHeight, RectangleWidth = text.Width
        }, point => point),
        _ => entity.ToMesh()
    };

    internal static CadMeshCLI ForText(TextEntity text, Func<XYZ, XYZ> transform)
    {
        string value = DecodeSymbols(text.Value ?? string.Empty);
        var horizontal = (int)text.HorizontalAlignment;
        var vertical = (int)text.VerticalAlignment;
        bool positionedByAlignment = horizontal != 0 || vertical != 0;
        bool spanAligned = horizontal is 3 or 5;
        XYZ anchor = positionedByAlignment && !spanAligned ? text.AlignmentPoint : text.InsertPoint;
        return Build(value, anchor, text.Normal, text.Rotation, text.Height, 0,
            ResolveTypeface(text.Style?.Filename), text.WidthFactor, 1, transform,
            horizontal is 1 or 4 ? 1 : horizontal == 2 ? 2 : 0, horizontal == 4 ? 2 : vertical, baseline: true);
    }

    internal static CadMeshCLI ForMultiline(MText text, Func<XYZ, XYZ> transform)
    {
        string value = DecodeSymbols(string.Join("\n", text.GetPlainTextLines()));
        int attachment = Math.Clamp((int)text.AttachmentPoint, 1, 9) - 1;
        var (xAxis, yAxis) = PlaneAxes(text.Normal);
        var direction = new Vector3D(text.AlignmentPoint.X, text.AlignmentPoint.Y, text.AlignmentPoint.Z);
        double rotation = Math.Atan2(Vector3D.DotProduct(direction, yAxis), Vector3D.DotProduct(direction, xAxis));
        return Build(value, text.InsertPoint, text.Normal, rotation, text.Height, text.RectangleWidth,
            ResolveTypeface(text.Style?.Filename), text.Style?.Width ?? 1, text.LineSpacing, transform,
            attachment % 3, attachment / 3, baseline: false);
    }

    private static Typeface ResolveTypeface(string? filename)
    {
        if (string.IsNullOrWhiteSpace(filename) || filename.EndsWith(".shx", StringComparison.OrdinalIgnoreCase))
            return DefaultTypeface;
        return InstalledTypefaces.Value.GetValueOrDefault(Path.GetFileName(filename), DefaultTypeface);
    }

    private static string DecodeSymbols(string value) => value
        .Replace("%%d", "°", StringComparison.OrdinalIgnoreCase)
        .Replace("%%p", "±", StringComparison.OrdinalIgnoreCase)
        .Replace("%%c", "⌀", StringComparison.OrdinalIgnoreCase);

    private static CadMeshCLI Build(string value, XYZ location, XYZ normal, double rotation,
        double height, double width, Typeface typeface, double widthFactor, double lineSpacing,
        Func<XYZ, XYZ> transform, int horizontal, int vertical, bool baseline)
    {
        if (string.IsNullOrWhiteSpace(value) || !double.IsFinite(height) || height <= 0) return CreateMesh([], [], []);
        const double layoutCapHeight = 64;
        double yScale = height / layoutCapHeight;
        double xScale = yScale * PositiveOrDefault(widthFactor);
        double capHeight = typeface.TryGetGlyphTypeface(out var glyphs) && glyphs.CapsHeight > 0 ? glyphs.CapsHeight : 0.7;
        var text = new FormattedText(value, CultureInfo.CurrentUICulture, FlowDirection.LeftToRight,
            typeface, layoutCapHeight / capHeight, Brushes.Black, 1.0);
        if (!baseline) text.LineHeight = layoutCapHeight * (5.0 / 3.0) * Math.Clamp(PositiveOrDefault(lineSpacing), 0.25, 4.0);

        double referenceWidth = width / xScale;
        bool wraps = !baseline && double.IsFinite(referenceWidth) && referenceWidth > 0;
        if (wraps)
        {
            text.MaxTextWidth = referenceWidth;
            text.TextAlignment = horizontal == 1 ? TextAlignment.Center : horizontal == 2 ? TextAlignment.Right : TextAlignment.Left;
        }

        double xOffset = (wraps ? referenceWidth : text.WidthIncludingTrailingWhitespace) * horizontal / 2;
        double yOffset = baseline ? vertical switch
        {
            2 => text.Baseline - layoutCapHeight / 2,
            3 => text.Baseline - layoutCapHeight,
            _ => text.Baseline
        } : text.Baseline - layoutCapHeight +
            (Math.Max(0, text.Height - text.LineHeight) + layoutCapHeight) * vertical / 2;

        var outline = text.BuildGeometry(new Point(-xOffset, -yOffset))
            .GetOutlinedPathGeometry(0.5, ToleranceType.Absolute)
            .GetFlattenedPathGeometry(0.5, ToleranceType.Absolute);
        var (xAxis, yAxis) = PlaneAxes(normal);
        double cos = Math.Cos(rotation);
        double sin = Math.Sin(rotation);
        var right = cos * xAxis + sin * yAxis;
        var up = cos * yAxis - sin * xAxis;
        var vertices = new List<float>();
        var edges = new List<int>();
        var fillEdges = new List<FillEdge>();
        var triangles = new List<int>();

        int Add(Point point)
        {
            var offset = (point.X * xScale) * right - (point.Y * yScale) * up;
            XYZ world = transform(new XYZ(location.X + offset.X, location.Y + offset.Y, location.Z + offset.Z));
            int index = vertices.Count / 3;
            vertices.Add((float)world.X);
            vertices.Add((float)world.Y);
            vertices.Add((float)world.Z);
            return index;
        }

        foreach (var figure in outline.Figures)
        {
            if (!figure.IsFilled) continue;
            int start = Add(figure.StartPoint);
            int previous = start;
            Point previousPoint = figure.StartPoint;
            void AddEdge(Point point, int index)
            {
                edges.Add(previous);
                edges.Add(index);
                if (previousPoint.Y < point.Y) fillEdges.Add(new(previousPoint, point, 1));
                if (previousPoint.Y > point.Y) fillEdges.Add(new(point, previousPoint, -1));
                previous = index;
                previousPoint = point;
            }

            void Append(Point point)
            {
                if (point != previousPoint) AddEdge(point, Add(point));
            }

            foreach (var segment in figure.Segments)
            {
                if (segment is PolyLineSegment line)
                {
                    foreach (var point in line.Points) Append(point);
                }
                else if (segment is LineSegment single)
                {
                    Append(single.Point);
                }
            }
            if (figure.IsClosed && previous != start)
                AddEdge(figure.StartPoint, start);
        }

        FillContours(fillEdges, outline.FillRule, Add, triangles);
        return CreateMesh(vertices.ToArray(), edges.ToArray(), triangles.ToArray());
    }

    private static double PositiveOrDefault(double value) => double.IsFinite(value) && value > 0 ? value : 1;

    private readonly record struct FillEdge(Point Top, Point Bottom, int Winding)
    {
        public double XAt(double y) => Top.X + (Bottom.X - Top.X) * (y - Top.Y) / (Bottom.Y - Top.Y);
    }

    private static void FillContours(List<FillEdge> edges, FillRule fillRule, Func<Point, int> add, List<int> triangles)
    {
        // Splitting at contour vertices makes each occupied span a trapezoid.
        edges.Sort((left, right) => left.Top.Y.CompareTo(right.Top.Y));
        double[] rows = edges.SelectMany(edge => new[] { edge.Top.Y, edge.Bottom.Y }).Distinct().Order().ToArray();
        var active = new List<FillEdge>();
        int next = 0;
        for (int row = 1; row < rows.Length; row++)
        {
            double top = rows[row - 1];
            double bottom = rows[row];
            active.RemoveAll(edge => edge.Bottom.Y <= top);
            while (next < edges.Count && edges[next].Top.Y <= top)
                active.Add(edges[next++]);
            double mid = (top + bottom) / 2;
            active.Sort((left, right) => left.XAt(mid).CompareTo(right.XAt(mid)));

            FillEdge start = default;
            int winding = 0;
            foreach (var edge in active)
            {
                if (winding == 0) start = edge;
                winding = fillRule == FillRule.EvenOdd ? winding ^ 1 : winding + edge.Winding;
                if (winding != 0 || edge.XAt(mid) <= start.XAt(mid)) continue;

                int topLeft = add(new Point(start.XAt(top), top));
                int bottomLeft = add(new Point(start.XAt(bottom), bottom));
                int bottomRight = add(new Point(edge.XAt(bottom), bottom));
                int topRight = add(new Point(edge.XAt(top), top));
                triangles.AddRange([topLeft, bottomLeft, bottomRight, topLeft, bottomRight, topRight]);
            }
        }
    }

    private static (Vector3D X, Vector3D Y) PlaneAxes(XYZ normal)
    {
        var n = new Vector3D(normal.X, normal.Y, normal.Z);
        if (!double.IsFinite(n.LengthSquared) || n.LengthSquared < 1e-24) n = new Vector3D(0, 0, 1);
        n.Normalize();
        var axis = Math.Abs(n.X) < 1.0 / 64 && Math.Abs(n.Y) < 1.0 / 64
            ? new Vector3D(0, 1, 0) : new Vector3D(0, 0, 1);
        var x = Vector3D.CrossProduct(axis, n);
        x.Normalize();
        return (x, Vector3D.CrossProduct(n, x));
    }

    private static XYZ ToXyz(Vec3CLI value) => new(value.X, value.Y, value.Z);

    private static CadMeshCLI CreateMesh(float[] vertices, int[] edges, int[] triangles) => new()
    {
        Vertices = vertices, Edges = edges, Triangles = triangles, Normals = Array.Empty<float>(),
        IsAnnotation = triangles.Length > 0
    };
}
