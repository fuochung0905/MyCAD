using System;
using System.Collections;
using System.Collections.Generic;
using Autodesk.AutoCAD.Colors;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;

namespace Autodesk.AutoCAD.DatabaseServices
{
    public enum OpenMode { ForRead = 0, ForWrite = 1, ForNotify = 2 }
    public enum DuplicateRecordCloning { Ignore = 0, Replace = 1, MangleName = 2, UnmangleName = 3, NotApplicable = 4 }
    public enum FileOpenMode { OpenForReadAndAllShare = 0, OpenForReadAndReadShare = 1, OpenForReadAndWriteNoShare = 2 }
    public enum DwgVersion { Current = 33, AC1015 = 23, AC1027 = 31, AC1032 = 33 }
    public enum BooleanOperationType { BoolUnite = 0, BoolIntersect = 1, BoolSubtract = 2 }
    public enum LineWeight { ByLayer = -1, ByBlock = -2, ByLineWeightDefault = -3, LineWeight000 = 0, LineWeight018 = 18, LineWeight025 = 25, LineWeight035 = 35, LineWeight050 = 50 }
    public enum Poly3dType { SimplePoly = 0, QuadSplinePoly = 1, CubicSplinePoly = 2 }
    public enum AttachmentPoint { TopLeft = 1, TopCenter = 2, TopRight = 3, MiddleLeft = 4, MiddleCenter = 5, MiddleRight = 6, BottomLeft = 7, BottomCenter = 8, BottomRight = 9 }
    public enum TextHorizontalMode { TextLeft = 0, TextCenter = 1, TextRight = 2, TextAlign = 3, TextMid = 4, TextFit = 5 }
    public enum TextVerticalMode { TextBase = 0, TextBottom = 1, TextVerticalMid = 2, TextTop = 3 }
    public enum UnitsValue { Undefined = 0, Inches = 1, Feet = 2, Miles = 3, Millimeters = 4, Centimeters = 5, Meters = 6, Kilometers = 7, Microns = 13, Decimeters = 14 }

    public enum DxfCode
    {
        Start = 0,
        Text = 1,
        Name = 2,
        Handle = 5,
        LayerName = 8,
        XCoordinate = 10,
        YCoordinate = 20,
        ZCoordinate = 30,
        Real = 40,
        Angle = 50,
        Color = 62,
        Int16 = 70,
        Int32 = 90,
        ExtendedDataRegAppName = 1001,
        ExtendedDataAsciiString = 1000,
        ExtendedDataReal = 1040,
        ExtendedDataInteger16 = 1070,
        ExtendedDataInteger32 = 1071,
        Operator = -4
    }

    public readonly struct Handle : IEquatable<Handle>
    {
        public long Value { get; }
        public Handle(long value) => Value = value;
        public bool Equals(Handle other) => Value == other.Value;
        public override bool Equals(object? obj) => obj is Handle h && Equals(h);
        public override int GetHashCode() => Value.GetHashCode();
        public override string ToString() => Value.ToString("X");
        public static bool operator ==(Handle a, Handle b) => a.Equals(b);
        public static bool operator !=(Handle a, Handle b) => !a.Equals(b);
    }

    public readonly struct ObjectId : IEquatable<ObjectId>
    {
        public static ObjectId Null => default;
        public long OldIdPtr { get; }
        public Handle Handle => new(OldIdPtr);
        public bool IsNull => OldIdPtr == 0;
        public bool IsValid => OldIdPtr != 0 && (Database == null || Database.TryGetObject(this) != null);
        public bool IsErased => Database?.TryGetObject(this)?.IsErased ?? false;
        public Database? Database { get; }

        public ObjectId(long id, Database? db = null) { OldIdPtr = id; Database = db; }
        public DBObject GetObject(OpenMode mode) => Transaction.Current?.GetObject(this, mode)
            ?? throw new InvalidOperationException("No active transaction.");
        public bool Equals(ObjectId other) => OldIdPtr == other.OldIdPtr;
        public override bool Equals(object? obj) => obj is ObjectId o && Equals(o);
        public override int GetHashCode() => OldIdPtr.GetHashCode();
        public static bool operator ==(ObjectId a, ObjectId b) => a.Equals(b);
        public static bool operator !=(ObjectId a, ObjectId b) => !a.Equals(b);
        public override string ToString() => $"ObjectId({OldIdPtr})";
    }

    public sealed class ObjectIdCollection : List<ObjectId>
    {
        public ObjectIdCollection() { }
        public ObjectIdCollection(IEnumerable<ObjectId> ids) : base(ids) { }
    }

    public sealed class DBObjectCollection : List<DBObject>, IDisposable
    {
        public void Dispose() { Clear(); }
    }

    public readonly struct TypedValue
    {
        public short TypeCode { get; }
        public object? Value { get; }
        public TypedValue(int typeCode, object? value) { TypeCode = (short)typeCode; Value = value; }
        public TypedValue(DxfCode code, object? value) { TypeCode = (short)code; Value = value; }
    }

    public sealed class ResultBuffer : List<TypedValue>, IDisposable
    {
        public ResultBuffer() { }
        public ResultBuffer(params TypedValue[] values) : base(values) { }
        public TypedValue[] AsArray() => ToArray();
        public void Dispose() { Clear(); }
    }

    public struct Extents3d
    {
        public Point3d MinPoint { get; set; }
        public Point3d MaxPoint { get; set; }
        public Extents3d(Point3d min, Point3d max) { MinPoint = min; MaxPoint = max; }
        public void AddPoint(Point3d pt)
        {
            MinPoint = new Point3d(Math.Min(MinPoint.X, pt.X), Math.Min(MinPoint.Y, pt.Y), Math.Min(MinPoint.Z, pt.Z));
            MaxPoint = new Point3d(Math.Max(MaxPoint.X, pt.X), Math.Max(MaxPoint.Y, pt.Y), Math.Max(MaxPoint.Z, pt.Z));
        }
        public void AddExtents(Extents3d ext) { AddPoint(ext.MinPoint); AddPoint(ext.MaxPoint); }
    }

    public class Drawable : RXObject { }

    public class DBObject : Drawable
    {
        private static long _nextId = 1;
        internal long InternalId { get; private set; } = System.Threading.Interlocked.Increment(ref _nextId);
        public ObjectId ObjectId { get; internal set; }
        public ObjectId OwnerId { get; internal set; }
        public Handle Handle => ObjectId.Handle;
        public Database? Database { get; internal set; }
        public bool IsErased { get; internal set; }
        public bool IsWriteEnabled { get; internal set; } = true;
        public ObjectId ExtensionDictionary { get; internal set; }
        public ResultBuffer? XData { get; set; }

        internal Dictionary<string, Xrecord> ExtDictRecords { get; } = new(StringComparer.OrdinalIgnoreCase);

