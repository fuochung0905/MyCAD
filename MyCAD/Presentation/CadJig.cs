using System;
using System.Collections.Generic;
using MyCAD.CSharp.Commands.Arc;
using MyCAD.CSharp.Commands.Modify2D;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Presentation
{
    public enum SamplerStatus
    {
        OK,
        NoChange,
        Cancel
    }

    public enum PromptStatus
    {
        OK,
        Cancel,
        Keyword,
        None
    }

    public sealed class PromptPointResult
    {
        public PromptStatus Status { get; init; }
        public Vec3CLI Value { get; init; }
        public string StringResult { get; init; } = string.Empty;
    }

    public sealed class JigPromptPointOptions
    {
        public string Message { get; set; } = string.Empty;
        public Vec3CLI BasePoint { get; set; }
        public bool UseBasePoint { get; set; }
        public List<string> Keywords { get; } = new();
    }

    public sealed class JigPrompts
    {
        public Vec3CLI CursorPoint { get; set; }
        public bool HasCursorPoint { get; set; }
        public string? PendingKeyword { get; set; }

        public PromptPointResult AcquirePoint(JigPromptPointOptions options)
        {
            if (!string.IsNullOrEmpty(PendingKeyword))
            {
                return new PromptPointResult
                {
                    Status = PromptStatus.Keyword,
                    StringResult = PendingKeyword
                };
            }

            if (!HasCursorPoint)
            {
                return new PromptPointResult { Status = PromptStatus.None };
            }

            return new PromptPointResult
            {
                Status = PromptStatus.OK,
                Value = CursorPoint
            };
        }
    }

    /// <summary>
    /// AutoCAD-style interactive Jig base class using Sampler() + Update().
    /// </summary>
    public abstract class CadJig
    {
        protected const double SampleTolerance = 1e-4;

        protected abstract SamplerStatus Sampler(JigPrompts prompts);
        protected abstract bool Update();

        public SamplerStatus RunSampler(JigPrompts prompts) => Sampler(prompts);
        public bool RunUpdate() => Update();

        public abstract IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities();

        public virtual IEnumerable<(CadMeshCLI Mesh, Vec3CLI Offset, uint ColorRgb)> GetPreviewMeshes()
        {
            foreach (var (entity, colorRgb) in GetPreviewEntities())
            {
                var mesh = entity.ToMesh();
                if (mesh != null)
                    yield return (mesh, new Vec3CLI(), colorRgb);
            }
        }

        public virtual bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            distance = 0;
            angleDeg = 0;
            return false;
        }

        protected static bool PointsEqual(Vec3CLI a, Vec3CLI b)
        {
            double dx = a.X - b.X;
            double dy = a.Y - b.Y;
            double dz = a.Z - b.Z;
            return (dx * dx + dy * dy + dz * dz) < (SampleTolerance * SampleTolerance);
        }

        protected static void ComputeDistanceAndAngle(Vec3CLI from, Vec3CLI to, out double distance, out double angleDeg)
        {
            double dx = to.X - from.X;
            double dy = to.Y - from.Y;
            double dz = to.Z - from.Z;
            distance = Math.Sqrt(dx * dx + dy * dy + dz * dz);
            angleDeg = Math.Atan2(dy, dx) * 180.0 / Math.PI;
            if (angleDeg < 0) angleDeg += 360.0;
        }
    }

    /// <summary>
    /// AutoCAD EntityJig equivalent wrapping a single preview AcDbEntityCLI.
    /// </summary>
    public abstract class EntityJig : CadJig
    {
        public AcDbEntityCLI Entity { get; protected set; }
        public uint PreviewColorRgb { get; set; } = 0x00E5FFu;

        protected EntityJig(AcDbEntityCLI entity)
        {
            Entity = entity;
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            yield return (Entity, PreviewColorRgb);
        }
    }

    public sealed class LineJig : EntityJig
    {
        private Vec3CLI _startPoint;
        private Vec3CLI _endPoint;
        private bool _hasSample;

        public Vec3CLI StartPoint
        {
            get => _startPoint;
            set
            {
                _startPoint = value;
                _hasSample = false;
            }
        }

        public Vec3CLI EndPoint => _endPoint;

        public LineJig(Vec3CLI startPoint)
            : base(new AcDbLineCLI(startPoint, startPoint))
        {
            _startPoint = startPoint;
            _endPoint = startPoint;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var opts = new JigPromptPointOptions
            {
                Message = "Specify next point:",
                BasePoint = _startPoint,
                UseBasePoint = true
            };
            var res = prompts.AcquirePoint(opts);
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_endPoint, res.Value)) return SamplerStatus.NoChange;

            _endPoint = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            if (InteractiveCommandSession.Distance(_startPoint, _endPoint) < 1e-4)
                return false;

            var line = (AcDbLineCLI)Entity;
            line.StartPoint = _startPoint;
            line.EndPoint = _endPoint;
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_startPoint, _endPoint, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class PolylineJig : EntityJig
    {
        private readonly IReadOnlyList<Vec3CLI> _points;
        private readonly IReadOnlyList<double> _bulges;
        private readonly bool _arcMode;
        private readonly PlineArcSubMode _arcSubMode;
        private readonly double _arcParamScalar;
        private readonly Vec3CLI _arcParamPoint;
        private readonly bool _freezePreview;
        private Vec3CLI _cursor;
        private bool _hasSample;
        private bool _lastReverse;

        public bool ReverseArcDirection { get; set; }

        public PolylineJig(
            IReadOnlyList<Vec3CLI> points,
            IReadOnlyList<double> bulges,
            bool arcMode,
            PlineArcSubMode arcSubMode = PlineArcSubMode.None,
            double arcParamScalar = 0.0,
            Vec3CLI arcParamPoint = default,
            bool freezePreview = false)
            : base(new AcDbPolylineCLI(closed: false))
        {
            _points = points;
            _bulges = bulges;
            _arcMode = arcMode;
            _arcSubMode = arcSubMode;
            _arcParamScalar = arcParamScalar;
            _arcParamPoint = arcParamPoint;
            _freezePreview = freezePreview;
            _cursor = points.Count > 0 ? points[^1] : new Vec3CLI();
        }

        public Vec3CLI GetEffectiveEndPoint()
        {
            if (_points.Count == 0) return _cursor;
            if (_arcMode && _arcSubMode == PlineArcSubMode.CenterEndpoint)
                return PolylineCommandCLI.ComputeCenterArcEndpoint(_points[^1], _arcParamPoint, _cursor);
            return _cursor;
        }

        public double ComputeCurrentBulge()
        {
            if (!_arcMode || _points.Count == 0 || _freezePreview) return 0.0;
            if (_arcSubMode is PlineArcSubMode.AwaitingCenter or PlineArcSubMode.AwaitingDirection or PlineArcSubMode.AwaitingSecondPt)
                return 0.0; // straight guide line while picking parameter point, while keeping previous segments visible

            Vec3CLI startPt = _points[^1];
            Vec3CLI endPt = GetEffectiveEndPoint();
            switch (_arcSubMode)
            {
                case PlineArcSubMode.AngleEndpoint:
                    return PolylineCommandCLI.ComputeBulgeFromAngle(_arcParamScalar);
                case PlineArcSubMode.DirectionEndpoint:
                    return PolylineCommandCLI.ComputeBulgeFromDirection(startPt, _arcParamPoint, endPt, ReverseArcDirection);
                case PlineArcSubMode.RadiusEndpoint:
                    return PolylineCommandCLI.ComputeBulgeFromRadius(startPt, endPt, _arcParamScalar, ReverseArcDirection);
                case PlineArcSubMode.SecondPtEndpoint:
                    return PolylineCommandCLI.ComputeBulgeFromSecondPoint(startPt, _arcParamPoint, endPt);
                case PlineArcSubMode.CenterEndpoint:
                    return PolylineCommandCLI.ComputeBulgeFromCenter(startPt, _arcParamPoint, endPt, ReverseArcDirection);
                default:
                    bool hasPrev = _points.Count >= 2;
                    Vec3CLI prevPt = hasPrev ? _points[^2] : new Vec3CLI();
                    return PolylineCommandCLI.ComputeTangentBulge(hasPrev, prevPt, startPt, endPt, ReverseArcDirection);
            }
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var basePt = _points.Count > 0 ? _points[^1] : new Vec3CLI();
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = _arcMode ? "Specify endpoint of arc:" : "Specify next point:",
                BasePoint = basePt,
                UseBasePoint = _points.Count > 0
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value) && _lastReverse == ReverseArcDirection)
                return SamplerStatus.NoChange;

            _cursor = res.Value;
            _lastReverse = ReverseArcDirection;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            if (_points.Count == 0) return false;
            var poly = (AcDbPolylineCLI)Entity;
            poly.Elevation = _points[0].Z;
            poly.Vertices.Clear();

            for (int i = 0; i < _points.Count; i++)
            {
                double b = (i == _points.Count - 1)
                    ? (_freezePreview ? 0.0 : ComputeCurrentBulge())
                    : (i < _bulges.Count ? _bulges[i] : 0.0);
                poly.Vertices.Add(new PolylineVertexCLI
                {
                    X = _points[i].X,
                    Y = _points[i].Y,
                    Bulge = b
                });
            }
            if (!_freezePreview)
            {
                Vec3CLI endPt = GetEffectiveEndPoint();
                poly.Vertices.Add(new PolylineVertexCLI
                {
                    X = endPt.X,
                    Y = endPt.Y,
                    Bulge = 0.0
                });
            }
            return poly.Vertices.Count >= 2;
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            yield return (Entity, PreviewColorRgb);
            if (_arcMode && _arcSubMode == PlineArcSubMode.CenterEndpoint && !_freezePreview)
            {
                yield return (new AcDbLineCLI(_arcParamPoint, _cursor), 0xFFB020u);
            }
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample || _points.Count == 0)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_points[^1], _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class CircleJig : EntityJig
    {
        private readonly Vec3CLI _p0;
        private readonly Vec3CLI? _p1;
        private readonly CircleInputMode _mode;
        private Vec3CLI _edgePoint;
        private bool _hasSample;
        public bool DiameterMode { get; set; }

        public CircleJig(Vec3CLI p0, Vec3CLI? p1 = null, CircleInputMode mode = CircleInputMode.CenterRadius)
            : base(new AcDbCircleCLI(p0, 0.01))
        {
            _p0 = p0;
            _p1 = p1;
            _mode = mode;
            _edgePoint = p0;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var basePt = _p1 ?? _p0;
            var opts = new JigPromptPointOptions
            {
                Message = DiameterMode ? "Specify diameter:" : "Specify radius:",
                BasePoint = basePt,
                UseBasePoint = true
            };
            var res = prompts.AcquirePoint(opts);
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_edgePoint, res.Value)) return SamplerStatus.NoChange;

            _edgePoint = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            var circle = (AcDbCircleCLI)Entity;
            if (_mode == CircleInputMode.TwoPoint)
            {
                double dist2p = InteractiveCommandSession.Distance(_p0, _edgePoint);
                if (dist2p < 1e-4) return false;
                circle.Center = new Vec3CLI
                {
                    X = (_p0.X + _edgePoint.X) * 0.5f,
                    Y = (_p0.Y + _edgePoint.Y) * 0.5f,
                    Z = _p0.Z
                };
                circle.Radius = dist2p * 0.5;
                return true;
            }
            if (_mode == CircleInputMode.ThreePoint && _p1.HasValue)
            {
                var res = ArcCommandCLI.BuildFromThreePoints(_p0, _p1.Value, _edgePoint);
                if (!res.IsValid || res.Radius < 1e-4) return false;
                circle.Center = res.Center;
                circle.Radius = res.Radius;
                return true;
            }

            double dist = InteractiveCommandSession.Distance(_p0, _edgePoint);
            double radius = DiameterMode ? dist * 0.5 : dist;
            if (radius < 1e-4) return false;

            circle.Center = _p0;
            circle.Radius = radius;
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_p1 ?? _p0, _edgePoint, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class RectangleJig : EntityJig
    {
        private readonly Vec3CLI _firstCorner;
        private Vec3CLI _otherCorner;
        private bool _hasSample;

        public double FilletRadius { get; set; }
        public double ChamferD1 { get; set; }
        public double ChamferD2 { get; set; }
        public double FixedLength { get; set; }
        public double FixedWidth { get; set; }

        public RectangleJig(Vec3CLI firstCorner)
            : base(new AcDbPolylineCLI(closed: true))
        {
            _firstCorner = firstCorner;
            _otherCorner = firstCorner;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify other corner point:",
                BasePoint = _firstCorner,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_otherCorner, res.Value)) return SamplerStatus.NoChange;

            _otherCorner = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            Vec3CLI corner2 = _otherCorner;
            if (FixedLength > 1e-4 && FixedWidth > 1e-4)
            {
                float sx = _otherCorner.X >= _firstCorner.X ? 1f : -1f;
                float sy = _otherCorner.Y >= _firstCorner.Y ? 1f : -1f;
                corner2 = new Vec3CLI
                {
                    X = _firstCorner.X + sx * (float)FixedLength,
                    Y = _firstCorner.Y + sy * (float)FixedWidth,
                    Z = _firstCorner.Z
                };
            }

            if (Math.Abs(corner2.X - _firstCorner.X) < 1e-4 ||
                Math.Abs(corner2.Y - _firstCorner.Y) < 1e-4)
                return false;

            var built = PolylineCommandCLI.BuildRectangle(_firstCorner, corner2, FilletRadius, ChamferD1, ChamferD2);
            if (built.Vertices.Count < 4) return false;

            var poly = (AcDbPolylineCLI)Entity;
            poly.Elevation = _firstCorner.Z;
            poly.Vertices.Clear();
            foreach (var v in built.Vertices)
                poly.Vertices.Add(v);
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_firstCorner, _otherCorner, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class ArcJig : CadJig
    {
        private readonly Vec3CLI _p1;
        private readonly Vec3CLI? _p2;
        private readonly ArcInputMode _mode;
        private Vec3CLI _cursor;
        private bool _hasSample;
        private bool _lastReverse;
        private AcDbEntityCLI? _preview;

        public bool ReverseArcDirection { get; set; }

        public ArcJig(Vec3CLI p1, Vec3CLI? p2 = null, ArcInputMode mode = ArcInputMode.ThreePoint)
        {
            _p1 = p1;
            _p2 = p2;
            _mode = mode;
        }

        private Vec3CLI GetBasePoint()
        {
            if (!_p2.HasValue) return _p1;
            return _mode switch
            {
                ArcInputMode.CenterFirst => _p1,
                ArcInputMode.CenterAfterStart => _p2.Value,
                ArcInputMode.EndAfterStart or ArcInputMode.EndAfterStartAwaitingRadius => _p1,
                _ => _p2.Value
            };
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var basePt = GetBasePoint();
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = _p2.HasValue ? "Specify end point of arc:" : "Specify second point of arc:",
                BasePoint = basePt,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value) && _lastReverse == ReverseArcDirection)
                return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            _lastReverse = ReverseArcDirection;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            if (!_p2.HasValue)
            {
                if (InteractiveCommandSession.Distance(_p1, _cursor) < 1e-4) return false;
                _preview = new AcDbLineCLI(_p1, _cursor);
                return true;
            }

            switch (_mode)
            {
                case ArcInputMode.CenterFirst:
                    if (InteractiveCommandSession.Distance(_p1, _cursor) < 1e-4) return false;
                    _preview = ArcCommandService.BuildArcFromCenterStartEnd(_p1, _p2.Value, _cursor, ReverseArcDirection, out _);
                    return _preview != null;
                case ArcInputMode.CenterAfterStart:
                    if (InteractiveCommandSession.Distance(_p2.Value, _cursor) < 1e-4) return false;
                    _preview = ArcCommandService.BuildArcFromCenterStartEnd(_p2.Value, _p1, _cursor, ReverseArcDirection, out _);
                    return _preview != null;
                case ArcInputMode.EndAfterStart:
                    if (InteractiveCommandSession.Distance(_p1, _cursor) < 1e-4) return false;
                    _preview = ArcCommandService.BuildArcFromCenterStartEnd(_cursor, _p1, _p2.Value, ReverseArcDirection, out _);
                    return _preview != null;
                case ArcInputMode.EndAfterStartAwaitingRadius:
                    _preview = new AcDbLineCLI(_p1, _p2.Value);
                    return true;
                default:
                    if (InteractiveCommandSession.Distance(_p2.Value, _cursor) < 1e-4) return false;
                    _preview = ArcCommandService.BuildArcOrFallbackLine(_p1, _p2.Value, _cursor, out _);
                    return _preview != null;
            }
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            if (_p2.HasValue && _hasSample)
            {
                if (_mode == ArcInputMode.CenterFirst)
                    yield return (new AcDbLineCLI(_p1, _cursor), 0xFFB870u);
                else if (_mode == ArcInputMode.CenterAfterStart)
                    yield return (new AcDbLineCLI(_p2.Value, _cursor), 0xFFB870u);
                else if (_mode == ArcInputMode.EndAfterStart)
                {
                    yield return (new AcDbLineCLI(_cursor, _p1), 0xFFB870u);
                    yield return (new AcDbLineCLI(_cursor, _p2.Value), 0xFFB870u);
                }
            }
            if (_preview != null)
                yield return (_preview, 0x00E5FFu);
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(GetBasePoint(), _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class BoxJig : CadJig
    {
        private readonly Vec3CLI _p0;
        private readonly Vec3CLI? _p1;
        private readonly bool _centerMode;
        private readonly bool _cubeMode;
        private Vec3CLI _cursor;
        private bool _hasSample;
        private readonly List<AcDbEntityCLI> _edges = new();

        public BoxJig(Vec3CLI p0, Vec3CLI? p1 = null, bool centerMode = false, bool cubeMode = false)
        {
            _p0 = p0;
            _p1 = p1;
            _centerMode = centerMode;
            _cubeMode = cubeMode;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var basePt = _p1 ?? _p0;
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = _p1.HasValue ? "Specify height:" : "Specify other corner:",
                BasePoint = basePt,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value)) return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        private void AddRectEdges(float x0, float y0, float x1, float y1, float z)
        {
            var a = new Vec3CLI { X = x0, Y = y0, Z = z };
            var b = new Vec3CLI { X = x1, Y = y0, Z = z };
            var c = new Vec3CLI { X = x1, Y = y1, Z = z };
            var d = new Vec3CLI { X = x0, Y = y1, Z = z };
            _edges.Add(new AcDbLineCLI(a, b));
            _edges.Add(new AcDbLineCLI(b, c));
            _edges.Add(new AcDbLineCLI(c, d));
            _edges.Add(new AcDbLineCLI(d, a));
        }

        private void AddBoxEdges(float x0, float y0, float z0, float x1, float y1, float z1)
        {
            AddRectEdges(x0, y0, x1, y1, z0);
            AddRectEdges(x0, y0, x1, y1, z1);
            _edges.Add(new AcDbLineCLI(new Vec3CLI { X = x0, Y = y0, Z = z0 }, new Vec3CLI { X = x0, Y = y0, Z = z1 }));
            _edges.Add(new AcDbLineCLI(new Vec3CLI { X = x1, Y = y0, Z = z0 }, new Vec3CLI { X = x1, Y = y0, Z = z1 }));
            _edges.Add(new AcDbLineCLI(new Vec3CLI { X = x1, Y = y1, Z = z0 }, new Vec3CLI { X = x1, Y = y1, Z = z1 }));
            _edges.Add(new AcDbLineCLI(new Vec3CLI { X = x0, Y = y1, Z = z0 }, new Vec3CLI { X = x0, Y = y1, Z = z1 }));
        }

        protected override bool Update()
        {
            _edges.Clear();
            var bounds = !_p1.HasValue
                ? BoxCommandCLI.ComputeBaseBounds(_p0, _cursor, _centerMode, _cubeMode)
                : BoxCommandCLI.ComputeBoxFromCursor(_p0, _p1.Value, _cursor, _centerMode);
            if (!bounds.IsValid) return false;

            if (bounds.Is3D)
                AddBoxEdges(bounds.MinX, bounds.MinY, bounds.MinZ, bounds.MaxX, bounds.MaxY, bounds.MaxZ);
            else
                AddRectEdges(bounds.MinX, bounds.MinY, bounds.MaxX, bounds.MaxY, bounds.MinZ);
            return true;
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            foreach (var e in _edges)
                yield return (e, 0x00E5FFu);
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_p1 ?? _p0, _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class PolygonJig : EntityJig
    {
        private readonly Vec3CLI _center;
        private readonly int _sides;
        private readonly bool _circumscribed;
        private Vec3CLI _cursor;
        private bool _hasSample;

        public PolygonJig(Vec3CLI center, int sides, bool circumscribed)
            : base(Modify2DService.BuildPolygon(center, 1.0, sides, circumscribed))
        {
            _center = center;
            _sides = sides;
            _circumscribed = circumscribed;
            _cursor = center;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify radius of circle:",
                BasePoint = _center,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value)) return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            double dx = _cursor.X - _center.X;
            double dy = _cursor.Y - _center.Y;
            double r = Math.Sqrt(dx * dx + dy * dy);
            if (r < 1e-4) return false;

            double rot = Math.Atan2(dy, dx);
            Entity = Modify2DService.BuildPolygon(_center, r, _sides, _circumscribed, rot);
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample) { distance = 0; angleDeg = 0; return false; }
            ComputeDistanceAndAngle(_center, _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class EllipseJig : EntityJig
    {
        private readonly Vec3CLI _center;
        private readonly double _majorRadius;
        private Vec3CLI _cursor;
        private bool _hasSample;

        public EllipseJig(Vec3CLI p0, Vec3CLI p1, bool centerMode = false)
            : base(new AcDbEllipseCLI(
                centerMode
                    ? p0
                    : new Vec3CLI
                    {
                        X = (p0.X + p1.X) * 0.5f,
                        Y = (p0.Y + p1.Y) * 0.5f,
                        Z = (p0.Z + p1.Z) * 0.5f
                    },
                Math.Max(0.1, InteractiveCommandSession.Distance(p0, p1) * (centerMode ? 1.0 : 0.5)),
                Math.Max(0.05, InteractiveCommandSession.Distance(p0, p1) * (centerMode ? 0.5 : 0.25))))
        {
            _center = ((AcDbEllipseCLI)Entity).Center;
            _majorRadius = ((AcDbEllipseCLI)Entity).MajorRadius;
            _cursor = _center;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify distance to other axis:",
                BasePoint = _center,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value)) return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            double minorR = InteractiveCommandSession.Distance(_center, _cursor);
            if (minorR < 1e-4) return false;

            var el = (AcDbEllipseCLI)Entity;
            el.Center = _center;
            el.MajorRadius = _majorRadius;
            el.MinorRadius = minorR;
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample) { distance = 0; angleDeg = 0; return false; }
            ComputeDistanceAndAngle(_center, _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class OffsetJig : CadJig
    {
        private readonly AcDbEntityCLI _source;
        private readonly double _distance;
        private Vec3CLI _sidePoint;
        private bool _hasSample;
        private AcDbEntityCLI? _preview;

        public OffsetJig(AcDbEntityCLI source, double distance)
        {
            _source = source;
            _distance = distance;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify point on side to offset:"
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_sidePoint, res.Value)) return SamplerStatus.NoChange;

            _sidePoint = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            _preview = Modify2DService.BuildOffsetPreview(_source, _distance, _sidePoint);
            return _preview != null;
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            if (_preview != null)
                yield return (_preview, 0x00E5FFu);
        }
    }

    public sealed class DimPreviewJig : EntityJig
    {
        private readonly string _dimKind;
        private readonly Vec3CLI _p1;
        private readonly Vec3CLI _p2;
        private Vec3CLI _dimPt;
        private bool _hasSample;

        public DimPreviewJig(string dimKind, Vec3CLI p1, Vec3CLI p2)
            : base(new AcDbDimensionCLI(dimKind, p1, p2, p2, $"{InteractiveCommandSession.Distance(p1, p2):F2}"))
        {
            _dimKind = dimKind;
            _p1 = p1;
            _p2 = p2;
            _dimPt = p2;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify dimension line location:",
                BasePoint = _p2,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_dimPt, res.Value)) return SamplerStatus.NoChange;

            _dimPt = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            double val = _dimKind == "Linear"
                ? (Math.Abs(_dimPt.X - _p2.X) > Math.Abs(_dimPt.Y - _p2.Y) ? Math.Abs(_p2.Y - _p1.Y) : Math.Abs(_p2.X - _p1.X))
                : InteractiveCommandSession.Distance(_p1, _p2);

            var dim = (AcDbDimensionCLI)Entity;
            dim.DimLinePoint = _dimPt;
            dim.DimensionText = $"{val:F2}";
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            ComputeDistanceAndAngle(_p1, _p2, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class TransformPreviewJig : CadJig
    {
        private readonly Vec3CLI _basePoint;
        private readonly IReadOnlyList<(CadMeshCLI Mesh, float Ox, float Oy, float Oz)> _items;
        private readonly AcDbLineCLI _rubberBand;
        private Vec3CLI _cursor;
        private bool _hasSample;
        private float _dx, _dy, _dz;

        public TransformPreviewJig(
            Vec3CLI basePoint,
            IReadOnlyList<(CadMeshCLI Mesh, float Ox, float Oy, float Oz)> items)
        {
            _basePoint = basePoint;
            _items = items;
            _cursor = basePoint;
            _rubberBand = new AcDbLineCLI(basePoint, basePoint);
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify second point:",
                BasePoint = _basePoint,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value)) return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            _dx = _cursor.X - _basePoint.X;
            _dy = _cursor.Y - _basePoint.Y;
            _dz = _cursor.Z - _basePoint.Z;
            _rubberBand.StartPoint = _basePoint;
            _rubberBand.EndPoint = _cursor;
            return true;
        }

        public override IEnumerable<(AcDbEntityCLI Entity, uint ColorRgb)> GetPreviewEntities()
        {
            yield return (_rubberBand, 0xFFB020u);
        }

        public override IEnumerable<(CadMeshCLI Mesh, Vec3CLI Offset, uint ColorRgb)> GetPreviewMeshes()
        {
            var rbMesh = _rubberBand.ToMesh();
            if (rbMesh != null)
                yield return (rbMesh, new Vec3CLI(), 0xFFB020u);

            int maxPreview = Math.Min(_items.Count, 8);
            int totalFloats = 0;
            for (int i = 0; i < maxPreview; i++)
            {
                var item = _items[i];
                totalFloats += item.Mesh.Vertices?.Length ?? 0;
                if (totalFloats > 30000) break; // Keep Move/Copy Jig at 60 FPS on heavy scenes
                yield return (
                    item.Mesh,
                    new Vec3CLI { X = item.Ox + _dx, Y = item.Oy + _dy, Z = item.Oz + _dz },
                    0x00E5FFu);
            }
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample) { distance = 0; angleDeg = 0; return false; }
            ComputeDistanceAndAngle(_basePoint, _cursor, out distance, out angleDeg);
            return true;
        }
    }

    public sealed class RubberBandJig : EntityJig
    {
        private readonly Vec3CLI _basePoint;
        private Vec3CLI _cursor;
        private bool _hasSample;

        public RubberBandJig(Vec3CLI basePoint, uint colorRgb = 0xFFB020u)
            : base(new AcDbLineCLI(basePoint, basePoint))
        {
            _basePoint = basePoint;
            _cursor = basePoint;
            PreviewColorRgb = colorRgb;
        }

        protected override SamplerStatus Sampler(JigPrompts prompts)
        {
            var res = prompts.AcquirePoint(new JigPromptPointOptions
            {
                Message = "Specify second point:",
                BasePoint = _basePoint,
                UseBasePoint = true
            });
            if (res.Status != PromptStatus.OK) return SamplerStatus.NoChange;
            if (_hasSample && PointsEqual(_cursor, res.Value)) return SamplerStatus.NoChange;

            _cursor = res.Value;
            _hasSample = true;
            return SamplerStatus.OK;
        }

        protected override bool Update()
        {
            if (InteractiveCommandSession.Distance(_basePoint, _cursor) < 1e-4)
                return false;

            var line = (AcDbLineCLI)Entity;
            line.StartPoint = _basePoint;
            line.EndPoint = _cursor;
            return true;
        }

        public override bool TryGetDynamicReadout(out double distance, out double angleDeg)
        {
            if (!_hasSample)
            {
                distance = 0;
                angleDeg = 0;
                return false;
            }
            ComputeDistanceAndAngle(_basePoint, _cursor, out distance, out angleDeg);
            return true;
        }
    }

    /// <summary>
    /// Renders CadJig preview entities into a dedicated non-selectable DirectTopmost GsModelCLI overlay.
    /// </summary>
    public sealed class JigOverlayController : IDisposable
    {
        private readonly GsModelCLI _overlayModel;
        private GsViewHwndHost? _attachedViewport;
        private bool _disposed;

        public JigOverlayController()
        {
            _overlayModel = new GsModelCLI(GsModelRenderType.DirectTopmost)
            {
                Selectable = false
            };
            _overlayModel.SetViewExtentsCalculation(false);
        }

        public void Attach(GsViewHwndHost? viewport)
        {
            if (_disposed || ReferenceEquals(_attachedViewport, viewport)) return;
            Detach();
            _attachedViewport = viewport;
            _attachedViewport?.AddOverlayModel(_overlayModel);
        }

        public void Detach()
        {
            if (_attachedViewport != null)
            {
                _attachedViewport.RemoveOverlayModel(_overlayModel);
                _attachedViewport = null;
            }
        }

        public void Clear()
        {
            if (_disposed) return;
            _attachedViewport?.ClearJig();
            if (_overlayModel.Count > 0)
            {
                _overlayModel.Clear();
                _attachedViewport?.Invalidate();
            }
        }

        public bool UpdateFromJig(CadJig? jig, JigPrompts prompts, bool orthoEnabled = false)
        {
            if (_disposed) return false;
            if (jig == null)
            {
                Clear();
                return false;
            }

            if (jig is LineJig lineJig)
            {
                _attachedViewport?.SetJigRubberBand(true, lineJig.StartPoint, orthoEnabled, lineJig.PreviewColorRgb);
                jig.RunSampler(prompts);
                jig.RunUpdate();
                return true;
            }

            if (jig is RubberBandJig rbJig)
            {
                var line = (AcDbLineCLI)rbJig.Entity;
                _attachedViewport?.SetJigRubberBand(true, line.StartPoint, orthoEnabled, rbJig.PreviewColorRgb);
                jig.RunSampler(prompts);
                jig.RunUpdate();
                return true;
            }

            if (jig.RunSampler(prompts) != SamplerStatus.OK)
                return false;

            if (!jig.RunUpdate())
            {
                Clear();
                return false;
            }

            // Fast 2D/3D overlay path for wireframe Jigs (zero sceneFbo rebuild!)
            if (jig is not TransformPreviewJig)
            {
                var segPts = new List<Vec3CLI>();
                uint? color = null;
                foreach (var (entity, colorRgb) in jig.GetPreviewEntities())
                {
                    color ??= colorRgb;
                    var mesh = entity.ToMesh();
                    if (mesh == null) continue;
                    var verts = mesh.Vertices;
                    var edges = mesh.Edges;
                    if (verts != null && edges != null && edges.Length >= 2)
                    {
                        for (int i = 0; i + 1 < edges.Length; i += 2)
                        {
                            int a = edges[i] * 3;
                            int b = edges[i + 1] * 3;
                            if (a + 2 < verts.Length && b + 2 < verts.Length)
                            {
                                segPts.Add(new Vec3CLI { X = verts[a], Y = verts[a + 1], Z = verts[a + 2] });
                                segPts.Add(new Vec3CLI { X = verts[b], Y = verts[b + 1], Z = verts[b + 2] });
                            }
                        }
                    }
                }
                _attachedViewport?.SetJigSegments(segPts.ToArray(), color ?? 0x00E5FFu);
                return true;
            }

            int idx = 0;
            foreach (var (mesh, offset, colorRgb) in jig.GetPreviewMeshes())
            {
                if (idx < _overlayModel.Count)
                {
                    _overlayModel.UpdateMesh(idx, mesh, offset.X, offset.Y, offset.Z);
                }
                else
                {
                    idx = _overlayModel.AddMesh(mesh, offset.X, offset.Y, offset.Z);
                    _overlayModel.SetNodeColor(idx, colorRgb, true);
                }
                idx++;
            }

            bool erased = false;
            while (_overlayModel.Count > idx)
            {
                _overlayModel.Erase(_overlayModel.Count - 1);
                erased = true;
            }
            if (erased) _attachedViewport?.Invalidate();
            return true;
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            Detach();
            _overlayModel.Dispose();
        }
    }
}
