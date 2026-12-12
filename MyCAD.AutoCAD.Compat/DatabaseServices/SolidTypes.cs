using System.Runtime.InteropServices;
using Autodesk.AutoCAD.Geometry;
using MyCAD.AutoCAD.Compat;

namespace Autodesk.AutoCAD.DatabaseServices;

public sealed class Region : Entity
{
    private OcctShape? _shape;
    private Vector3d _normal;
    internal OcctShape Shape => _shape ?? throw OcctNative.Failed("region operation on an empty region");
    internal Vector3d Normal => _normal;
    public double Area => OcctNative.Properties(_shape, surface: true).Volume;
    public override Extents3d GeometricExtents => OcctNative.Properties(_shape, surface: true).Extents;

    public Region() { }

    internal Region(OcctShape shape, Vector3d normal)
    {
        _shape = shape;
        _normal = normal;
    }

    public static DBObjectCollection CreateFromCurves(DBObjectCollection curves)
    {
        ArgumentNullException.ThrowIfNull(curves);
        var edges = new List<double>();
        Vector3d preferred = Vector3d.ZAxis;
        foreach (var curve in curves)
        {
            switch (curve)
            {
                case Circle circle:
                    AddEdge(edges, 2, circle.Center,
                        new Point3d(circle.Normal.X, circle.Normal.Y, circle.Normal.Z),
                        new Point3d(circle.Radius, 0, 0));
                    preferred = circle.Normal;
                    break;
                case Line line:
                    AddEdge(edges, 0, line.StartPoint, line.EndPoint, default);
                    break;
                case Arc arc:
                    AddEdge(edges, 1, arc.StartPoint, arc.EndPoint, arc.GetPointAtDist(arc.Length * 0.5));
                    preferred = arc.Normal;
                    break;
                case Polyline polyline:
                    for (int i = 0; i < polyline.SegmentCount; i++)
                    {
                        var start = polyline.GetPoint3dAt(i);
                        var end = polyline.GetPoint3dAt((i + 1) % polyline.NumberOfVertices);
                        double bulge = polyline.GetBulgeAt(i);
                        if (start.DistanceTo(end) <= 1e-12) continue;
                        var mid = start + (end - start) * 0.5;
                        mid += (end - start).CrossProduct(polyline.Normal.GetNormal()) * (bulge * 0.5);
                        AddEdge(edges, bulge == 0 ? 0 : 1, start, end, mid);
                    }
                    preferred = polyline.Normal;
                    break;
                case Polyline3d polyline when polyline.PolyType == Poly3dType.SimplePoly:
                    for (int i = 1; i < polyline.Vertices.Count; i++)
                        AddEdge(edges, 0, polyline.Vertices[i - 1], polyline.Vertices[i], default);
                    if (polyline.Closed && polyline.Vertices.Count > 2 && polyline.Vertices[^1] != polyline.Vertices[0])
                        AddEdge(edges, 0, polyline.Vertices[^1], polyline.Vertices[0], default);
                    break;
                default:
                    throw OcctNative.Failed("region creation from an unsupported curve type");
            }
        }
        var result = new DBObjectCollection();
        int count = OcctNative.cad_occt_make_regions(edges.ToArray(), edges.Count / 12, out var buffer);
        try
        {
            if (count < 0) throw OcctNative.Failed("region creation");
            for (int i = 0; i < count; i++)
            {
                var shape = new OcctShape(Marshal.ReadIntPtr(buffer, i * IntPtr.Size));
                double[] properties = new double[13];
                if (OcctNative.cad_occt_properties(shape, 1, properties) != 1)
                {
                    shape.Dispose();
                    throw OcctNative.Failed("region plane");
                }
                Vector3d normal = OcctNative.Vector(properties, 10);
                if (normal.DotProduct(preferred) < 0) normal = -normal;
                result.Add(new Region(shape, normal));
            }
            return result;
        }
        catch
        {
            foreach (var region in result) region.Dispose();
            for (int i = result.Count + 1; i < count; i++)
                OcctNative.cad_occt_free(Marshal.ReadIntPtr(buffer, i * IntPtr.Size));
            throw;
        }
        finally
        {
            OcctNative.cad_core_free_buffer(buffer);
        }
    }

    private static void AddEdge(List<double> edges, double kind, Point3d start, Point3d end, Point3d mid)
    {
        edges.AddRange([kind, start.X, start.Y, start.Z, end.X, end.Y, end.Z, mid.X, mid.Y, mid.Z, 0, 0]);
    }

