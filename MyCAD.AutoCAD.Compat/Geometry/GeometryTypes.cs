using System;

namespace Autodesk.AutoCAD.Geometry
{
    public readonly struct Tolerance
    {
        public static Tolerance Global => new(1e-6, 1e-6);
        public double EqualPoint { get; }
        public double EqualVector { get; }
        public Tolerance(double equalPoint, double equalVector) { EqualPoint = equalPoint; EqualVector = equalVector; }
    }

    public readonly struct Point2d : IEquatable<Point2d>
    {
        public static Point2d Origin => new(0, 0);
        public double X { get; }
        public double Y { get; }
        public Point2d(double x, double y) { X = x; Y = y; }
        public double GetDistanceTo(Point2d other) => Math.Sqrt((X - other.X) * (X - other.X) + (Y - other.Y) * (Y - other.Y));
        public Vector2d GetVectorTo(Point2d other) => new(other.X - X, other.Y - Y);
        public static Point2d operator +(Point2d p, Vector2d v) => new(p.X + v.X, p.Y + v.Y);
        public static Point2d operator -(Point2d p, Vector2d v) => new(p.X - v.X, p.Y - v.Y);
        public static Vector2d operator -(Point2d a, Point2d b) => new(a.X - b.X, a.Y - b.Y);
        public bool Equals(Point2d other) => X.Equals(other.X) && Y.Equals(other.Y);
        public override bool Equals(object? obj) => obj is Point2d p && Equals(p);
        public override int GetHashCode() => HashCode.Combine(X, Y);
        public static bool operator ==(Point2d a, Point2d b) => a.Equals(b);
        public static bool operator !=(Point2d a, Point2d b) => !a.Equals(b);
    }

    public readonly struct Vector2d : IEquatable<Vector2d>
    {
        public static Vector2d XAxis => new(1, 0);
        public static Vector2d YAxis => new(0, 1);
        public double X { get; }
        public double Y { get; }
        public double Length => Math.Sqrt(X * X + Y * Y);
        public double Angle => Math.Atan2(Y, X);
        public Vector2d(double x, double y) { X = x; Y = y; }
        public Vector2d GetNormal() => Length > 1e-12 ? new(X / Length, Y / Length) : new(0, 0);
        public double DotProduct(Vector2d o) => X * o.X + Y * o.Y;
        public static Vector2d operator +(Vector2d a, Vector2d b) => new(a.X + b.X, a.Y + b.Y);
        public static Vector2d operator -(Vector2d a, Vector2d b) => new(a.X - b.X, a.Y - b.Y);
        public static Vector2d operator *(Vector2d v, double s) => new(v.X * s, v.Y * s);
        public static Vector2d operator *(double s, Vector2d v) => new(v.X * s, v.Y * s);
        public bool Equals(Vector2d other) => X.Equals(other.X) && Y.Equals(other.Y);
        public override bool Equals(object? obj) => obj is Vector2d v && Equals(v);
        public override int GetHashCode() => HashCode.Combine(X, Y);
    }

