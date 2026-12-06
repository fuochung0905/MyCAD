using System;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    public sealed class Preview2DBitmapControl : Border
    {
        private readonly Image _image;
        private readonly ScaleTransform _scaleTransform = new(1.0, 1.0);
        private readonly TranslateTransform _translateTransform = new(0.0, 0.0);
        private readonly DispatcherTimer _regenTimer;

        private WriteableBitmap? _bitmap;
        private float[] _edgePoints = Array.Empty<float>();
        private bool _dirty = true;
        private bool _isPanning;
        private Point _lastMouse;

        public int MaxEdgesLod { get; set; } = 150_000;
        public double LastRenderMilliseconds { get; private set; }

        public Preview2DBitmapControl()
        {
            Background = new SolidColorBrush(Color.FromRgb(22, 24, 29));
            ClipToBounds = true;

            var group = new TransformGroup();
            group.Children.Add(_scaleTransform);
            group.Children.Add(_translateTransform);

            _image = new Image
            {
                Stretch = Stretch.None,
                RenderTransform = group,
                SnapsToDevicePixels = true
            };
            RenderOptions.SetBitmapScalingMode(_image, BitmapScalingMode.Linear);
            Child = _image;

            _regenTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(120) };
            _regenTimer.Tick += (_, _) =>
            {
                _regenTimer.Stop();
                RegenerateBitmap();
            };

            SizeChanged += (_, _) => { _dirty = true; _regenTimer.Start(); };
            MouseWheel += OnMouseWheel;
            MouseDown += OnMouseDown;
            MouseMove += OnMouseMove;
            MouseUp += OnMouseUp;
        }

        public void SetEdges(float[] worldEdgePoints)
        {
            _edgePoints = worldEdgePoints ?? Array.Empty<float>();
            _dirty = true;
            _scaleTransform.ScaleX = 1.0;
            _scaleTransform.ScaleY = 1.0;
            _translateTransform.X = 0.0;
            _translateTransform.Y = 0.0;
            RegenerateBitmap();
        }

        public void RegenerateBitmap()
        {
            int w = Math.Max(64, (int)Math.Round(ActualWidth));
            int h = Math.Max(64, (int)Math.Round(ActualHeight));
            if (w <= 0 || h <= 0) return;

            var sw = Stopwatch.StartNew();
            byte[] bgra = CadCoreCLI.RenderIsometricPreviewBgra(
                w, h, _edgePoints,
                bgColorBgra: 0xFFFCFDFFu,   // White paper background
                lineColorBgra: 0xFF1E2D41u, // Dark technical ink
                maxEdgesLod: MaxEdgesLod);
            sw.Stop();
            LastRenderMilliseconds = sw.Elapsed.TotalMilliseconds;

            if (_bitmap == null || _bitmap.PixelWidth != w || _bitmap.PixelHeight != h)
            {
                _bitmap = new WriteableBitmap(w, h, 96, 96, PixelFormats.Bgra32, null);
                _image.Source = _bitmap;
            }
            _bitmap.WritePixels(new Int32Rect(0, 0, w, h), bgra, w * 4, 0);
            _dirty = false;
        }

        private void OnMouseWheel(object sender, MouseWheelEventArgs e)
        {
            double factor = e.Delta > 0 ? 1.15 : (1.0 / 1.15);
            double newScale = Math.Clamp(_scaleTransform.ScaleX * factor, 0.25, 16.0);
            Point pos = e.GetPosition(this);
            double ratio = newScale / _scaleTransform.ScaleX;
            _translateTransform.X = pos.X - (pos.X - _translateTransform.X) * ratio;
            _translateTransform.Y = pos.Y - (pos.Y - _translateTransform.Y) * ratio;
            _scaleTransform.ScaleX = newScale;
            _scaleTransform.ScaleY = newScale;
        }

        private void OnMouseDown(object sender, MouseButtonEventArgs e)
        {
            if (e.MiddleButton == MouseButtonState.Pressed || e.LeftButton == MouseButtonState.Pressed)
            {
                _isPanning = true;
                _lastMouse = e.GetPosition(this);
                CaptureMouse();
            }
        }

        private void OnMouseMove(object sender, MouseEventArgs e)
        {
            if (!_isPanning) return;
            Point cur = e.GetPosition(this);
            _translateTransform.X += cur.X - _lastMouse.X;
            _translateTransform.Y += cur.Y - _lastMouse.Y;
            _lastMouse = cur;
        }

        private void OnMouseUp(object sender, MouseButtonEventArgs e)
        {
            if (_isPanning)
            {
                _isPanning = false;
                ReleaseMouseCapture();
            }
        }
    }
}