        public ResultBuffer? GetXDataForApplication(string appName) => XData;
        public void CreateExtensionDictionary()
        {
            if (!ExtensionDictionary.IsNull) return;
            var db = Database ?? Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument?.Database;
            var dict = new DBDictionary { Database = db };
            ExtensionDictionary = db != null ? db.RegisterObject(dict) : new ObjectId(dict.InternalId);
        }
        public void ReleaseExtensionDictionary() => ExtensionDictionary = ObjectId.Null;
        public void Erase() => Erase(true);
        public void Erase(bool erasing)
        {
            IsErased = erasing;
            Transaction.Current?.TrackWrite(this);
        }
        public void UpgradeOpen()
        {
            IsWriteEnabled = true;
            Transaction.Current?.TrackWrite(this);
        }
        public void DowngradeOpen() => IsWriteEnabled = false;
        public virtual DBObject Clone()
        {
            var copy = (DBObject)MemberwiseClone();
            copy.InternalId = System.Threading.Interlocked.Increment(ref _nextId);
            copy.ObjectId = ObjectId.Null;
            copy.OwnerId = ObjectId.Null;
            copy.Database = null;
            copy.IsErased = false;
            copy.IsWriteEnabled = true;
            return copy;
        }
    }

    public abstract class Entity : DBObject
    {
        public string Layer { get; set; } = "0";
        public Autodesk.AutoCAD.Colors.Color Color { get; set; } = Autodesk.AutoCAD.Colors.Color.FromColorIndex(ColorMethod.ByLayer, 256);
        public int ColorIndex { get; set; } = 256;
        public string Linetype { get; set; } = "ByLayer";
        public double LinetypeScale { get; set; } = 1.0;
        public LineWeight LineWeight { get; set; } = LineWeight.ByLayer;
        public Transparency Transparency { get; set; } = new(255);
        public Matrix3d Ecs => Matrix3d.Identity;
        public bool Visible { get; set; } = true;
        public virtual Extents3d GeometricExtents => new(Point3d.Origin, Point3d.Origin);
        public Extents3d Bounds => GeometricExtents;
        public void SetDatabaseDefaults() { }
        public void SetDatabaseDefaults(Database db) => Database = db;

        public virtual void TransformBy(Matrix3d transform) { }
        public virtual void Explode(DBObjectCollection entitySet) { }
        public virtual Entity GetTransformedCopy(Matrix3d transform)
        {
            var copy = (Entity)Clone();
            copy.TransformBy(transform);
            return copy;
        }
    }

    internal static class CurveFrame
    {
        internal static (Vector3d X, Vector3d Y) Axes(Vector3d normal)
        {
            var n = normal.GetNormal();
            var reference = Math.Abs(n.X) < 1.0 / 64 && Math.Abs(n.Y) < 1.0 / 64
                ? Vector3d.YAxis : Vector3d.ZAxis;
            var x = reference.CrossProduct(n).GetNormal();
            return (x, n.CrossProduct(x));
        }

        internal static Point3d Point(Point3d center, Vector3d normal, double radius, double angle)
        {
            var (x, y) = Axes(normal);
            return center + radius * (Math.Cos(angle) * x + Math.Sin(angle) * y);
        }

        internal static double Angle(Vector3d direction, Vector3d normal)
        {
            var (x, y) = Axes(normal);
            double angle = Math.Atan2(direction.DotProduct(y), direction.DotProduct(x));
            return angle < 0 ? angle + Math.Tau : angle;
        }

        internal static double Sweep(double start, double end)
        {
            double sweep = end - start;
            return sweep < 0 ? (sweep % Math.Tau + Math.Tau) % Math.Tau : sweep;
        }

        internal static Extents3d Extents(IEnumerable<Point3d> points)
        {
            using var iterator = points.GetEnumerator();
            if (!iterator.MoveNext()) return new(Point3d.Origin, Point3d.Origin);
            var result = new Extents3d(iterator.Current, iterator.Current);
            while (iterator.MoveNext()) result.AddPoint(iterator.Current);
            return result;
        }

        internal static Extents3d ArcExtents(Point3d center, Vector3d normal, double radius, double start, double sweep)
        {
            var (x, y) = Axes(normal);
            var points = new List<Point3d>
            {
                Point(center, normal, radius, start),
                Point(center, normal, radius, start + sweep)
            };
            var maxima = new[] { Math.Atan2(y.X, x.X), Math.Atan2(y.Y, x.Y), Math.Atan2(y.Z, x.Z) };
            foreach (double maximum in maxima)
            {
                foreach (double angle in new[] { maximum, maximum + Math.PI })
                {
                    if (((angle - start) % Math.Tau + Math.Tau) % Math.Tau <= sweep)
                        points.Add(Point(center, normal, radius, angle));
                }
            }
            return Extents(points);
        }

