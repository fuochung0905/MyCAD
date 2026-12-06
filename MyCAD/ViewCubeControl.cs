using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    /// <summary>
    /// AutoCAD-style interactive 3D ViewCube HUD with 8-direction Compass Ring,
    /// mathematically exact face-normal culling, clickable faces, Home (Iso), and drag-to-orbit.
    /// </summary>
    public sealed class ViewCubeControl : Canvas
    {
        private float _yawDeg = 45.0f;
        private float _pitchDeg = 35.264f;
        private bool _dragging;
        private bool _movedDuringDrag;
        private Point _pressPos;
        private Point _lastPos;

        public event Action<GsViewPreset>? PresetSelected;
        public event Action<float, float>? CameraOrbited;

        public ViewCubeControl()
        {
            Width = 148;
            Height = 166;
            Background = Brushes.Transparent;
            Cursor = Cursors.Hand;

            MouseDown += OnMouseDown;
            MouseMove += OnMouseMove;
            MouseUp += OnMouseUp;

            Redraw();
        }

        public void SetAngles(float yawDeg, float pitchDeg)
        {
            float clampedPitch = Math.Clamp(pitchDeg, -89f, 89f);
            if (Math.Abs(_yawDeg - yawDeg) < 0.05f && Math.Abs(_pitchDeg - clampedPitch) < 0.05f)
                return;
            _yawDeg = yawDeg;
            _pitchDeg = clampedPitch;
            Redraw();
        }

        private void GetCameraBasis(
            out (double X, double Y, double Z) eyeDir,
            out (double X, double Y, double Z) right,
            out (double X, double Y, double Z) up)
        {
            double yaw = _yawDeg * Math.PI / 180.0;
            double pitch = _pitchDeg * Math.PI / 180.0;
            double cp = Math.Cos(pitch);

            // Unit vector from origin toward camera (matches gs_view.cpp camOffset)
            eyeDir = (cp * Math.Cos(yaw), cp * Math.Sin(yaw), Math.Sin(pitch));
            // Forward vector f = -eyeDir; right = f x (0,0,1) = (-sin(yaw), cos(yaw), 0)
            double rx = -Math.Sin(yaw), ry = Math.Cos(yaw), rz = 0.0;
            double rl = Math.Sqrt(rx * rx + ry * ry);
            if (rl > 1e-6) { rx /= rl; ry /= rl; }
            right = (rx, ry, rz);

            // up = right x forward = right x (-eyeDir)
            double fx = -eyeDir.X, fy = -eyeDir.Y, fz = -eyeDir.Z;
            up = (
                ry * fz - rz * fy,
                rz * fx - rx * fz,
                rx * fy - ry * fx
            );
        }

        public void Redraw()
        {
            Children.Clear();

            double cx = Width * 0.5;
            double cy = 74.0;
            double ro = 60.0;
            double ri = 45.0;

            // 1. Compass Ring
            var outerRing = new Ellipse
            {
                Width = ro * 2,
                Height = ro * 2,
                Fill = new SolidColorBrush(Color.FromArgb(175, 24, 28, 36)),
                Stroke = new SolidColorBrush(Color.FromArgb(210, 75, 86, 105)),
                StrokeThickness = 1.2
            };
            SetLeft(outerRing, cx - ro);
            SetTop(outerRing, cy - ro);
            Children.Add(outerRing);

            var innerRing = new Ellipse
            {
                Width = ri * 2,
                Height = ri * 2,
                Stroke = new SolidColorBrush(Color.FromArgb(140, 60, 70, 86)),
                StrokeThickness = 1.0
            };
            SetLeft(innerRing, cx - ri);
            SetTop(innerRing, cy - ri);
            Children.Add(innerRing);

            // 8-direction Compass labels (+Y = North, +X = East, -Y = South, -X = West)
            GetCameraBasis(out var eyeDir, out var right, out var up);
            var dirs = new (string Label, double WX, double WY, bool Major, Color Col)[]
            {
                ("N",   0.0,    1.0,  true,  Color.FromRgb(255, 110, 110)),
                ("NE",  0.707,  0.707,false, Color.FromRgb(175, 192, 210)),
                ("E",   1.0,    0.0,  true,  Color.FromRgb(215, 228, 240)),
                ("SE",  0.707, -0.707,false, Color.FromRgb(175, 192, 210)),
                ("S",   0.0,   -1.0,  true,  Color.FromRgb(215, 228, 240)),
                ("SW", -0.707, -0.707,false, Color.FromRgb(175, 192, 210)),
                ("W",  -1.0,    0.0,  true,  Color.FromRgb(215, 228, 240)),
                ("NW", -0.707,  0.707,false, Color.FromRgb(175, 192, 210))
            };
            double rMid = (ro + ri) * 0.5;
            foreach (var (lbl, wx, wy, major, col) in dirs)
            {
                double sx = wx * right.X + wy * right.Y;
                double sy = -(wx * up.X + wy * up.Y);
                double len = Math.Sqrt(sx * sx + sy * sy);
                if (len < 1e-5) continue;
                sx /= len;
                sy /= len;
                var tb = new TextBlock
                {
                    Text = lbl,
                    FontSize = major ? 10 : 8,
                    FontWeight = major ? FontWeights.Bold : FontWeights.SemiBold,
                    Foreground = new SolidColorBrush(col),
                    IsHitTestVisible = false
                };
                SetLeft(tb, cx + rMid * sx - (lbl.Length * 3.0));
                SetTop(tb, cy + rMid * sy - 6.5);
                Children.Add(tb);
            }

            // 2. 3D Projected Cube Faces with exact normal-dot-eye culling
            double s = 22.0;
            var corners = new (double X, double Y, double Z)[]
            {
                (-s, -s, -s), ( s, -s, -s), ( s,  s, -s), (-s,  s, -s),
                (-s, -s,  s), ( s, -s,  s), ( s,  s,  s), (-s,  s,  s)
            };
            var proj = corners.Select(c => (
                X: c.X * right.X + c.Y * right.Y + c.Z * right.Z,
                Y: -(c.X * up.X + c.Y * up.Y + c.Z * up.Z)
            )).ToArray();

            var faces = new (int[] Idx, (double X, double Y, double Z) Normal, string Label, GsViewPreset Preset)[]
            {
                (new[] {4, 5, 6, 7}, ( 0,  0,  1), "TOP",    GsViewPreset.Top),
                (new[] {0, 1, 2, 3}, ( 0,  0, -1), "BOTTOM", GsViewPreset.Bottom),
                (new[] {0, 1, 5, 4}, ( 0, -1,  0), "FRONT",  GsViewPreset.Front),
                (new[] {2, 3, 7, 6}, ( 0,  1,  0), "BACK",   GsViewPreset.Back),
                (new[] {1, 2, 6, 5}, ( 1,  0,  0), "RIGHT",  GsViewPreset.Right),
                (new[] {3, 0, 4, 7}, (-1,  0,  0), "LEFT",   GsViewPreset.Left),
            };

            var visibleFaces = faces
                .Select(f => (Face: f, Dot: f.Normal.X * eyeDir.X + f.Normal.Y * eyeDir.Y + f.Normal.Z * eyeDir.Z))
                .Where(x => x.Dot > 0.02)
                .OrderBy(x => x.Dot)
                .ToList();

            foreach (var item in visibleFaces)
            {
                var f = item.Face;
                var pts = new PointCollection();
                double lx = 0, ly = 0;
                foreach (int idx in f.Idx)
                {
                    double px = cx + proj[idx].X;
                    double py = cy + proj[idx].Y;
                    pts.Add(new Point(px, py));
                    lx += px;
                    ly += py;
                }
                lx /= 4.0;
                ly /= 4.0;

                byte shade = (byte)Math.Clamp(145 + item.Dot * 80, 140, 230);
                var poly = new Polygon
                {
                    Points = pts,
                    Fill = new SolidColorBrush(Color.FromRgb(shade, (byte)(shade + 8), (byte)Math.Min(255, shade + 18))),
                    Stroke = new SolidColorBrush(Color.FromRgb(45, 55, 72)),
                    StrokeThickness = 1.1,
                    Tag = f.Preset
                };
                Children.Add(poly);

                var label = new TextBlock
                {
                    Text = f.Label,
                    FontSize = 8,
                    FontWeight = FontWeights.Bold,
                    Foreground = new SolidColorBrush(Color.FromRgb(22, 28, 38)),
                    IsHitTestVisible = false
                };
                SetLeft(label, lx - (f.Label.Length * 2.4));
                SetTop(label, ly - 5.5);
                Children.Add(label);
            }

            // 3. Home / WCS Pill
            var homeBtn = new Border
            {
                Background = new SolidColorBrush(Color.FromArgb(215, 36, 42, 54)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(79, 193, 255)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(4),
                Padding = new Thickness(8, 2, 8, 2),
                Child = new TextBlock
                {
                    Text = "⌂ WCS ▼",
                    FontSize = 10,
                    FontWeight = FontWeights.SemiBold,
                    Foreground = new SolidColorBrush(Color.FromRgb(230, 234, 240))
                }
            };
            homeBtn.MouseLeftButtonDown += (_, e) =>
            {
                e.Handled = true;
                SetAngles(45f, 35.264f);
                PresetSelected?.Invoke(GsViewPreset.Isometric);
            };
            SetLeft(homeBtn, cx - 28);
            SetTop(homeBtn, 140);
            Children.Add(homeBtn);
        }

        private void OnMouseDown(object sender, MouseButtonEventArgs e)
        {
            if (e.LeftButton != MouseButtonState.Pressed) return;
            _dragging = true;
            _movedDuringDrag = false;
            _pressPos = e.GetPosition(this);
            _lastPos = _pressPos;
            CaptureMouse();
        }

        private void OnMouseMove(object sender, MouseEventArgs e)
        {
            if (!_dragging) return;
            Point cur = e.GetPosition(this);
            if ((cur - _pressPos).Length > 3.0) _movedDuringDrag = true;
            double dx = cur.X - _lastPos.X;
            double dy = cur.Y - _lastPos.Y;
            if (Math.Abs(dx) < 0.5 && Math.Abs(dy) < 0.5) return;
            _lastPos = cur;

            SetAngles(_yawDeg - (float)(dx * 0.6), _pitchDeg + (float)(dy * 0.6));
            CameraOrbited?.Invoke(_yawDeg, _pitchDeg);
        }

        private void OnMouseUp(object sender, MouseButtonEventArgs e)
        {
            if (!_dragging) return;
            _dragging = false;
            ReleaseMouseCapture();

            if (!_movedDuringDrag && e.Source is Polygon poly && poly.Tag is GsViewPreset preset)
            {
                switch (preset)
                {
                    case GsViewPreset.Top: SetAngles(-90f, 89f); break;
                    case GsViewPreset.Bottom: SetAngles(-90f, -89f); break;
                    case GsViewPreset.Front: SetAngles(-90f, 0f); break;
                    case GsViewPreset.Back: SetAngles(90f, 0f); break;
                    case GsViewPreset.Right: SetAngles(0f, 0f); break;
                    case GsViewPreset.Left: SetAngles(180f, 0f); break;
                    default: SetAngles(45f, 35.264f); break;
                }
                PresetSelected?.Invoke(preset);
            }
        }
    }
}