    public void BooleanOperation(BooleanOperationType operation, Region other)
    {
        ArgumentNullException.ThrowIfNull(other);
        if (ReferenceEquals(this, other)) throw new ArgumentException("The operands must be distinct.", nameof(other));
        var result = OcctNative.Require(OcctNative.cad_occt_boolean(Shape, other.Shape, OcctNative.BooleanCode(operation)), "region boolean");
        _shape?.Dispose();
        _shape = result;
        other.ClearShape();
    }

    public override void TransformBy(Matrix3d transform)
    {
        if (_shape == null) return;
        var result = OcctNative.Require(OcctNative.cad_occt_transform(_shape, transform.ToArray()), "region transform");
        var (x, y) = CurveFrame.Axes(_normal);
        _normal = x.TransformBy(transform).CrossProduct(y.TransformBy(transform)).GetNormal();
        _shape.Dispose();
        _shape = result;
    }

    public override void Explode(DBObjectCollection pieces)
    {
        ArgumentNullException.ThrowIfNull(pieces);
        if (_shape == null) return;
        int count = OcctNative.cad_occt_region_edges(_shape, out var buffer);
        try
        {
            if (count < 0) throw OcctNative.Failed("region boundary");
            var records = new double[checked(count * 16)];
            if (count > 0) Marshal.Copy(buffer, records, 0, records.Length);
            for (int i = 0; i < records.Length; i += 16)
            {
                Point3d start = OcctNative.Point(records, i + 1);
                Point3d end = OcctNative.Point(records, i + 4);
                Point3d center = OcctNative.Point(records, i + 7);
                Vector3d normal = OcctNative.Vector(records, i + 10);
                double radius = records[i + 13];
                if (records[i] == 0)
                    pieces.Add(new Line(start, end));
                else if (records[i] == 2)
                    pieces.Add(new Circle(center, normal, radius));
                else
                {
                    var (x, y) = CurveFrame.Axes(normal);
                    var vector = start - center;
                    double angle = Math.Atan2(vector.DotProduct(y), vector.DotProduct(x));
                    if (angle < 0) angle += Math.Tau;
                    pieces.Add(new Arc(center, normal, radius, angle, angle + records[i + 14]));
                }
            }
        }
        finally
        {
            OcctNative.cad_core_free_buffer(buffer);
        }
    }

    public override DBObject Clone()
    {
        var copy = (Region)base.Clone();
        copy._shape = _shape == null ? null : OcctNative.Require(OcctNative.cad_occt_clone(_shape), "region clone");
        return copy;
    }

    private void ClearShape()
    {
        _shape?.Dispose();
        _shape = null;
    }

    public override void Dispose()
    {
        if (ObjectId.IsNull) ClearShape();
        base.Dispose();
    }
}

public sealed class Solid3d : Entity
{
    private OcctShape? _shape;

    internal static Solid3d FromShape(OcctShape shape) => new() { _shape = shape };

    public double MassVolume => MassProperties.Volume;
    public bool IsNull => _shape == null || MassVolume == 0;
    public Solid3dMassProperties MassProperties => OcctNative.Properties(_shape, surface: false);
    public override Extents3d GeometricExtents => MassProperties.Extents;

    private static void RequirePositive(double size, string name)
    {
        if (!double.IsFinite(size) || size <= 0) throw new ArgumentOutOfRangeException(name);
    }

    public void CreateBox(double xLen, double yLen, double zLen)
    {
        RequirePositive(xLen, nameof(xLen));
        RequirePositive(yLen, nameof(yLen));
        RequirePositive(zLen, nameof(zLen));
        Replace(OcctNative.Require(OcctNative.cad_occt_create_box(xLen, yLen, zLen), "box creation"));
    }