        internal static (Vector3d Normal, double Scale) TransformedPlane(Vector3d normal, Matrix3d transform, bool circular)
        {
            var (x, y) = Axes(normal);
            x = x.TransformBy(transform);
            y = y.TransformBy(transform);
            double scale = x.Length;
            var nextNormal = x.CrossProduct(y).GetNormal();
            if (nextNormal.IsZeroLength() || (circular &&
                (Math.Abs(scale - y.Length) > scale * 1e-9 || Math.Abs(x.DotProduct(y)) > scale * scale * 1e-9)))
                throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.InvalidInput, "The transform does not preserve the curve type.");
            return (nextNormal, scale);
        }
    }

    public abstract class Curve : Entity
    {
        public virtual Point3d StartPoint { get; set; }
        public virtual Point3d EndPoint { get; set; }
        public virtual bool Closed { get; set; }
        public virtual double Area => 0;
        public abstract double GetDistanceAtParameter(double param);
        public abstract Point3d GetPointAtDist(double dist);
        public virtual double EndParam => 1.0;
        public virtual double StartParam => 0.0;
        public virtual DBObjectCollection GetOffsetCurves(double offsetDist) =>
            throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.NotApplicable, "Offset is unavailable for this curve type.");

        protected static double InRange(double value, double min, double max)
        {
            if (!double.IsFinite(value) || value < min - 1e-9 || value > max + 1e-9)
                throw new ArgumentOutOfRangeException(nameof(value));
            return Math.Clamp(value, min, max);
        }
    }

    public sealed class Line : Curve
    {
        public Vector3d Normal { get; set; } = Vector3d.ZAxis;
        public double Length => StartPoint.DistanceTo(EndPoint);
        public Vector3d Delta => EndPoint - StartPoint;
        public Line() { }
        public Line(Point3d start, Point3d end) { StartPoint = start; EndPoint = end; }
        public override Extents3d GeometricExtents => CurveFrame.Extents([StartPoint, EndPoint]);
        public override double GetDistanceAtParameter(double param) => InRange(param, 0, 1) * Length;
        public override Point3d GetPointAtDist(double dist) => StartPoint + Delta.GetNormal() * InRange(dist, 0, Length);

        public override DBObjectCollection GetOffsetCurves(double offsetDist)
        {
            var offset = Delta.CrossProduct(Normal).GetNormal() * offsetDist;
            return new() { new Line(StartPoint + offset, EndPoint + offset) { Normal = Normal } };
        }

        public override void TransformBy(Matrix3d transform)
        {
            Normal = CurveFrame.TransformedPlane(Normal, transform, circular: false).Normal;
            StartPoint = StartPoint.TransformBy(transform);
            EndPoint = EndPoint.TransformBy(transform);
        }
    }

    public sealed class Circle : Curve
    {
        public Point3d Center { get; set; }
        public Vector3d Normal { get; set; } = Vector3d.ZAxis;
        public double Radius { get; set; }
        public double Diameter { get => Radius * 2; set => Radius = value * 0.5; }
        public override double Area => Math.PI * Radius * Radius;
        public override bool Closed { get => true; set => throw new NotSupportedException(); }
        public override Point3d StartPoint { get => GetPointAtDist(0); set => throw new NotSupportedException(); }
        public override Point3d EndPoint { get => StartPoint; set => throw new NotSupportedException(); }
        public override double EndParam => Math.Tau;
        public Circle() { }
        public Circle(Point3d center, Vector3d normal, double radius) { Center = center; Normal = normal.GetNormal(); Radius = radius; }

        public override Extents3d GeometricExtents => CurveFrame.ArcExtents(Center, Normal, Radius, 0, Math.Tau);
        public override double GetDistanceAtParameter(double param) => InRange(param, 0, Math.Tau) * Radius;
        public override Point3d GetPointAtDist(double dist) =>
            CurveFrame.Point(Center, Normal, Radius, InRange(dist, 0, Math.Tau * Radius) / Radius);

        public override DBObjectCollection GetOffsetCurves(double offsetDist) =>
            Radius + offsetDist > 0 ? new() { new Circle(Center, Normal, Radius + offsetDist) } : new();

        public override void TransformBy(Matrix3d transform)
        {
            var (normal, scale) = CurveFrame.TransformedPlane(Normal, transform, circular: true);
            Center = Center.TransformBy(transform);
            Normal = normal;
            Radius *= scale;
        }
    }

    public sealed class Arc : Curve
    {
        public Point3d Center { get; set; }
        public Vector3d Normal { get; set; } = Vector3d.ZAxis;
        public double Radius { get; set; }
        public double StartAngle { get; set; }
        public double EndAngle { get; set; }
        public double TotalAngle => CurveFrame.Sweep(StartAngle, EndAngle);
        public double Length => TotalAngle * Radius;
        public override double Area => 0.5 * Radius * Radius * (TotalAngle - Math.Sin(TotalAngle));
        public override double StartParam => StartAngle;
        public override double EndParam => StartAngle + TotalAngle;
        public override Point3d StartPoint
        {
            get => CurveFrame.Point(Center, Normal, Radius, StartAngle);
            set => StartAngle = CurveFrame.Angle(value - Center, Normal);
        }
        public override Point3d EndPoint
        {
            get => CurveFrame.Point(Center, Normal, Radius, EndAngle);
            set => EndAngle = CurveFrame.Angle(value - Center, Normal);
        }

        public Arc() { }
        public Arc(Point3d center, double radius, double startAngle, double endAngle)
            : this(center, Vector3d.ZAxis, radius, startAngle, endAngle) { }
        public Arc(Point3d center, Vector3d normal, double radius, double startAngle, double endAngle)
        { Center = center; Normal = normal.GetNormal(); Radius = radius; StartAngle = startAngle; EndAngle = endAngle; }

        public override Extents3d GeometricExtents => CurveFrame.ArcExtents(Center, Normal, Radius, StartAngle, TotalAngle);
        public override double GetDistanceAtParameter(double param) => (InRange(param, StartParam, EndParam) - StartParam) * Radius;
        public override Point3d GetPointAtDist(double dist) =>
            CurveFrame.Point(Center, Normal, Radius, StartAngle + InRange(dist, 0, Length) / Radius);

        public override DBObjectCollection GetOffsetCurves(double offsetDist) =>
            Radius + offsetDist > 0 ? new() { new Arc(Center, Normal, Radius + offsetDist, StartAngle, EndAngle) } : new();

        public override void TransformBy(Matrix3d transform)
        {
            var (normal, scale) = CurveFrame.TransformedPlane(Normal, transform, circular: true);
            double sweep = TotalAngle;
            Point3d start = StartPoint.TransformBy(transform);
            Center = Center.TransformBy(transform);
            Normal = normal;
            Radius *= scale;
            StartAngle = CurveFrame.Angle(start - Center, Normal);
            EndAngle = StartAngle + sweep;
        }
    }

    public sealed class Polyline : Curve
    {
        private List<(Point2d Pt, double Bulge, double StartW, double EndW)> _verts = new();
        public int NumberOfVertices => _verts.Count;
        internal int SegmentCount => Math.Max(0, _verts.Count - (Closed ? 0 : 1));
        public double Elevation { get; set; }
        public Vector3d Normal { get; set; } = Vector3d.ZAxis;
        public double ConstantWidth { get; set; }
        public double Length => GetDistanceAtParameter(EndParam);
        public override double EndParam => SegmentCount;
        public override Point3d StartPoint { get => _verts.Count == 0 ? default : GetPoint3dAt(0); set => throw new NotSupportedException(); }
        public override Point3d EndPoint { get => _verts.Count == 0 ? default : GetPoint3dAt(Closed ? 0 : _verts.Count - 1); set => throw new NotSupportedException(); }

        public void AddVertexAt(int index, Point2d pt, double bulge, double startWidth, double endWidth)
            => _verts.Insert(index, (pt, bulge, startWidth, endWidth));
        public Point2d GetPoint2dAt(int index) => _verts[index].Pt;
        public Point3d GetPoint3dAt(int index)
        {
            var (x, y) = CurveFrame.Axes(Normal);
            var p = _verts[index].Pt;
            return Point3d.Origin + x * p.X + y * p.Y + Normal.GetNormal() * Elevation;
        }
        public double GetBulgeAt(int index) => _verts[index].Bulge;
        public double GetStartWidthAt(int index) => _verts[index].StartW;
        public double GetEndWidthAt(int index) => _verts[index].EndW;
        public void SetBulgeAt(int index, double bulge) => _verts[index] = (_verts[index].Pt, bulge, _verts[index].StartW, _verts[index].EndW);

        private Curve Segment(int index)
        {
            var start = GetPoint3dAt(index);
            var end = GetPoint3dAt((index + 1) % _verts.Count);
            double bulge = GetBulgeAt(index);
            var chord = end - start;
            if (bulge == 0 || chord.IsZeroLength()) return new Line(start, end) { Normal = Normal };
            var normal = bulge < 0 ? -Normal.GetNormal() : Normal.GetNormal();
            double magnitude = Math.Abs(bulge);
            var center = start + chord * 0.5 + normal.CrossProduct(chord) * ((1 - magnitude * magnitude) / (4 * magnitude));
            double startAngle = CurveFrame.Angle(start - center, normal);
            return new Arc(center, normal, start.DistanceTo(center), startAngle, startAngle + 4 * Math.Atan(magnitude));
        }

        public override double Area
        {
            get
            {
                double area = 0;
                for (int i = 0; i < _verts.Count; i++)
                {
                    var a = _verts[i].Pt;
                    var b = _verts[(i + 1) % _verts.Count].Pt;
                    area += (a.X * b.Y - a.Y * b.X) * 0.5;
                    if (i < SegmentCount && GetBulgeAt(i) != 0)
                        area += Math.Sign(GetBulgeAt(i)) * Segment(i).Area;
                }
                return Math.Abs(area);
            }
        }

        public override double GetDistanceAtParameter(double param)
        {
            param = InRange(param, 0, EndParam);
            double distance = 0;
            for (int i = 0; i < param; i++)
            {
                using var segment = Segment(i);
                double fraction = Math.Min(1, param - i);
                double segmentParam = segment.StartParam + (segment.EndParam - segment.StartParam) * fraction;
                distance += segment.GetDistanceAtParameter(segmentParam);
            }
            return distance;
        }

        public override Point3d GetPointAtDist(double dist)
        {
            if (dist < 0 || !double.IsFinite(dist)) throw new ArgumentOutOfRangeException(nameof(dist));
            for (int i = 0; i < SegmentCount; i++)
            {
                using var segment = Segment(i);
                double length = segment.GetDistanceAtParameter(segment.EndParam);
                if (dist <= length) return segment.GetPointAtDist(dist);
                dist -= length;
            }
            InRange(dist, 0, 0);
            return EndPoint;
        }

        public override Extents3d GeometricExtents
        {
            get
            {
                var extents = new Extents3d(StartPoint, StartPoint);
                for (int i = 0; i < SegmentCount; i++)
                {
                    using var segment = Segment(i);
                    extents.AddExtents(segment.GeometricExtents);
                }
                return extents;
            }
        }

        public override void Explode(DBObjectCollection pieces)
        {
            for (int i = 0; i < SegmentCount; i++)
                pieces.Add(Segment(i));
        }

        public override DBObject Clone()
        {
            var copy = (Polyline)base.Clone();
            copy._verts = new(_verts);
            return copy;
        }

        public override void TransformBy(Matrix3d transform)
        {
            var (normal, scale) = CurveFrame.TransformedPlane(Normal, transform, _verts.Any(v => v.Bulge != 0));
            var (x, y) = CurveFrame.Axes(normal);
            var origin = (Point3d.Origin + Normal.GetNormal() * Elevation).TransformBy(transform);
            for (int i = 0; i < _verts.Count; i++)
            {
                var p = GetPoint3dAt(i).TransformBy(transform).GetAsVector();
                var v = _verts[i];
                _verts[i] = (new Point2d(p.DotProduct(x), p.DotProduct(y)), v.Bulge, v.StartW * scale, v.EndW * scale);
            }
            Elevation = origin.GetAsVector().DotProduct(normal);
            Normal = normal;
            ConstantWidth *= scale;
        }
    }

    public sealed class PolylineVertex3d : DBObject
    {
        public Point3d Position { get; set; }
        public PolylineVertex3d() { }
        public PolylineVertex3d(Point3d pos) => Position = pos;
    }

    public sealed class Polyline3d : Curve, IEnumerable<ObjectId>
    {
        public Poly3dType PolyType { get; set; }
        public List<Point3d> Vertices { get; private set; } = new();
        private List<PolylineVertex3d> _vertexObjects = new();
        public Polyline3d() { }
        public Polyline3d(Poly3dType type, Point3dCollection vertices, bool closed)
        {
            PolyType = type;
            Closed = closed;
            if (vertices != null) Vertices.AddRange(vertices);
        }

        public override Point3d StartPoint { get => Vertices.Count == 0 ? default : Vertices[0]; set => throw new NotSupportedException(); }
        public override Point3d EndPoint { get => Vertices.Count == 0 ? default : Vertices[Closed ? 0 : Vertices.Count - 1]; set => throw new NotSupportedException(); }
        public override double EndParam => Math.Max(0, Vertices.Count - (Closed ? 0 : 1));
        public override Extents3d GeometricExtents => CurveFrame.Extents(Vertices);

        public override double GetDistanceAtParameter(double param)
        {
            param = InRange(param, 0, EndParam);
            double distance = 0;
            for (int i = 0; i < param; i++)
                distance += Vertices[i].DistanceTo(Vertices[(i + 1) % Vertices.Count]) * Math.Min(1, param - i);
            return distance;
        }

        public override Point3d GetPointAtDist(double dist)
        {
            if (!double.IsFinite(dist) || dist < 0) throw new ArgumentOutOfRangeException(nameof(dist));
            for (int i = 0; i < EndParam; i++)
            {
                var vector = Vertices[(i + 1) % Vertices.Count] - Vertices[i];
                if (dist <= vector.Length) return Vertices[i] + vector.GetNormal() * dist;
                dist -= vector.Length;
            }
            InRange(dist, 0, 0);
            return EndPoint;
        }

        public override void Explode(DBObjectCollection pieces)
        {
            for (int i = 0; i < EndParam; i++)
                pieces.Add(new Line(Vertices[i], Vertices[(i + 1) % Vertices.Count]));
        }

        public override DBObject Clone()
        {
            var copy = (Polyline3d)base.Clone();
            copy.Vertices = new(Vertices);
            copy._vertexObjects = new();
            return copy;
        }

        public override void TransformBy(Matrix3d transform)
        {
            for (int i = 0; i < Vertices.Count; i++)
            {
                Vertices[i] = Vertices[i].TransformBy(transform);
                if (i < _vertexObjects.Count) _vertexObjects[i].Position = Vertices[i];
            }
        }

        public IEnumerator<ObjectId> GetEnumerator()
        {
            if (Database == null) yield break;
            for (int i = 0; i < Vertices.Count; i++)
            {
                if (i == _vertexObjects.Count)
                {
                    var vertex = new PolylineVertex3d(Vertices[i]) { OwnerId = ObjectId };
                    Database.RegisterObject(vertex);
                    _vertexObjects.Add(vertex);
                }
                yield return _vertexObjects[i].ObjectId;
            }
        }
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public sealed class DBText : Entity
    {
        public string TextString { get; set; } = string.Empty;
        public Point3d Position { get; set; }
        public Point3d AlignmentPoint { get; set; }
        public double Height { get; set; } = 2.5;
        public double Rotation { get; set; }
        public TextHorizontalMode HorizontalMode { get; set; }
        public TextVerticalMode VerticalMode { get; set; }
        public override void TransformBy(Matrix3d transform)
        {
            Position = Position.TransformBy(transform);
            AlignmentPoint = AlignmentPoint.TransformBy(transform);
        }
    }

    public sealed class MText : Entity
    {
        public string Contents { get; set; } = string.Empty;
        public Point3d Location { get; set; }
        public Vector3d Normal { get; set; } = Vector3d.ZAxis;
        public double TextHeight { get; set; } = 2.5;
        public double Width { get; set; }
        public double Rotation { get; set; }
        public AttachmentPoint Attachment { get; set; } = AttachmentPoint.TopLeft;
        public override void TransformBy(Matrix3d transform) { Location = Location.TransformBy(transform); }
    }

    public sealed class DBPoint : Entity
    {
        public Point3d Position { get; set; }
        public DBPoint() { }
        public DBPoint(Point3d pos) => Position = pos;
    }

    public sealed class BlockReference : Entity
    {
        private Point3d _position;
        public Point3d Position
        {
            get => _position;
            set
            {
                if (_blockTransform != null)
                    _blockTransform = Matrix3d.Displacement(value - _position) * _blockTransform;
                _position = value;
            }
        }
        public ObjectId BlockTableRecord { get; set; }
        public string Name { get; set; } = string.Empty;
        public double Rotation { get; set; }
        public Scale3d ScaleFactors { get; set; } = new(1, 1, 1);
        private Matrix3d? _blockTransform;
        public Matrix3d BlockTransform
        {
            get => _blockTransform ?? Matrix3d.Displacement(Position.GetAsVector())
                * Matrix3d.Rotation(Rotation, Vector3d.ZAxis, Point3d.Origin)
                * new Matrix3d([ScaleFactors.X, 0, 0, 0, 0, ScaleFactors.Y, 0, 0, 0, 0, ScaleFactors.Z, 0, 0, 0, 0, 1]);
            set { _blockTransform = value; _position = value.TransformPoint(Point3d.Origin); }
        }
        public AttributeCollection AttributeCollection { get; } = new();
        public BlockReference() { }
        public BlockReference(Point3d pos, ObjectId btrId) { Position = pos; BlockTableRecord = btrId; }
        public override void TransformBy(Matrix3d transform) => BlockTransform = transform * BlockTransform;

        public override void Explode(DBObjectCollection pieces)
        {
            var database = Database ?? Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument?.Database;
            if (database?.TryGetObject(BlockTableRecord) is not BlockTableRecord block) return;
            var transform = BlockTransform * Matrix3d.Displacement(-block.Origin.GetAsVector());
            foreach (var id in block)
                if (database.TryGetObject(id) is Entity { IsErased: false } entity)
                    pieces.Add(entity.GetTransformedCopy(transform));
        }
    }

    public readonly struct Scale3d
    {
        public double X { get; }
        public double Y { get; }
        public double Z { get; }
        public Scale3d(double x, double y, double z) { X = x; Y = y; Z = z; }
    }

    public sealed class AttributeCollection : List<ObjectId> { }

    public class Dimension : Entity
    {
        public string DimensionText { get; set; } = string.Empty;
        public ObjectId DimensionStyle { get; set; }
        public double Dimasz { get; set; } = 2.5;
        public int Dimdec { get; set; } = 2;
        public double Dimexe { get; set; } = 1.25;
        public double Dimexo { get; set; } = 0.625;
        public double Dimtxt { get; set; } = 2.5;
        public int Dimzin { get; set; }
    }

    public sealed class AlignedDimension : Dimension
    {
        public Point3d XLine1Point { get; set; }
        public Point3d XLine2Point { get; set; }
        public Point3d DimLinePoint { get; set; }
        public AlignedDimension() { }
        public AlignedDimension(Point3d x1, Point3d x2, Point3d dimPt, string? dimText, ObjectId dimStyle)
        { XLine1Point = x1; XLine2Point = x2; DimLinePoint = dimPt; DimensionText = dimText ?? ""; DimensionStyle = dimStyle; }
    }

    public sealed class RotatedDimension : Dimension
    {
        public double Rotation { get; set; }
        public Point3d XLine1Point { get; set; }
        public Point3d XLine2Point { get; set; }
        public Point3d DimLinePoint { get; set; }
        public RotatedDimension() { }
        public RotatedDimension(double rot, Point3d x1, Point3d x2, Point3d dimPt, string? dimText, ObjectId dimStyle)
        { Rotation = rot; XLine1Point = x1; XLine2Point = x2; DimLinePoint = dimPt; DimensionText = dimText ?? ""; DimensionStyle = dimStyle; }
    }

    public enum CellAlignment
    {
        TopLeft = 1, TopCenter = 2, TopRight = 3,
        MiddleLeft = 4, MiddleCenter = 5, MiddleRight = 6,
        BottomLeft = 7, BottomCenter = 8, BottomRight = 9
    }

    public sealed class DiametricDimension : Dimension
    {
        public Point3d ChordPoint { get; set; }
        public Point3d FarChordPoint { get; set; }
        public DiametricDimension() { }
        public DiametricDimension(Point3d chordPt, Point3d farChordPt, double leaderLen, string? dimText, ObjectId dimStyle)
        { ChordPoint = chordPt; FarChordPoint = farChordPt; DimensionText = dimText ?? ""; DimensionStyle = dimStyle; }
    }

    public sealed class RadialDimension : Dimension
    {
        public Point3d Center { get; set; }
        public Point3d ChordPoint { get; set; }
        public RadialDimension() { }
        public RadialDimension(Point3d center, Point3d chordPt, double leaderLen, string? dimText, ObjectId dimStyle)
        { Center = center; ChordPoint = chordPt; DimensionText = dimText ?? ""; DimensionStyle = dimStyle; }
    }

    public sealed class OrdinateDimension : Dimension
    {
        public bool UsingXAxis { get; set; }
        public Point3d Origin { get; set; }
        public Point3d DefiningPoint { get; set; }
        public Point3d LeaderEndPoint { get; set; }
        public OrdinateDimension() { }
        public OrdinateDimension(bool useXAxis, Point3d defPt, Point3d leaderPt, string? dimText, ObjectId dimStyle)
        { UsingXAxis = useXAxis; DefiningPoint = defPt; LeaderEndPoint = leaderPt; DimensionText = dimText ?? ""; DimensionStyle = dimStyle; }
    }

    public sealed class Table : Entity
    {
        public Point3d Position { get; set; }
        public ObjectId TableStyle { get; set; }
        public CellRange Cells { get; } = new();
        public RowCollection Rows { get; } = new();
        public int NumRows { get; private set; } = 1;
        public int NumColumns { get; private set; } = 1;
        public void SetSize(int rows, int cols) { NumRows = rows; NumColumns = cols; }
        public void SetRowHeight(double h) { }
        public void SetColumnWidth(double w) { }
        public void GenerateLayout() { }
    }

    public sealed class RowCollection
    {
        private readonly Dictionary<int, RowInfo> _rows = new();
        public int Count => _rows.Count;
        public RowInfo this[int index] => _rows.TryGetValue(index, out var r) ? r : (_rows[index] = new RowInfo());
    }

    public sealed class RowInfo
    {
        public double Height { get; set; } = 8.0;
    }

    public sealed class CellRange
    {
        private readonly Dictionary<(int, int), string> _vals = new();
        public CellIndexer this[int row, int col] => new(_vals, row, col);
    }

    public sealed class CellIndexer
    {
        private readonly Dictionary<(int, int), string> _vals;
        private readonly int _r, _c;
        public CellIndexer(Dictionary<(int, int), string> vals, int r, int c) { _vals = vals; _r = r; _c = c; }
        public string TextString { get => _vals.TryGetValue((_r, _c), out var s) ? s : ""; set => _vals[(_r, _c)] = value; }
        public double? TextHeight { get; set; }
        public CellAlignment? Alignment { get; set; }
    }

    public sealed class Xrecord : DBObject
    {
        public ResultBuffer? Data { get; set; }
    }

    public sealed class DBDictionary : DBObject, IEnumerable<DBDictionaryEntry>
    {
        private readonly Dictionary<string, ObjectId> _entries = new(StringComparer.OrdinalIgnoreCase);
        public bool Contains(string key) => _entries.ContainsKey(key);
        public ObjectId GetAt(string key) => _entries.TryGetValue(key, out var id) ? id : ObjectId.Null;
        public ObjectId SetAt(string key, DBObject obj)
        {
            var id = Database?.RegisterObject(obj) ?? new ObjectId(obj.InternalId);
            _entries[key] = id;
            return id;
        }
        public IEnumerator<DBDictionaryEntry> GetEnumerator()
        {
            foreach (var kv in _entries) yield return new DBDictionaryEntry(kv.Key, kv.Value);
        }
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public readonly struct DBDictionaryEntry
    {
        public string Key { get; }
        public ObjectId Value { get; }
        public DBDictionaryEntry(string key, ObjectId val) { Key = key; Value = val; }
    }

    public class SymbolTable : DBObject, IEnumerable<ObjectId>
    {
        protected readonly Dictionary<string, ObjectId> _records = new(StringComparer.OrdinalIgnoreCase);
        public bool Has(string name) => _records.ContainsKey(name);
        public ObjectId this[string name] => _records.TryGetValue(name, out var id) ? id : ObjectId.Null;
        public ObjectId Add(SymbolTableRecord record)
        {
            var id = Database?.RegisterObject(record) ?? new ObjectId(record.InternalId);
            if (!string.IsNullOrEmpty(record.Name)) _records[record.Name] = id;
            return id;
        }
        public IEnumerator<ObjectId> GetEnumerator() => _records.Values.GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public class SymbolTableRecord : DBObject
    {
        public string Name { get; set; } = string.Empty;
    }

    public sealed class BlockTable : SymbolTable
    {
        public ObjectId ModelSpaceId { get; }
        public BlockTable(Database db)
        {
            Database = db;
            var ms = new BlockTableRecord { Name = BlockTableRecord.ModelSpace, Database = db };
            ModelSpaceId = db.RegisterObject(ms);
            _records[BlockTableRecord.ModelSpace] = ModelSpaceId;

            var ps = new BlockTableRecord { Name = BlockTableRecord.PaperSpace, Database = db };
            _records[BlockTableRecord.PaperSpace] = db.RegisterObject(ps);
        }
    }

    public sealed class BlockTableRecord : SymbolTableRecord, IEnumerable<ObjectId>
    {
        public const string ModelSpace = "*Model_Space";
        public const string PaperSpace = "*Paper_Space";
        private readonly List<ObjectId> _entities = new();
        public Point3d Origin { get; set; }
        public string Comments { get; set; } = string.Empty;
        public ObjectId AppendEntity(Entity entity)
        {
            var id = Database?.RegisterObject(entity) ?? new ObjectId(entity.InternalId);
            entity.OwnerId = ObjectId;
            _entities.Add(id);
            return id;
        }
        public IEnumerator<ObjectId> GetEnumerator() => _entities.GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public sealed class LayerTable : SymbolTable
    {
        public LayerTable(Database db)
        {
            Database = db;
            var l0 = new LayerTableRecord { Name = "0", Database = db };
            _records["0"] = db.RegisterObject(l0);
        }
    }

    public sealed class LayerTableRecord : SymbolTableRecord
    {
        public Autodesk.AutoCAD.Colors.Color Color { get; set; } = Autodesk.AutoCAD.Colors.Color.FromColorIndex(ColorMethod.ByAci, 7);
        public LineWeight LineWeight { get; set; } = LineWeight.ByLayer;
        public ObjectId LinetypeObjectId { get; set; }
        public bool IsOff { get; set; }
        public bool IsFrozen { get; set; }
        public bool IsLocked { get; set; }
        public bool IsPlottable { get; set; } = true;
        public string Description { get; set; } = string.Empty;
    }

    public sealed class LinetypeTable : SymbolTable
    {
        public LinetypeTable(Database db)
        {
            Database = db;
            var cont = new LinetypeTableRecord { Name = "Continuous", Database = db };
            _records["Continuous"] = db.RegisterObject(cont);
        }
    }

    public sealed class LinetypeTableRecord : SymbolTableRecord { }

    public class RegappTable : SymbolTable
    {
        public RegappTable(Database db) { Database = db; }
    }

    public class RegappTableRecord : SymbolTableRecord { }

    public sealed class RegAppTable : RegappTable
    {
        public RegAppTable(Database db) : base(db) { }
    }

    public sealed class RegAppTableRecord : RegappTableRecord { }

    public sealed class PolyFaceMesh : Entity { }
    public sealed class PolygonMesh : Entity { }
    public sealed class SubDMesh : Entity
    {
        public Point3dCollection Vertices { get; } = new();
        public Int32Collection FaceArray { get; } = new();
        public int SubdivisionLevel { get; private set; }
        public override Extents3d GeometricExtents => CurveFrame.Extents(Vertices);

        public void SetSubDMesh(Point3dCollection vertices, Int32Collection faceArray, int subdivisionLevel)
        {
            ArgumentNullException.ThrowIfNull(vertices);
            ArgumentNullException.ThrowIfNull(faceArray);
            if (subdivisionLevel < 0) throw new ArgumentOutOfRangeException(nameof(subdivisionLevel));
            var points = vertices.ToArray();
            var faces = faceArray.ToArray();
            for (int i = 0; i < faces.Length;)
            {
                int count = faces[i++];
                if (count < 3 || count > faces.Length - i) throw new ArgumentException("Invalid mesh face.", nameof(faceArray));
                for (int j = 0; j < count; j++, i++)
                    if (faces[i] < 0 || faces[i] >= points.Length)
                        throw new ArgumentException("Mesh vertex index is out of range.", nameof(faceArray));
            }
            Vertices.Clear();
            Vertices.AddRange(points);
            FaceArray.Clear();
            FaceArray.AddRange(faces);
            SubdivisionLevel = subdivisionLevel;
        }

        public Solid3d ConvertToSolid(bool convertAsSmooth, bool optimize)
        {
            if (convertAsSmooth || SubdivisionLevel > 0)
                throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.NotApplicable, "Smooth subdivision conversion is unavailable.");
            var vertices = Vertices.SelectMany(global::MyCAD.AutoCAD.Compat.OcctNative.Coordinates).ToArray();
            var shape = global::MyCAD.AutoCAD.Compat.OcctNative.cad_occt_solid_from_mesh(vertices, Vertices.Count,
                FaceArray.ToArray(), FaceArray.Count, optimize ? 1 : 0);
            return Solid3d.FromShape(global::MyCAD.AutoCAD.Compat.OcctNative.Require(shape, "closed mesh conversion"));
        }

        public override void TransformBy(Matrix3d transform)
        {
            for (int i = 0; i < Vertices.Count; i++) Vertices[i] = Vertices[i].TransformBy(transform);
        }
    }
    public sealed class Leader : Entity { }
    public sealed class MLeader : Entity { }
    public sealed class Hatch : Entity { }

    public class PlotSettings : DBObject
    {
        public PlotSettings(bool modelType) { }
        public void CopyFrom(DBObject source) { }
    }

    public sealed class Layout : PlotSettings
    {
        public string LayoutName { get; set; } = "Model";
        public ObjectId BlockTableRecordId { get; set; }
        public int TabOrder { get; set; }
        public bool ModelType { get; set; }
        public string CanonicalMediaName { get; set; } = "ISO_A3_(420.00_x_297.00_MM)";
        public string PlotConfigurationName { get; set; } = "DWG To PDF.pc3";
        public Point2d PlotPaperSize { get; set; } = new(420, 297);
        public Layout() : base(false) { }
    }

    public sealed class ViewTableRecord : SymbolTableRecord
    {
        public Point2d CenterPoint { get; set; }
        public double Width { get; set; } = 1000;
        public double Height { get; set; } = 600;
        public Vector3d ViewDirection { get; set; } = Vector3d.ZAxis;
        public Point3d Target { get; set; }
    }

    public sealed class LayoutManager
    {
        public static LayoutManager Current { get; } = new();
        public string CurrentLayout { get; set; } = "Model";
        public ObjectId GetLayoutId(string name) => ObjectId.Null;
        public ObjectId CreateLayout(string name) => ObjectId.Null;
    }

    public sealed class PlotSettingsValidator
    {
        public static PlotSettingsValidator Current { get; } = new();
        public void SetPlotConfigurationName(PlotSettings ps, string device, string media) { }
        public void SetCanonicalMediaName(PlotSettings ps, string mediaName) { }
        public System.Collections.Specialized.StringCollection GetCanonicalMediaNameList(PlotSettings ps) => new();
        public void RefreshLists(PlotSettings ps) { }
    }

    public sealed class ObjectEventArgs : EventArgs
    {
        public DBObject? DBObject { get; init; }
    }

    public sealed class ObjectErasedEventArgs : EventArgs
    {
        public DBObject? DBObject { get; init; }
        public bool Erased { get; init; }
    }

    public delegate void ObjectEventHandler(object sender, ObjectEventArgs e);
    public delegate void ObjectErasedEventHandler(object sender, ObjectErasedEventArgs e);

    public abstract class TransformOverrule
    {
        public static bool Overruling { get; set; }
        public void SetXDataFilter(string registeredAppName) { }
        public void SetExtensionDictionaryEntryFilter(string entryName) { }
        public virtual void TransformBy(Entity entity, Matrix3d transform) { }
        public virtual void Explode(Entity entity, DBObjectCollection entitySet) { }
        public static void AddOverrule(RXClass targetClass, TransformOverrule overrule, bool addLast) { }
        public static void RemoveOverrule(RXClass targetClass, TransformOverrule overrule) { }
    }

    public readonly struct IdPair
    {
        public ObjectId Key { get; }
        public ObjectId Value { get; }
        public bool IsCloned { get; }
        public bool IsPrimary { get; }
        public IdPair(ObjectId key, ObjectId value, bool isCloned = true, bool isPrimary = true)
        { Key = key; Value = value; IsCloned = isCloned; IsPrimary = isPrimary; }
    }

    public sealed class IdMapping : IEnumerable<IdPair>
    {
        private readonly Dictionary<ObjectId, IdPair> _map = new();
        public IdPair this[ObjectId key] { get => _map[key]; set => _map[key] = value; }
        public bool Contains(ObjectId key) => _map.ContainsKey(key);
        public bool TryLookup(ObjectId key, out IdPair pair) => _map.TryGetValue(key, out pair);
        public IEnumerator<IdPair> GetEnumerator() => _map.Values.GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public sealed class Database : IDisposable
    {
        private readonly Dictionary<long, DBObject> _objects = new();
        public bool IsDisposed { get; private set; }
        public string Filename { get; private set; } = "Drawing1.dwg";
        public ObjectId BlockTableId { get; }
        public ObjectId LayerTableId { get; }
        public ObjectId LinetypeTableId { get; }
        public ObjectId RegappTableId { get; }
        public ObjectId RegAppTableId => RegappTableId;
        public ObjectId NamedObjectsDictionaryId { get; }
        public ObjectId LayoutDictionaryId => NamedObjectsDictionaryId;
        public ObjectId CurrentSpaceId => BlockTable.ModelSpaceId;
        public ObjectId Clayer { get; set; }
        public ObjectId Dimstyle { get; set; }
        public ObjectId Tablestyle { get; set; }
        public Handle Handseed { get; set; } = new(1000);
        public Point3d Extmin { get; set; }
        public Point3d Extmax { get; set; }
        public bool TileMode { get; set; } = true;
        public UnitsValue Insunits { get; set; } = UnitsValue.Millimeters;
        public int Measurement { get; set; } = 1;
        public TransactionManager TransactionManager { get; }
        public event ObjectEventHandler? ObjectAppended;
        public event ObjectEventHandler? ObjectModified;
        public event ObjectErasedEventHandler? ObjectErased;

        internal BlockTable BlockTable { get; }
        internal LayerTable LayerTable { get; }
        internal LinetypeTable LinetypeTable { get; }
        internal RegAppTable RegappTable { get; }
        internal DBDictionary NamedObjectsDict { get; }

        public Database(bool buildDefaultDrawing = true, bool noDocument = false)
        {
            TransactionManager = new TransactionManager(this);
            BlockTable = new BlockTable(this);
            BlockTableId = RegisterObject(BlockTable);
            LayerTable = new LayerTable(this);
            LayerTableId = RegisterObject(LayerTable);
            LinetypeTable = new LinetypeTable(this);
            LinetypeTableId = RegisterObject(LinetypeTable);
            Clayer = LayerTable["0"];
            RegappTable = new RegAppTable(this);
            RegappTableId = RegisterObject(RegappTable);
            NamedObjectsDict = new DBDictionary { Database = this };
            NamedObjectsDictionaryId = RegisterObject(NamedObjectsDict);
        }

        internal ObjectId RegisterObject(DBObject obj)
        {
            obj.Database = this;
            if (obj.ObjectId.IsNull)
                obj.ObjectId = new ObjectId(obj.InternalId, this);
            _objects[obj.InternalId] = obj;
            return obj.ObjectId;
        }

        internal DBObject? TryGetObject(ObjectId id) => _objects.TryGetValue(id.OldIdPtr, out var obj) ? obj : null;

        public bool TryGetObjectId(Handle handle, out ObjectId id)
        {
            if (_objects.ContainsKey(handle.Value))
            {
                id = new ObjectId(handle.Value, this);
                return true;
            }
            id = ObjectId.Null;
            return false;
        }

        public void DeepCloneObjects(ObjectIdCollection identifiers, ObjectId ownerId, IdMapping idMap, bool deferXlation)
        {
            var destination = ownerId.Database ?? this;
            if (destination.TryGetObject(ownerId) is not BlockTableRecord owner)
                throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.InvalidInput, "The clone destination must be a block record.");
            foreach (var id in identifiers.Distinct())
            {
                if (TryGetObject(id) is Entity { IsErased: false } source)
                {
                    if (destination != this && source is BlockReference)
                        throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.NotApplicable, "Cloning block definitions between drawings is unavailable.");
                    if (destination != this && !destination.LayerTable.Has(source.Layer) && LayerTable.Has(source.Layer))
                        destination.LayerTable.Add((LayerTableRecord)TryGetObject(LayerTable[source.Layer])!.Clone());
                    var clone = (Entity)source.Clone();
                    if (destination != this) clone.ReleaseExtensionDictionary();
                    var newId = owner.AppendEntity(clone);
                    idMap[id] = new IdPair(id, newId, true);
                }
            }
        }

        public void LoadLineTypeFile(string lineTypeName, string filename)
        {
            if (!LinetypeTable.Has(lineTypeName))
                LinetypeTable.Add(new LinetypeTableRecord { Name = lineTypeName, Database = this });
        }

        public void ReadDwgFile(string fileName, FileOpenMode mode, bool allowCPConversion, string? password)
        {
            if (!string.IsNullOrEmpty(password))
                throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.NotApplicable, "Password-protected drawings are unavailable.");
            DrawingFile.Read(this, fileName);
            Filename = fileName;
        }
        public void CloseInput(bool closeFile) { }
        public void DxfOut(string fileName, int precision, DwgVersion version) => DrawingFile.Write(this, fileName, version);
        public void DxfOut(string fileName, int precision, bool saveThumbnailImage) => DxfOut(fileName, precision, DwgVersion.Current);
        public Database Wblock(ObjectIdCollection outObjIds, Point3d basePoint)
        {
            var output = new Database { Insunits = Insunits };
            try
            {
                Wblock(output, outObjIds, basePoint, DuplicateRecordCloning.Ignore);
                return output;
            }
            catch
            {
                output.Dispose();
                throw;
            }
        }

        public void Wblock(Database outputDb, ObjectIdCollection outObjIds, Point3d basePoint, DuplicateRecordCloning drc)
        {
            var mapping = new IdMapping();
            WblockCloneObjects(outObjIds, outputDb.BlockTable.ModelSpaceId, mapping, drc, false);
            var transform = Matrix3d.Displacement(-basePoint.GetAsVector());
            foreach (IdPair pair in mapping)
                if (outputDb.TryGetObject(pair.Value) is Entity entity) entity.TransformBy(transform);
        }
        public void WblockCloneObjects(ObjectIdCollection identifiers, ObjectId ownerId, IdMapping idMap, DuplicateRecordCloning drc, bool deferXlation)
            => DeepCloneObjects(identifiers, ownerId, idMap, deferXlation);
        public void Purge(ObjectIdCollection ids) { }

        public void Dispose() { IsDisposed = true; _objects.Clear(); }
    }

    public sealed class TransactionManager
    {
        private readonly Database _db;
        public TransactionManager(Database db) => _db = db;
        public Transaction? TopTransaction => Transaction.Current;
        public Transaction StartTransaction() => new(_db);
        public Transaction StartOpenCloseTransaction() => new(_db);
    }

    public sealed class Transaction : IDisposable
    {
        [ThreadStatic]
        internal static Transaction? Current;

        private readonly Database _db;
        private readonly Transaction? _parent;
        internal List<DBObject> AddedObjects { get; } = new();
        internal HashSet<ObjectId> WrittenObjects { get; } = new();

        public Transaction(Database db)
        {
            _db = db;
            _parent = Current;
            Current = this;
        }

        public DBObject GetObject(ObjectId id, OpenMode mode, bool openErased = false)
        {
            var obj = _db.TryGetObject(id) ?? throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.NullObjectId);
            if (obj.IsErased && !openErased) throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.WasErased);
            obj.IsWriteEnabled = mode == OpenMode.ForWrite || WrittenObjects.Contains(id);
            if (mode == OpenMode.ForWrite) TrackWrite(obj);
            return obj;
        }

        internal void TrackWrite(DBObject obj)
        {
            if (ReferenceEquals(obj.Database, _db) && !obj.ObjectId.IsNull)
                WrittenObjects.Add(obj.ObjectId);
        }

        public void AddNewlyCreatedDBObject(DBObject obj, bool add)
        {
            if (add)
            {
                _db.RegisterObject(obj);
                AddedObjects.Add(obj);
            }
        }

        public void Commit()
        {
            if (_parent != null && ReferenceEquals(_parent._db, _db))
                _parent.WrittenObjects.UnionWith(WrittenObjects);
            else
                global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.CommitTransaction(_db, this);
        }

        public void Abort() { }

        public void Dispose()
        {
            if (ReferenceEquals(Current, this)) Current = _parent;
        }
    }

    public static class SymbolUtilityServices
    {
        public static ObjectId GetBlockModelSpaceId(Database db) => db.BlockTable.ModelSpaceId;
    }
}