    public readonly struct Point3d : IEquatable<Point3d>
    {
        public static Point3d Origin => new(0, 0, 0);
        public double X { get; }
        public double Y { get; }
        public double Z { get; }
        public Point3d(double x, double y, double z) { X = x; Y = y; Z = z; }
        public double DistanceTo(Point3d other) => Math.Sqrt((X - other.X) * (X - other.X) + (Y - other.Y) * (Y - other.Y) + (Z - other.Z) * (Z - other.Z));
        public Vector3d GetVectorTo(Point3d other) => new(other.X - X, other.Y - Y, other.Z - Z);
        public Vector3d GetAsVector() => new(X, Y, Z);
        public Point3d TransformBy(Matrix3d m) => m.TransformPoint(this);
        public Point3d Add(Vector3d v) => this + v;
        public bool IsEqualTo(Point3d o) => DistanceTo(o) <= Tolerance.Global.EqualPoint;
        public bool IsEqualTo(Point3d o, Tolerance tol) => DistanceTo(o) <= tol.EqualPoint;
        public static Point3d operator +(Point3d p, Vector3d v) => new(p.X + v.X, p.Y + v.Y, p.Z + v.Z);
        public static Point3d operator -(Point3d p, Vector3d v) => new(p.X - v.X, p.Y - v.Y, p.Z - v.Z);
        public static Vector3d operator -(Point3d a, Point3d b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        public bool Equals(Point3d other) => X.Equals(other.X) && Y.Equals(other.Y) && Z.Equals(other.Z);
        public override bool Equals(object? obj) => obj is Point3d p && Equals(p);
        public override int GetHashCode() => HashCode.Combine(X, Y, Z);
        public static bool operator ==(Point3d a, Point3d b) => a.Equals(b);
        public static bool operator !=(Point3d a, Point3d b) => !a.Equals(b);
        public override string ToString() => $"({X:F3}, {Y:F3}, {Z:F3})";
    }

    public readonly struct Vector3d : IEquatable<Vector3d>
    {
        public static Vector3d XAxis => new(1, 0, 0);
        public static Vector3d YAxis => new(0, 1, 0);
        public static Vector3d ZAxis => new(0, 0, 1);
        public double X { get; }
        public double Y { get; }
        public double Z { get; }
        public double Length => Math.Sqrt(X * X + Y * Y + Z * Z);
        public Vector3d(double x, double y, double z) { X = x; Y = y; Z = z; }
        public Vector3d GetNormal() => Length > 1e-12 ? new(X / Length, Y / Length, Z / Length) : new(0, 0, 0);
        public double DotProduct(Vector3d o) => X * o.X + Y * o.Y + Z * o.Z;
        public Vector3d CrossProduct(Vector3d o) => new(Y * o.Z - Z * o.Y, Z * o.X - X * o.Z, X * o.Y - Y * o.X);
        public double GetAngleTo(Vector3d o)
        {
            double d = Length * o.Length;
            if (d < 1e-12) return 0;
            return Math.Acos(Math.Clamp(DotProduct(o) / d, -1.0, 1.0));
        }
        public double GetAngleTo(Vector3d o, Vector3d refVector)
        {
            double ang = GetAngleTo(o);
            return CrossProduct(o).DotProduct(refVector) < 0 ? (2.0 * Math.PI - ang) : ang;
        }
        public Vector3d RotateBy(double angle, Vector3d axis) => Matrix3d.Rotation(angle, axis, Point3d.Origin).TransformVector(this);
        public Vector3d GetPerpendicularVector() => Math.Abs(X) < 0.9 ? CrossProduct(XAxis).GetNormal() : CrossProduct(YAxis).GetNormal();
        public Vector3d Negate() => -this;
        public bool IsEqualTo(Vector3d o) => (this - o).Length <= Tolerance.Global.EqualVector;
        public bool IsEqualTo(Vector3d o, Tolerance tol) => (this - o).Length <= tol.EqualVector;
        public bool IsZeroLength() => Length <= 1e-12;
        public bool IsParallelTo(Vector3d o) => Math.Abs(GetNormal().DotProduct(o.GetNormal())) > 1.0 - 1e-6;
        public bool IsParallelTo(Vector3d o, Tolerance tol) => Math.Abs(GetNormal().DotProduct(o.GetNormal())) > 1.0 - tol.EqualVector;
        public Vector3d TransformBy(Matrix3d m) => m.TransformVector(this);
        public static Vector3d operator +(Vector3d a, Vector3d b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
        public static Vector3d operator -(Vector3d a, Vector3d b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        public static Vector3d operator -(Vector3d v) => new(-v.X, -v.Y, -v.Z);
        public static Vector3d operator *(Vector3d v, double s) => new(v.X * s, v.Y * s, v.Z * s);
        public static Vector3d operator *(double s, Vector3d v) => new(v.X * s, v.Y * s, v.Z * s);
        public static Vector3d operator /(Vector3d v, double s) => new(v.X / s, v.Y / s, v.Z / s);
        public bool Equals(Vector3d other) => X.Equals(other.X) && Y.Equals(other.Y) && Z.Equals(other.Z);
        public override bool Equals(object? obj) => obj is Vector3d v && Equals(v);
        public override int GetHashCode() => HashCode.Combine(X, Y, Z);
        public static bool operator ==(Vector3d a, Vector3d b) => a.Equals(b);
        public static bool operator !=(Vector3d a, Vector3d b) => !a.Equals(b);
    }

    public readonly struct CoordinateSystem3d
    {
        public Point3d Origin { get; }
        public Vector3d Xaxis { get; }
        public Vector3d Yaxis { get; }
        public Vector3d Zaxis { get; }
        public CoordinateSystem3d(Point3d origin, Vector3d xaxis, Vector3d yaxis)
        {
            Origin = origin; Xaxis = xaxis; Yaxis = yaxis; Zaxis = xaxis.CrossProduct(yaxis).GetNormal();
        }
    }

    public sealed class Matrix3d
    {
        private readonly double[] _m; // row-major 4x4
        public static Matrix3d Identity => new(new double[] { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 });
        public Matrix3d(double[] values)
        {
            _m = new double[16];
            if (values != null) Array.Copy(values, _m, Math.Min(values.Length, 16));
        }
        public double this[int row, int col] => _m[row * 4 + col];
        public double[] ToArray() => (double[])_m.Clone();
        public bool HasValue => true;
        public Matrix3d Value => this;
        public double GetScale() => new Vector3d(_m[0], _m[4], _m[8]).Length;
        public static Matrix3d PlaneToWorld(Plane p)
        {
            var cs = p.GetCoordinateSystem();
            return AlignCoordinateSystem(Point3d.Origin, Vector3d.XAxis, Vector3d.YAxis, Vector3d.ZAxis, cs.Origin, cs.Xaxis, cs.Yaxis, cs.Zaxis);
        }
        public static Matrix3d WorldToPlane(Plane p) => PlaneToWorld(p).Inverse();
        public bool IsEqualTo(Matrix3d other)
        {
            for (int i = 0; i < 16; i++)
                if (Math.Abs(_m[i] - other._m[i]) > 1e-6) return false;
            return true;
        }
        public CoordinateSystem3d CoordinateSystem3d => new(
            new Point3d(_m[3], _m[7], _m[11]),
            new Vector3d(_m[0], _m[4], _m[8]),
            new Vector3d(_m[1], _m[5], _m[9]));

        public static Matrix3d Displacement(Vector3d v) =>
            new(new double[] { 1,0,0,v.X, 0,1,0,v.Y, 0,0,1,v.Z, 0,0,0,1 });

        public static Matrix3d Scaling(double scale, Point3d center)
        {
            double tx = center.X * (1 - scale), ty = center.Y * (1 - scale), tz = center.Z * (1 - scale);
            return new(new double[] { scale,0,0,tx, 0,scale,0,ty, 0,0,scale,tz, 0,0,0,1 });
        }

        public static Matrix3d Rotation(double angle, Vector3d axis, Point3d center)
        {
            var u = axis.GetNormal();
            double c = Math.Cos(angle), s = Math.Sin(angle), t = 1 - c;
            double x = u.X, y = u.Y, z = u.Z;
            var rot = new Matrix3d(new double[] {
                t*x*x+c, t*x*y-s*z, t*x*z+s*y, 0,
                t*x*y+s*z, t*y*y+c, t*y*z-s*x, 0,
                t*x*z-s*y, t*y*z+s*x, t*z*z+c, 0,
                0,0,0,1
            });
            if (center == Point3d.Origin) return rot;
            return Displacement(center.GetAsVector()) * rot * Displacement(-center.GetAsVector());
        }

        public static Matrix3d AlignCoordinateSystem(Point3d fromOrigin, Vector3d fromX, Vector3d fromY, Vector3d fromZ,
            Point3d toOrigin, Vector3d toX, Vector3d toY, Vector3d toZ)
        {
            var toMat = new Matrix3d(new double[] {
                toX.X, toY.X, toZ.X, toOrigin.X,
                toX.Y, toY.Y, toZ.Y, toOrigin.Y,
                toX.Z, toY.Z, toZ.Z, toOrigin.Z,
                0,0,0,1
            });
            var from = new Matrix3d(new double[] {
                fromX.X, fromY.X, fromZ.X, fromOrigin.X,
                fromX.Y, fromY.Y, fromZ.Y, fromOrigin.Y,
                fromX.Z, fromY.Z, fromZ.Z, fromOrigin.Z,
                0,0,0,1
            });
            return toMat * from.Inverse();
        }

        public Matrix3d PreMultiplyBy(Matrix3d left) => left * this;
        public Matrix3d PostMultiplyBy(Matrix3d right) => this * right;
        public Matrix3d Inverse()
        {
            var x = new Vector3d(_m[0], _m[4], _m[8]);
            var y = new Vector3d(_m[1], _m[5], _m[9]);
            var z = new Vector3d(_m[2], _m[6], _m[10]);
            var r0 = y.CrossProduct(z);
            var r1 = z.CrossProduct(x);
            var r2 = x.CrossProduct(y);
            double determinant = x.DotProduct(r0);
            if (!double.IsFinite(determinant) || determinant == 0)
                throw new Autodesk.AutoCAD.Runtime.Exception(Autodesk.AutoCAD.Runtime.ErrorStatus.InvalidInput, "The matrix is singular.");
            var t = new Vector3d(_m[3], _m[7], _m[11]);
            r0 /= determinant;
            r1 /= determinant;
            r2 /= determinant;
            return new([r0.X, r0.Y, r0.Z, -r0.DotProduct(t),
                        r1.X, r1.Y, r1.Z, -r1.DotProduct(t),
                        r2.X, r2.Y, r2.Z, -r2.DotProduct(t), 0, 0, 0, 1]);
        }

        public Point3d TransformPoint(Point3d p) => new(
            _m[0]*p.X + _m[1]*p.Y + _m[2]*p.Z + _m[3],
            _m[4]*p.X + _m[5]*p.Y + _m[6]*p.Z + _m[7],
            _m[8]*p.X + _m[9]*p.Y + _m[10]*p.Z + _m[11]);

        public Vector3d TransformVector(Vector3d v) => new(
            _m[0]*v.X + _m[1]*v.Y + _m[2]*v.Z,
            _m[4]*v.X + _m[5]*v.Y + _m[6]*v.Z,
            _m[8]*v.X + _m[9]*v.Y + _m[10]*v.Z);

        public static Matrix3d operator *(Matrix3d a, Matrix3d b)
        {
            var r = new double[16];
            for (int row = 0; row < 4; row++)
                for (int col = 0; col < 4; col++)
                    for (int k = 0; k < 4; k++)
                        r[row*4+col] += a._m[row*4+k] * b._m[k*4+col];
            return new(r);
        }
    }

    public sealed class Plane
    {
        public Point3d PointOnPlane { get; }
        public Vector3d Normal { get; }
        public Plane() : this(Point3d.Origin, Vector3d.ZAxis) { }
        public Plane(Point3d origin, Vector3d normal) { PointOnPlane = origin; Normal = normal.GetNormal(); }
        public Plane(Point3d origin, Vector3d xAxis, Vector3d yAxis)
            : this(origin, xAxis.CrossProduct(yAxis)) { }
        public CoordinateSystem3d GetCoordinateSystem()
        {
            var reference = Math.Abs(Normal.X) < 1.0 / 64 && Math.Abs(Normal.Y) < 1.0 / 64
                ? Vector3d.YAxis : Vector3d.ZAxis;
            var x = reference.CrossProduct(Normal).GetNormal();
            var y = Normal.CrossProduct(x).GetNormal();
            return new CoordinateSystem3d(PointOnPlane, x, y);
        }
    }

    public sealed class Point3dCollection : System.Collections.Generic.List<Point3d>
    {
        public Point3dCollection() { }
        public Point3dCollection(System.Collections.Generic.IEnumerable<Point3d> items) : base(items) { }
    }

    public sealed class IntegerCollection : System.Collections.Generic.List<int>
    {
        public IntegerCollection() { }
        public IntegerCollection(System.Collections.Generic.IEnumerable<int> items) : base(items) { }
    }

    public sealed class Int32Collection : System.Collections.Generic.List<int>
    {
        public Int32Collection() { }
        public Int32Collection(System.Collections.Generic.IEnumerable<int> items) : base(items) { }
    }
}