    public void CreateFrustum(double height, double xRadius, double yRadius, double topRadius)
    {
        RequirePositive(height, nameof(height));
        RequirePositive(xRadius, nameof(xRadius));
        RequirePositive(yRadius, nameof(yRadius));
        if (!double.IsFinite(topRadius) || topRadius < 0) throw new ArgumentOutOfRangeException(nameof(topRadius));
        using var circular = OcctNative.Require(OcctNative.cad_occt_create_cone(xRadius, topRadius, height), "frustum creation");
        var result = xRadius == yRadius
            ? OcctNative.cad_occt_clone(circular)
            : OcctNative.cad_occt_transform(circular, [1, 0, 0, 0, 0, yRadius / xRadius, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
        Replace(OcctNative.Require(result, "frustum creation"));
    }

    public void CreateSphere(double radius)
    {
        RequirePositive(radius, nameof(radius));
        Replace(OcctNative.Require(OcctNative.cad_occt_create_sphere(radius), "sphere creation"));
    }

    public void CreateWedge(double xLen, double yLen, double zLen)
    {
        RequirePositive(xLen, nameof(xLen));
        RequirePositive(yLen, nameof(yLen));
        RequirePositive(zLen, nameof(zLen));
        Replace(OcctNative.Require(OcctNative.cad_occt_create_wedge(xLen, yLen, zLen), "wedge creation"));
    }

    public void Extrude(Region region, double height, double taperAngle)
    {
        ArgumentNullException.ThrowIfNull(region);
        Replace(OcctNative.Require(OcctNative.cad_occt_extrude_region(region.Shape,
            OcctNative.Coordinates(region.Normal * height), taperAngle), "extrusion"));
    }

    public void Revolve(Region region, Point3d axisPoint, Vector3d axisDir, double angleOfRevolution)
    {
        ArgumentNullException.ThrowIfNull(region);
        Replace(OcctNative.Require(OcctNative.cad_occt_revolve_region(region.Shape, OcctNative.Coordinates(axisPoint),
            OcctNative.Coordinates(axisDir), angleOfRevolution), "revolution"));
    }

    public void BooleanOperation(BooleanOperationType operation, Solid3d other)
    {
        ArgumentNullException.ThrowIfNull(other);
        if (ReferenceEquals(this, other)) throw new ArgumentException("The operands must be distinct.", nameof(other));
        int code = OcctNative.BooleanCode(operation);
        if (other.IsNull)
        {
            if (operation == BooleanOperationType.BoolIntersect) Replace(null);
            return;
        }
        if (IsNull)
        {
            if (operation != BooleanOperationType.BoolUnite) return;
            Replace(OcctNative.Require(OcctNative.cad_occt_clone(other._shape!), "solid union"));
        }
        else
            Replace(OcctNative.Require(OcctNative.cad_occt_boolean(_shape!, other._shape!, code), "solid boolean"));
        other.Replace(null);
    }

    public Solid3d? Slice(Plane slicePlane, bool getNegHalf)
    {
        ArgumentNullException.ThrowIfNull(slicePlane);
        if (IsNull) return null;
        var positive = OcctNative.Clip(_shape!, slicePlane, 1);
        try
        {
            using var negative = OcctNative.Clip(_shape!, slicePlane, -1);
            if (positive == null || negative == null) return null;
            Solid3d? other = null;
            if (getNegHalf)
            {
                other = (Solid3d)base.Clone();
                other._shape = OcctNative.Require(OcctNative.cad_occt_clone(negative), "negative slice");
            }
            Replace(positive);
            positive = null;
            return other;
        }
        finally
        {
            positive?.Dispose();
        }
    }

    public Region? GetSection(Plane sectionPlane)
    {
        ArgumentNullException.ThrowIfNull(sectionPlane);
        if (IsNull) return null;
        var section = OcctNative.Clip(_shape!, sectionPlane, 0);
        return section == null ? null : new Region(section, sectionPlane.Normal);
    }

    public bool CheckInterference(Solid3d other)
    {
        ArgumentNullException.ThrowIfNull(other);
        if (IsNull || other.IsNull) return false;
        using var overlap = OcctNative.Require(OcctNative.cad_occt_boolean(_shape!, other._shape!, 2), "interference");
        return OcctNative.Properties(overlap, surface: false).Volume > 0;
    }

    public override void TransformBy(Matrix3d transform)
    {
        if (_shape != null)
            Replace(OcctNative.Require(OcctNative.cad_occt_transform(_shape, transform.ToArray()), "solid transform"));
    }

    public override DBObject Clone()
    {
        var copy = (Solid3d)base.Clone();
        copy._shape = _shape == null ? null : OcctNative.Require(OcctNative.cad_occt_clone(_shape), "solid clone");
        return copy;
    }

    internal OcctMesh Tessellate() => OcctNative.Tessellate(_shape ?? throw OcctNative.Failed("solid tessellation"));

    private void Replace(OcctShape? shape)
    {
        _shape?.Dispose();
        _shape = shape;
        Transaction.Current?.TrackWrite(this);
    }

    public override void Dispose()
    {
        if (ObjectId.IsNull) Replace(null);
        base.Dispose();
    }
}

public readonly record struct Solid3dMassProperties(double Volume, Point3d Centroid, Extents3d Extents);
