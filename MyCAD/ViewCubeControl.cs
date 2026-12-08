using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;

namespace MyCAD.CSharp
{
    public sealed class ViewCubeControl : Canvas
    {
        private readonly struct V3
        {
            public readonly double X, Y, Z;
            public V3(double x, double y, double z) { X = x; Y = y; Z = z; }
            public static V3 operator +(V3 a, V3 b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
            public static V3 operator -(V3 a, V3 b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
            public static V3 operator -(V3 a) => new(-a.X, -a.Y, -a.Z);
            public static V3 operator *(V3 a, double s) => new(a.X * s, a.Y * s, a.Z * s);
            public double Dot(V3 b) => X * b.X + Y * b.Y + Z * b.Z;
            public V3 Cross(V3 b) => new(Y * b.Z - Z * b.Y, Z * b.X - X * b.Z, X * b.Y - Y * b.X);
            public double Length => Math.Sqrt(X * X + Y * Y + Z * Z);
            public V3 Normalized() { double l = Length; return l > 1e-12 ? this * (1.0 / l) : new V3(0, 0, 1); }
            public static readonly V3 UnitX = new(1, 0, 0), UnitY = new(0, 1, 0), UnitZ = new(0, 0, 1);
        }

        private readonly struct Quat
        {
            public readonly double W, X, Y, Z;
            public Quat(double w, double x, double y, double z) { W = w; X = x; Y = y; Z = z; }

            public static Quat FromBasis(V3 r, V3 u, V3 e)
            {
                double m00 = r.X, m01 = u.X, m02 = e.X;
                double m10 = r.Y, m11 = u.Y, m12 = e.Y;
                double m20 = r.Z, m21 = u.Z, m22 = e.Z;
                double tr = m00 + m11 + m22;
                if (tr > 0)
                {
                    double s = Math.Sqrt(tr + 1.0) * 2;
                    return new Quat(0.25 * s, (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s).Norm();
                }
                if (m00 > m11 && m00 > m22)
                {
                    double s = Math.Sqrt(1.0 + m00 - m11 - m22) * 2;
                    return new Quat((m21 - m12) / s, 0.25 * s, (m01 + m10) / s, (m02 + m20) / s).Norm();
                }
                if (m11 > m22)
                {
                    double s = Math.Sqrt(1.0 + m11 - m00 - m22) * 2;
                    return new Quat((m02 - m20) / s, (m01 + m10) / s, 0.25 * s, (m12 + m21) / s).Norm();
                }
                double s2 = Math.Sqrt(1.0 + m22 - m00 - m11) * 2;
                return new Quat((m10 - m01) / s2, (m02 + m20) / s2, (m12 + m21) / s2, 0.25 * s2).Norm();
            }

            public Quat Norm()
            {
                double l = Math.Sqrt(W * W + X * X + Y * Y + Z * Z);
                return l > 1e-12 ? new Quat(W / l, X / l, Y / l, Z / l) : new Quat(1, 0, 0, 0);
            }

            public static Quat Slerp(Quat a, Quat b, double t)
            {
                double dot = a.W * b.W + a.X * b.X + a.Y * b.Y + a.Z * b.Z;
                if (dot < 0) { b = new Quat(-b.W, -b.X, -b.Y, -b.Z); dot = -dot; }
                if (dot > 0.9995)
                    return new Quat(a.W + (b.W - a.W) * t, a.X + (b.X - a.X) * t, a.Y + (b.Y - a.Y) * t, a.Z + (b.Z - a.Z) * t).Norm();
                double th = Math.Acos(dot), s = Math.Sin(th);
                double wa = Math.Sin((1 - t) * th) / s, wb = Math.Sin(t * th) / s;
                return new Quat(a.W * wa + b.W * wb, a.X * wa + b.X * wb, a.Y * wa + b.Y * wb, a.Z * wa + b.Z * wb);
            }

            public V3 Rotate(V3 v)
            {
                var qv = new V3(X, Y, Z);
                V3 t = qv.Cross(v) * 2;
                return v + t * W + qv.Cross(t);
            }
        }

        private sealed record RegionTag(int X, int Y, int Z);
        private sealed record LetterTag(double X, double Y);
        private enum ArrowKind { Up, Down, Left, Right, RollCcw, RollCw }
        private sealed record ArrowTag(ArrowKind Kind);
        private const string CompassTag = "compass";
        private const string HomeTag = "home";

        private enum DragKind { None, Cube, Compass }

        private const double CubePx = 25.0;          
        private const double RegionEdge = 0.6;       
        private const double CompassRadius = 1.98;   
        private double Cx => Width * 0.5;
        private const double Cy = 86.0;

        private static readonly Color FaceBase = Color.FromRgb(218, 222, 228);
        private static readonly Color HoverFill = Color.FromArgb(185, 108, 170, 235);
        private static readonly Color EdgeStroke = Color.FromRgb(128, 136, 148);
        private static readonly Brush LabelBrush = Freeze(new SolidColorBrush(Color.FromRgb(56, 62, 74)));
        private static readonly Brush ArrowBrush = Freeze(new SolidColorBrush(Color.FromRgb(220, 224, 230)));
        private static readonly Brush ArrowHoverBrush = Freeze(new SolidColorBrush(Color.FromRgb(108, 170, 235)));
        private static readonly Brush CompassBrush = Freeze(new SolidColorBrush(Color.FromArgb(130, 108, 116, 128)));
        private static readonly Brush CompassHoverBrush = Freeze(new SolidColorBrush(Color.FromArgb(190, 96, 132, 178)));
        private static readonly Brush LetterBrush = Freeze(new SolidColorBrush(Color.FromRgb(220, 224, 232)));

        private static Brush Freeze(Brush b) { b.Freeze(); return b; }

        private V3 _eye = new V3(1, -1, 1).Normalized();   
        private V3 _up;
        private bool _perspective = true;
        private bool _orthoFacesMode;
        private V3 _homeEye = new V3(1, -1, 1).Normalized(); // SE Isometric (mac dinh Home cua AutoCAD)
        private V3 _homeUp;

        private object? _hoverTag;
        private readonly List<(Point Pos, double Radius, object Tag)> _hotspots = new();
        private DragKind _drag = DragKind.None;
        private object? _pressTag;
        private Point _pressPos, _lastPos;
        private bool _moved;

        private bool _animating;
        private Quat _animFrom, _animTo;
        private DateTime _animStart;
        private Action? _animDone;
        private static readonly TimeSpan AnimDuration = TimeSpan.FromMilliseconds(350);
 
        public event Action<(double X, double Y, double Z), (double X, double Y, double Z)>? ViewChanging;
        public event Action<bool>? ProjectionRequested;
        public event Action? ZoomExtentsRequested;

        public double InactiveOpacity
        {
            get => _inactiveOpacity;
            set { _inactiveOpacity = Math.Clamp(value, 0.1, 1.0); if (!IsMouseOver) Opacity = _inactiveOpacity; }
        }
        private double _inactiveOpacity = 0.6;

        public bool IsInteracting => _drag != DragKind.None || _pressTag != null || _animating;

        public bool PerspectiveWithOrthoFaces
        {
            get => _orthoFacesMode;
            set => _orthoFacesMode = value;
        }

        public ViewCubeControl()
        {
            Width = 180;
            Height = 182;
            Background = new SolidColorBrush(Color.FromArgb(1, 0, 0, 0));
            Cursor = Cursors.Arrow;
            Opacity = _inactiveOpacity;
            _up = TurntableUp(_eye, V3.UnitZ);
            _homeUp = TurntableUp(_homeEye, V3.UnitZ);

            MouseDown += OnMouseDown;
            MouseMove += OnMouseMove;
            MouseUp += OnMouseUp;
            MouseEnter += (_, _) => { Opacity = 1.0; Redraw(); };
            MouseLeave += (_, _) =>
            {
                Opacity = _inactiveOpacity;
                if (_hoverTag != null) _hoverTag = null;
                Redraw();
            };
            ContextMenu = BuildContextMenu();

            Redraw();
        }

        public void SyncCamera(double px, double py, double pz, double tx, double ty, double tz,
                               double ux, double uy, double uz, bool perspective)
        {
            _perspective = perspective;
            if (IsInteracting) return;
            var eye = new V3(px - tx, py - ty, pz - tz);
            if (eye.Length < 1e-12) return;
            eye = eye.Normalized();
            var up = Orthonormal(eye, new V3(ux, uy, uz), _up);
            if ((eye - _eye).Length < 1e-5 && (up - _up).Length < 1e-5) return;
            _eye = eye;
            _up = up;
            Redraw();
        }

        public void SetAngles(float yawDeg, float pitchDeg)
        {
            if (IsInteracting) return;
            _eye = EyeFromYawPitch(yawDeg, pitchDeg);
            _up = TurntableUp(_eye, _up);
            Redraw();
        }

        public void GoHome() =>
            AnimateTo(_homeEye, _homeUp, () => ZoomExtentsRequested?.Invoke());

        public void SetCurrentAsHome() { _homeEye = _eye; _homeUp = _up; }

        private static V3 EyeFromYawPitch(double yawDeg, double pitchDeg)
        {
            double y = yawDeg * Math.PI / 180.0, p = Math.Clamp(pitchDeg, -90, 90) * Math.PI / 180.0;
            return new V3(Math.Cos(p) * Math.Cos(y), Math.Cos(p) * Math.Sin(y), Math.Sin(p));
        }

        private static (double Yaw, double Pitch) YawPitch(V3 eye, V3 up)
        {
            double pitch = Math.Asin(Math.Clamp(eye.Z, -1, 1)) * 180 / Math.PI;
            double xy = Math.Sqrt(eye.X * eye.X + eye.Y * eye.Y);
            double yaw = xy > 1e-6
                ? Math.Atan2(eye.Y, eye.X) * 180 / Math.PI
                : (eye.Z > 0 ? Math.Atan2(-up.Y, -up.X) : Math.Atan2(up.Y, up.X)) * 180 / Math.PI;
            return (yaw, pitch);
        }

        private static V3 TurntableUp(V3 eye, V3 prevUp)
        {
            V3 z = V3.UnitZ;
            V3 up = z - eye * z.Dot(eye);
            if (up.Length > 1e-4) return up.Normalized();
            return Orthonormal(eye, prevUp, V3.UnitY);
        }

        private static V3 Orthonormal(V3 eye, V3 up, V3 fallback)
        {
            V3 u = up - eye * up.Dot(eye);
            if (u.Length < 1e-6) u = fallback - eye * fallback.Dot(eye);
            if (u.Length < 1e-6) u = V3.UnitX - eye * V3.UnitX.Dot(eye);
            return u.Normalized();
        }

        private static V3 SnapToAxis(V3 v)
        {
            double ax = Math.Abs(v.X), ay = Math.Abs(v.Y), az = Math.Abs(v.Z);
            if (ax >= ay && ax >= az) return new V3(Math.Sign(v.X), 0, 0);
            if (ay >= az) return new V3(0, Math.Sign(v.Y), 0);
            return new V3(0, 0, Math.Sign(v.Z));
        }

        private V3 Right => _up.Cross(_eye).Normalized();   // r = u x e (he phai: r x u = e)

        private bool IsFaceAligned
        {
            get
            {
                double m = Math.Max(Math.Abs(_eye.X), Math.Max(Math.Abs(_eye.Y), Math.Abs(_eye.Z)));
                return m > 0.9999;
            }
        }

        // Up cho huong nhin moi khi bam vung khoi (giu lien tuc nhu AutoCAD)
        private V3 UpForDirection(V3 eye)
        {
            if (Math.Abs(eye.Z) < 0.9999) return TurntableUp(eye, _up);
            // Nhin thang Top/Bottom: lay up cu neu nam ngang, khong thi lay huong nhin ngang cu
            V3 hint = Math.Abs(_up.Z) < 0.5 ? new V3(_up.X, _up.Y, 0) : new V3(-_eye.X, -_eye.Y, 0);
            if (hint.Length < 1e-6) hint = V3.UnitY;
            // Uu tien Y khi hoa (vd. tu SE Iso len Top -> +Y huong len, dung nhu AutoCAD)
            if (Math.Abs(Math.Abs(hint.X) - Math.Abs(hint.Y)) < 1e-3) return new V3(0, Math.Sign(hint.Y), 0);
            return SnapToAxis(hint);
        }

        private Point Project(V3 p)
        {
            V3 r = Right;
            return new Point(Cx + CubePx * p.Dot(r), Cy - CubePx * p.Dot(_up));
        }

        private Vector ProjectDir(V3 v)
        {
            V3 r = Right;
            return new Vector(v.Dot(r), -v.Dot(_up));
        }

        // ================================================================ Animation
        private void AnimateTo(V3 eye, V3 up, Action? done = null)
        {
            eye = eye.Normalized();
            up = Orthonormal(eye, up, _up);
            _animFrom = Quat.FromBasis(Right, _up, _eye);
            _animTo = Quat.FromBasis(up.Cross(eye).Normalized(), up, eye);
            _animStart = DateTime.UtcNow;
            _animDone = done;
            if (!_animating)
            {
                _animating = true;
                CompositionTarget.Rendering += OnAnimFrame;
            }
        }

        private void OnAnimFrame(object? sender, EventArgs e)
        {
            double t = (DateTime.UtcNow - _animStart).TotalMilliseconds / AnimDuration.TotalMilliseconds;
            bool finished = t >= 1.0;
            t = Math.Clamp(t, 0, 1);
            double s = t * t * (3 - 2 * t);   // smoothstep
            Quat q = Quat.Slerp(_animFrom, _animTo, s);
            _eye = q.Rotate(V3.UnitZ).Normalized();
            _up = q.Rotate(V3.UnitY).Normalized();
            Redraw();
            RaiseView();
            if (!finished) return;

            CompositionTarget.Rendering -= OnAnimFrame;
            _animating = false;
            if (_orthoFacesMode) RequestProjection(!IsFaceAligned);
            var done = _animDone;
            _animDone = null;
            done?.Invoke();
        }

        private void RaiseView() => ViewChanging?.Invoke((_eye.X, _eye.Y, _eye.Z), (_up.X, _up.Y, _up.Z));

        private void RequestProjection(bool perspective)
        {
            if (perspective == _perspective) return;
            _perspective = perspective;
            ProjectionRequested?.Invoke(perspective);
        }

        // ================================================================ Draw
        public void Redraw()
        {
            Children.Clear();
            _hotspots.Clear();
            DrawCompass();
            DrawCube();
            if (IsFaceAligned) DrawFaceArrows();
            DrawHome();
            DrawWcsLabel();
        }

        private static readonly (V3 N, V3 A, V3 B, V3 LabelX, V3 LabelDown, string Text)[] Faces =
        {
            (new V3( 0, 0, 1), V3.UnitX, V3.UnitY, new V3( 1, 0, 0), new V3(0, -1,  0), "TOP"),
            (new V3( 0, 0,-1), V3.UnitX, V3.UnitY, new V3( 1, 0, 0), new V3(0,  1,  0), "BOTTOM"),
            (new V3( 0,-1, 0), V3.UnitX, V3.UnitZ, new V3( 1, 0, 0), new V3(0,  0, -1), "FRONT"),
            (new V3( 0, 1, 0), V3.UnitX, V3.UnitZ, new V3(-1, 0, 0), new V3(0,  0, -1), "BACK"),
            (new V3( 1, 0, 0), V3.UnitY, V3.UnitZ, new V3( 0, 1, 0), new V3(0,  0, -1), "RIGHT"),
            (new V3(-1, 0, 0), V3.UnitY, V3.UnitZ, new V3( 0,-1, 0), new V3(0,  0, -1), "LEFT"),
        };

        private void DrawCube()
        {
            var hover = _hoverTag as RegionTag;
            double[] cuts = { -1, -RegionEdge, RegionEdge, 1 };
            foreach (var f in Faces.Select(face => (f: face, dot: face.N.Dot(_eye))).Where(x => x.dot > 0.01).OrderBy(x => x.dot))
            {
                var (n, a, b, lx, ld, text) = f.f;
                double shade = 0.80 + 0.20 * f.dot;
                var baseColor = Color.FromRgb((byte)(FaceBase.R * shade), (byte)(FaceBase.G * shade), (byte)(FaceBase.B * shade));

                // Smooth shaded face background (no permanent 3x3 grid lines)
                Children.Add(new Polygon
                {
                    Points = new PointCollection { Project(n - a - b), Project(n + a - b), Project(n + a + b), Project(n - a + b) },
                    Fill = new SolidColorBrush(baseColor),
                    Stroke = new SolidColorBrush(EdgeStroke),
                    StrokeThickness = 0.9,
                    StrokeLineJoin = PenLineJoin.Round,
                    IsHitTestVisible = false
                });

                // Subtle inner center square in face-aligned view matching AutoCAD
                if (IsFaceAligned)
                {
                    Children.Add(new Polygon
                    {
                        Points = new PointCollection
                        {
                            Project(n - a * RegionEdge - b * RegionEdge), Project(n + a * RegionEdge - b * RegionEdge),
                            Project(n + a * RegionEdge + b * RegionEdge), Project(n - a * RegionEdge + b * RegionEdge)
                        },
                        Fill = new SolidColorBrush(Color.FromArgb(48, 108, 120, 138)),
                        IsHitTestVisible = false
                    });
                }

                // 9 hit-test regions (transparent unless hovered)
                for (int i = 0; i < 3; i++)
                for (int j = 0; j < 3; j++)
                {
                    double u0 = cuts[i], u1 = cuts[i + 1], v0 = cuts[j], v1 = cuts[j + 1];
                    V3 dir = n + a * (i - 1) + b * (j - 1);
                    var tag = new RegionTag((int)Math.Round(dir.X), (int)Math.Round(dir.Y), (int)Math.Round(dir.Z));
                    bool hot = hover != null && hover == tag;
                    var poly = new Polygon
                    {
                        Points = new PointCollection
                        {
                            Project(n + a * u0 + b * v0), Project(n + a * u1 + b * v0),
                            Project(n + a * u1 + b * v1), Project(n + a * u0 + b * v1)
                        },
                        Fill = hot ? new SolidColorBrush(HoverFill) : Brushes.Transparent,
                        Tag = tag
                    };
                    Children.Add(poly);
                }

                AddFaceLabel(n, lx, ld, text);
            }
        }

        // Chu nam tren mat khoi: anh xa affine theo 2 truc cua mat (chieu song song nen la affine)
        private void AddFaceLabel(V3 n, V3 axisX, V3 axisDown, string text)
        {
            var tb = new TextBlock
            {
                Text = text,
                FontSize = 12,
                FontWeight = FontWeights.Bold,
                FontFamily = new FontFamily("Segoe UI"),
                Foreground = LabelBrush,
                IsHitTestVisible = false
            };
            tb.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
            double w = Math.Max(1, tb.DesiredSize.Width), h = Math.Max(1, tb.DesiredSize.Height);
            double unitsPerPx = Math.Min(1.45 / w, 0.62 / h);       // vua trong o giua mat
            double k = unitsPerPx * CubePx;
            Vector ax = ProjectDir(axisX) * k, ay = ProjectDir(axisDown) * k;
            Point c = Project(n);
            var m = new Matrix(ax.X, ax.Y, ay.X, ay.Y,
                               c.X - (w * 0.5 * ax.X + h * 0.5 * ay.X),
                               c.Y - (w * 0.5 * ax.Y + h * 0.5 * ay.Y));
            if (Math.Abs(m.Determinant) < 1e-3) return;              // mat gan nhu song song tia nhin
            tb.RenderTransform = new MatrixTransform(m);
            SetLeft(tb, 0);
            SetTop(tb, 0);
            Children.Add(tb);
        }

        private void DrawCompass()
        {
            bool hot = Equals(_hoverTag, CompassTag);
            var pts = new PointCollection();
            for (int i = 0; i <= 72; i++)
            {
                double t = i * Math.PI * 2 / 72;
                pts.Add(Project(new V3(CompassRadius * Math.Cos(t), CompassRadius * Math.Sin(t), -1)));
            }
            Children.Add(new Polyline
            {
                Points = pts,
                Stroke = hot ? CompassHoverBrush : CompassBrush,
                StrokeThickness = 11,
                StrokeLineJoin = PenLineJoin.Round,
                Tag = CompassTag
            });

            foreach (var (label, wx, wy) in new[] { ("N", 0.0, 1.0), ("E", 1.0, 0.0), ("S", 0.0, -1.0), ("W", -1.0, 0.0) })
            {
                var tag = new LetterTag(wx, wy);
                Point p = Project(new V3(wx * CompassRadius, wy * CompassRadius, -1));
                var tb = new TextBlock
                {
                    Text = label,
                    FontSize = 13,
                    FontWeight = FontWeights.Bold,
                    Foreground = Equals(_hoverTag, tag) ? ArrowHoverBrush : LetterBrush,
                    Background = Brushes.Transparent,
                    Tag = tag,
                    Cursor = Cursors.Hand
                };
                tb.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                SetLeft(tb, p.X - tb.DesiredSize.Width / 2);
                SetTop(tb, p.Y - tb.DesiredSize.Height / 2);
                Children.Add(tb);
                _hotspots.Add((p, 16.0, tag));
            }
        }

        private void DrawFaceArrows()
        {
            // 4 triangles around cube with generous 22x22 hit target + proximity hotspot
            double d = CubePx + 7.0, s = 5.5;
            void Tri(ArrowKind kind, Vector dir)
            {
                Vector perp = new(-dir.Y, dir.X);
                Point center = new Point(Cx, Cy) + dir * (d + s * 0.5);
                Point tip = new Point(Cx, Cy) + dir * (d + s);
                Point b0 = new Point(Cx, Cy) + dir * d + perp * s;
                Point b1 = new Point(Cx, Cy) + dir * d - perp * s;
                var tag = new ArrowTag(kind);

                var hit = new Rectangle { Width = 24, Height = 24, Fill = new SolidColorBrush(Color.FromArgb(1, 0, 0, 0)), Tag = tag, Cursor = Cursors.Hand };
                SetLeft(hit, center.X - 12);
                SetTop(hit, center.Y - 12);
                Children.Add(hit);
                _hotspots.Add((center, 18.0, tag));

                Children.Add(new Polygon
                {
                    Points = new PointCollection { tip, b0, b1 },
                    Fill = Equals(_hoverTag, tag) ? ArrowHoverBrush : ArrowBrush,
                    IsHitTestVisible = false
                });
            }
            Tri(ArrowKind.Up, new Vector(0, -1));
            Tri(ArrowKind.Down, new Vector(0, 1));
            Tri(ArrowKind.Left, new Vector(-1, 0));
            Tri(ArrowKind.Right, new Vector(1, 0));

            // 2 curved roll arcs at top-right along concentric circle (always visible, wide 22px hit area)
            AddCurvedRollArc(ArrowKind.RollCcw, 74, 50, ccw: true);
            AddCurvedRollArc(ArrowKind.RollCw, 40, 16, ccw: false);
        }

        private void AddCurvedRollArc(ArrowKind kind, double startDeg, double endDeg, bool ccw)
        {
            var tag = new ArrowTag(kind);
            Brush brush = Equals(_hoverTag, tag) ? ArrowHoverBrush : ArrowBrush;
            double r = CubePx * CompassRadius + 10.0;
            Point P(double deg) => new(Cx + r * Math.Cos(deg * Math.PI / 180.0), Cy - r * Math.Sin(deg * Math.PI / 180.0));

            var fig = new PathFigure { StartPoint = P(startDeg) };
            fig.Segments.Add(new ArcSegment(P(endDeg), new Size(r, r), 0, false, SweepDirection.Clockwise, true));
            var geo = new PathGeometry(new[] { fig });

            // Wide near-transparent hit arc for effortless clicking
            Children.Add(new Path
            {
                Data = geo,
                Stroke = new SolidColorBrush(Color.FromArgb(1, 0, 0, 0)),
                StrokeThickness = 22.0,
                Tag = tag,
                Cursor = Cursors.Hand,
                ToolTip = ccw ? "Rotate 90° counterclockwise" : "Rotate 90° clockwise"
            });
            _hotspots.Add((P((startDeg + endDeg) * 0.5), 18.0, tag));

            Children.Add(new Path
            {
                Data = geo,
                Stroke = brush,
                StrokeThickness = 4.2,
                IsHitTestVisible = false
            });

            // Exact tangent arrowhead along circle
            double tipDeg = ccw ? startDeg : endDeg;
            Point end = P(tipDeg);
            double th = tipDeg * Math.PI / 180.0;
            // Screen tangent: dP/d(deg) = (-sin(th), -cos(th)) for increasing deg (CCW), opposite for decreasing deg (CW)
            var dir = ccw ? new Vector(-Math.Sin(th), -Math.Cos(th)) : new Vector(Math.Sin(th), Math.Cos(th));
            var radial = new Vector(Math.Cos(th), -Math.Sin(th));
            Children.Add(new Polygon
            {
                Points = new PointCollection { end + dir * 6.0, end + radial * 5.0 - dir * 1.0, end - radial * 5.0 - dir * 1.0 },
                Fill = brush,
                IsHitTestVisible = false
            });
        }

        private void DrawHome()
        {
            bool hot = Equals(_hoverTag, HomeTag);
            var house = Geometry.Parse("M 0,7 L 8,0 L 16,7 L 14,7 L 14,15 L 10,15 L 10,10 L 6,10 L 6,15 L 2,15 L 2,7 Z");
            var path = new Path
            {
                Data = house,
                Fill = hot ? ArrowHoverBrush : ArrowBrush,
                Stroke = new SolidColorBrush(EdgeStroke),
                StrokeThickness = 0.8,
                Tag = HomeTag,
                Cursor = Cursors.Hand,
                ToolTip = "Home"
            };
            SetLeft(path, 10);
            SetTop(path, 8);
            Children.Add(path);
            _hotspots.Add((new Point(18, 16), 18.0, HomeTag));
        }

        private void DrawWcsLabel()
        {
            var border = new Border
            {
                Background = new SolidColorBrush(Color.FromArgb(215, 190, 196, 206)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(140, 148, 160)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(5),
                Padding = new Thickness(9, 1, 9, 1),
                Cursor = Cursors.Hand,
                Child = new TextBlock
                {
                    Text = "WCS ▾",
                    FontSize = 10,
                    FontWeight = FontWeights.SemiBold,
                    Foreground = new SolidColorBrush(Color.FromRgb(64, 70, 82))
                }
            };
            border.MouseLeftButtonUp += (_, e) =>
            {
                var menu = new ContextMenu();
                var wcsItem = new MenuItem { Header = "✓  WCS" };
                wcsItem.Click += (_, _) => GoHome();
                var ucsItem = new MenuItem { Header = "    New UCS" };
                menu.Items.Add(wcsItem);
                menu.Items.Add(ucsItem);
                menu.IsOpen = true;
                e.Handled = true;
            };
            border.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
            SetLeft(border, Cx - border.DesiredSize.Width / 2);
            SetTop(border, Height - border.DesiredSize.Height - 4);
            Children.Add(border);
        }

        // ================================================================ Input
        private static object? TagOf(object? source) => (source as FrameworkElement)?.Tag;

        private object? FindHitTag(Point pt, object? originalSource = null)
        {
            object? direct = TagOf(originalSource) ?? TagOf(InputHitTest(pt));
            if (direct != null && !(direct is string s && s == CompassTag)) return direct;

            // Proximity match for arrows, N/E/S/W letters, roll arcs, and Home
            object? bestTag = direct;
            double bestDist = double.MaxValue;
            foreach (var (pos, radius, tag) in _hotspots)
            {
                double dist = (pt - pos).Length;
                if (dist <= radius && dist < bestDist)
                {
                    bestDist = dist;
                    bestTag = tag;
                }
            }
            return bestTag;
        }

        private void OnMouseDown(object sender, MouseButtonEventArgs e)
        {
            if (e.ChangedButton != MouseButton.Left) return;
            _pressPos = _lastPos = e.GetPosition(this);
            _pressTag = FindHitTag(_pressPos, e.OriginalSource);
            _moved = false;
            _drag = _pressTag switch
            {
                RegionTag => DragKind.Cube,
                string s when s == CompassTag => DragKind.Compass,
                _ => DragKind.None
            };
            if (_drag != DragKind.None || _pressTag != null)
            {
                CaptureMouse();
                e.Handled = true;
            }
        }

        private void OnMouseMove(object sender, MouseEventArgs e)
        {
            Point cur = e.GetPosition(this);
            if (_drag == DragKind.None)
            {
                if (e.LeftButton == MouseButtonState.Pressed) return;
                object? tag = FindHitTag(cur, e.OriginalSource);
                if (!Equals(tag, _hoverTag)) { _hoverTag = tag; Redraw(); }
                return;
            }

            if ((cur - _pressPos).Length > 5.0) _moved = true;
            if (!_moved) return;
            double dx = cur.X - _lastPos.X, dy = cur.Y - _lastPos.Y;
            if (Math.Abs(dx) < 0.5 && Math.Abs(dy) < 0.5) return;

            if (_drag == DragKind.Cube)
            {
                // Orbit turntable: keo phai -> khoi xoay theo chuot
                var (yaw, pitch) = YawPitch(_eye, _up);
                _eye = EyeFromYawPitch(yaw - dx * 0.6, Math.Clamp(pitch + dy * 0.6, -90, 90));
                _up = TurntableUp(_eye, _up);
            }
            else
            {
                // La ban: xoay quanh Z theo goc cua chuot quanh tam khoi
                var c = new Point(Cx, Cy);
                double a0 = Math.Atan2(_lastPos.Y - c.Y, _lastPos.X - c.X);
                double a1 = Math.Atan2(cur.Y - c.Y, cur.X - c.X);
                double da = a1 - a0;
                if (da > Math.PI) da -= 2 * Math.PI;
                if (da < -Math.PI) da += 2 * Math.PI;
                if (_eye.Z < 0) da = -da;                 // nhin tu duoi len thi dao chieu
                RotateAboutZ(da);
            }
            _lastPos = cur;
            Redraw();
            RaiseView();
        }

        private void RotateAboutZ(double angle)
        {
            double c = Math.Cos(angle), s = Math.Sin(angle);
            V3 Rz(V3 v) => new(v.X * c - v.Y * s, v.X * s + v.Y * c, v.Z);
            _eye = Rz(_eye).Normalized();
            _up = Orthonormal(_eye, Rz(_up), _up);
        }

        private void OnMouseUp(object sender, MouseButtonEventArgs e)
        {
            if (e.ChangedButton != MouseButton.Left) return;
            bool wasDrag = _drag != DragKind.None && _moved;
            var pressTag = _pressTag;
            _drag = DragKind.None;
            _pressTag = null;
            if (IsMouseCaptured) ReleaseMouseCapture();

            if (wasDrag)
            {
                if (_orthoFacesMode) RequestProjection(!IsFaceAligned);
                return;
            }
            object? clickTag = pressTag ?? FindHitTag(e.GetPosition(this));
            if (clickTag == null) return;
            OnClick(clickTag);
            e.Handled = true;
        }

        private void OnClick(object tag)
        {
            switch (tag)
            {
                case RegionTag r:
                {
                    V3 eye = new V3(r.X, r.Y, r.Z).Normalized();
                    AnimateTo(eye, UpForDirection(eye));
                    break;
                }
                case LetterTag l:
                {
                    // Giu do cao, quay huong nhin ngang ve phia chu (vd. S -> nhin tu phia Nam)
                    double pitch = Math.Asin(Math.Clamp(_eye.Z, -1, 1));
                    if (Math.Abs(pitch) > Math.PI / 2 - 1e-3) pitch = 0;      // dang Top -> ve mat dung
                    V3 eye = new V3(l.X * Math.Cos(pitch), l.Y * Math.Cos(pitch), Math.Sin(pitch));
                    AnimateTo(eye, TurntableUp(eye, _up));
                    break;
                }
                case ArrowTag a:
                    OnArrow(a.Kind);
                    break;
                case string s when s == HomeTag:
                    GoHome();
                    break;
            }
        }

        private void OnArrow(ArrowKind kind)
        {
            V3 e = SnapToAxis(_eye), u = SnapToAxis(_up), r = u.Cross(e);
            // Sang mat ben (nhin ngang) thi luon dung thang Z len nhu AutoCAD;
            // sang Top/Bottom thi giu lien tuc theo cach khoi lan qua canh.
            void Go(V3 newEye, V3 rollUp) => AnimateTo(newEye, Math.Abs(newEye.Z) < 0.5 ? V3.UnitZ : rollUp);
            switch (kind)
            {
                case ArrowKind.Up: Go(u, -e); break;              // mat phia tren man hinh
                case ArrowKind.Down: Go(-u, e); break;
                case ArrowKind.Right: Go(r, u); break;
                case ArrowKind.Left: Go(-r, u); break;
                case ArrowKind.RollCcw: AnimateTo(e, r); break;   // canh xoay nguoc kim dong ho 90 do
                case ArrowKind.RollCw: AnimateTo(e, -r); break;
            }
        }

        // ================================================================ Context menu
        private ContextMenu BuildContextMenu()
        {
            var menu = new ContextMenu();
            var home = new MenuItem { Header = "Home" };
            var parallel = new MenuItem { Header = "Parallel", IsCheckable = true };
            var persp = new MenuItem { Header = "Perspective", IsCheckable = true };
            var orthoFaces = new MenuItem { Header = "Perspective With Ortho Faces", IsCheckable = true };
            var setHome = new MenuItem { Header = "Set Current View as Home" };
            var resetHome = new MenuItem { Header = "Reset Home" };

            home.Click += (_, _) => GoHome();
            parallel.Click += (_, _) => { _orthoFacesMode = false; RequestProjection(false); };
            persp.Click += (_, _) => { _orthoFacesMode = false; RequestProjection(true); };
            orthoFaces.Click += (_, _) => { _orthoFacesMode = true; RequestProjection(!IsFaceAligned); };
            setHome.Click += (_, _) => SetCurrentAsHome();
            resetHome.Click += (_, _) =>
            {
                _homeEye = new V3(1, -1, 1).Normalized();
                _homeUp = TurntableUp(_homeEye, V3.UnitZ);
            };

            menu.Opened += (_, _) =>
            {
                parallel.IsChecked = !_orthoFacesMode && !_perspective;
                persp.IsChecked = !_orthoFacesMode && _perspective;
                orthoFaces.IsChecked = _orthoFacesMode;
            };

            menu.Items.Add(home);
            menu.Items.Add(new Separator());
            menu.Items.Add(parallel);
            menu.Items.Add(persp);
            menu.Items.Add(orthoFaces);
            menu.Items.Add(new Separator());
            menu.Items.Add(setHome);
            menu.Items.Add(resetHome);
            return menu;
        }
    }
}
