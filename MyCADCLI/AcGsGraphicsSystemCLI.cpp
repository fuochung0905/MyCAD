#include "AcGsGraphicsSystemCLI.h"
#include <cmath>
#include <algorithm>

namespace MyCAD {
namespace NativeCLI {

    namespace {
        inline Vec3CLI MakeVec(float x, float y, float z)
        {
            Vec3CLI v;
            v.X = x; v.Y = y; v.Z = z;
            return v;
        }

        inline Vec3CLI SubVec(Vec3CLI a, Vec3CLI b)
        {
            return MakeVec(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        }

        inline Vec3CLI AddVec(Vec3CLI a, Vec3CLI b)
        {
            return MakeVec(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
        }

        inline Vec3CLI ScaleVec(Vec3CLI a, float s)
        {
            return MakeVec(a.X * s, a.Y * s, a.Z * s);
        }

        inline float DotVec(Vec3CLI a, Vec3CLI b)
        {
            return a.X * b.X + a.Y * b.Y + a.Z * b.Z;
        }

        inline Vec3CLI CrossVec(Vec3CLI a, Vec3CLI b)
        {
            return MakeVec(
                a.Y * b.Z - a.Z * b.Y,
                a.Z * b.X - a.X * b.Z,
                a.X * b.Y - a.Y * b.X);
        }

        inline Vec3CLI NormalizeVec(Vec3CLI v)
        {
            float len = std::sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z);
            if (len < 1e-6f) return MakeVec(0.0f, 0.0f, 1.0f);
            return MakeVec(v.X / len, v.Y / len, v.Z / len);
        }

        array<double>^ Identity4()
        {
            auto m = gcnew array<double>(16);
            m[0] = 1.0; m[5] = 1.0; m[10] = 1.0; m[15] = 1.0;
            return m;
        }

        array<double>^ Mul4(array<double>^ a, array<double>^ b)
        {
            auto r = gcnew array<double>(16);
            for (int row = 0; row < 4; ++row)
            {
                for (int col = 0; col < 4; ++col)
                {
                    double sum = 0.0;
                    for (int k = 0; k < 4; ++k) sum += a[row * 4 + k] * b[k * 4 + col];
                    r[row * 4 + col] = sum;
                }
            }
            return r;
        }

        void PullNativeCamera(GsViewCLI^ nativeView, AcGsViewTransformCLI^ t)
        {
            if (nativeView == nullptr || t == nullptr) return;
            Vec3CLI p, tg, up;
            float fw = 0.0f, fh = 0.0f;
            bool persp = false;
            nativeView->GetView(p, tg, up, fw, fh, persp);
            if (fw <= 0.0f || fh <= 0.0f) return;
            t->SetView(p, tg, up, fw, fh, persp);
        }

        AabbCLI UnionAabb(AabbCLI a, AabbCLI b)
        {
            AabbCLI u{};
            u.Min = MakeVec(std::min(a.Min.X, b.Min.X), std::min(a.Min.Y, b.Min.Y), std::min(a.Min.Z, b.Min.Z));
            u.Max = MakeVec(std::max(a.Max.X, b.Max.X), std::max(a.Max.Y, b.Max.Y), std::max(a.Max.Z, b.Max.Z));
            u.Center = MakeVec((u.Min.X + u.Max.X) * 0.5f, (u.Min.Y + u.Max.Y) * 0.5f, (u.Min.Z + u.Max.Z) * 0.5f);
            u.Size = MakeVec(u.Max.X - u.Min.X, u.Max.Y - u.Min.Y, u.Max.Z - u.Min.Z);
            u.Radius = 0.5f * std::sqrt(u.Size.X * u.Size.X + u.Size.Y * u.Size.Y + u.Size.Z * u.Size.Z);
            return u;
        }
    }

    // ==================== AcGsDrawableCLI ====================
    AcGsDrawableCLI::AcGsDrawableCLI()
    {
        _inner = nullptr;
        GsNode = nullptr;
    }

    AcGsDrawableCLI::AcGsDrawableCLI(AcGiDrawableCLI^ inner)
    {
        _inner = inner;
        GsNode = inner != nullptr ? inner->GetGsNode() : nullptr;
    }

    AcGiDrawableCLI^ AcGsDrawableCLI::InnerDrawable::get()
    {
        return _inner;
    }

    AcGsNodeCLI^ AcGsDrawableCLI::Node::get()
    {
        return dynamic_cast<AcGsNodeCLI^>(GsNode);
    }

    bool AcGsDrawableCLI::GetIsPersistent()
    {
        return _inner != nullptr ? _inner->GetIsPersistent() : false;
    }

    System::Int64 AcGsDrawableCLI::GetId()
    {
        return _inner != nullptr ? _inner->GetId() : 0;
    }

    AcGiDrawableTypeCLI AcGsDrawableCLI::GetDrawableType()
    {
        return _inner != nullptr ? _inner->GetDrawableType() : AcGiDrawableTypeCLI::Geometry;
    }

    AabbCLI AcGsDrawableCLI::Bounds::get()
    {
        array<float>^ b = GetBoundsMinMax();
        AabbCLI box{};
        if (b != nullptr && b->Length >= 6)
        {
            box.Min = MakeVec(b[0], b[1], b[2]);
            box.Max = MakeVec(b[3], b[4], b[5]);
            box.Center = MakeVec((b[0] + b[3]) * 0.5f, (b[1] + b[4]) * 0.5f, (b[2] + b[5]) * 0.5f);
            box.Size = MakeVec(b[3] - b[0], b[4] - b[1], b[5] - b[2]);
            box.Radius = 0.5f * std::sqrt(box.Size.X * box.Size.X + box.Size.Y * box.Size.Y + box.Size.Z * box.Size.Z);
        }
        return box;
    }

    array<float>^ AcGsDrawableCLI::GetBoundsMinMax()
    {
        return _inner != nullptr ? _inner->GetBoundsMinMax() : gcnew array<float>(6);
    }

    System::UInt32 AcGsDrawableCLI::SetAttributes(AcGiSubEntityTraitsCLI^ traits)
    {
        return _inner != nullptr ? _inner->SetAttributes(traits) : 0u;
    }

    bool AcGsDrawableCLI::WorldDraw(AcGiWorldDrawCLI^ worldDraw)
    {
        return _inner != nullptr ? _inner->WorldDraw(worldDraw) : false;
    }

    void AcGsDrawableCLI::ViewportDraw(AcGiViewportDrawCLI^ viewportDraw)
    {
        if (_inner != nullptr) _inner->ViewportDraw(viewportDraw);
    }

    // ==================== AcGsNodeCLI ====================
    AcGsNodeCLI::AcGsNodeCLI(AcGiDrawableCLI^ drawable, AcGsModelCLI^ model)
    {
        Drawable = drawable;
        Model = model;
        CachedMesh = nullptr;
        AabbCLI empty{};
        WorldBounds = empty;
        IsDirty = true;
    }

    void AcGsNodeCLI::Invalidate()
    {
        IsDirty = true;
    }

    bool AcGsNodeCLI::Update(AcGiWorldDrawCLI^ worldDraw)
    {
        AcGiDrawableCLI^ d = Drawable;
        if (d == nullptr) return false;
        if (!IsDirty && CachedMesh != nullptr) return true;

        AcGiWorldDrawCLI^ wd = worldDraw != nullptr ? worldDraw : gcnew AcGiWorldDrawCLI();
        wd->Reset();
        d->SetAttributes(wd->SubEntityTraits);
        bool ok = d->WorldDraw(wd);
        CadMeshCLI^ mesh = wd->BuildCompositeMesh();
        CachedMesh = mesh;
        if (mesh != nullptr && mesh->Vertices != nullptr && mesh->Vertices->Length > 0)
        {
            AabbCLI cb = mesh->Bounds;
            WorldBounds = cb;
        }
        else
        {
            array<float>^ b = d->GetBoundsMinMax();
            AabbCLI box{};
            if (b != nullptr && b->Length >= 6)
            {
                float dx = b[3] - b[0], dy = b[4] - b[1], dz = b[5] - b[2];
                box.Min = MakeVec(b[0], b[1], b[2]);
                box.Max = MakeVec(b[3], b[4], b[5]);
                box.Center = MakeVec((b[0] + b[3]) * 0.5f, (b[1] + b[4]) * 0.5f, (b[2] + b[5]) * 0.5f);
                box.Size = MakeVec(dx, dy, dz);
                box.Radius = 0.5f * std::sqrt(dx * dx + dy * dy + dz * dz);
            }
            WorldBounds = box;
        }
        IsDirty = false;
        return ok;
    }

    // ==================== AcGsModelReactorCLI ====================
    bool AcGsModelReactorCLI::OnAdded(AcGsModelCLI^ model, AcGiDrawableCLI^ added, AcGiDrawableCLI^ parent)
    {
        return true;
    }

    bool AcGsModelReactorCLI::OnModified(AcGsModelCLI^ model, AcGiDrawableCLI^ modified, AcGiDrawableCLI^ parent)
    {
        return true;
    }

    bool AcGsModelReactorCLI::OnErased(AcGsModelCLI^ model, AcGiDrawableCLI^ erased, AcGiDrawableCLI^ parent)
    {
        return true;
    }

    void AcGsModelReactorCLI::OnDestroyed(AcGsModelCLI^ model)
    {
    }

    // ==================== AcGsModelCLI ====================
    AcGsModelCLI::AcGsModelCLI()
    {
        RenderType = AcGsRenderTypeCLI::Main;
        _nodes = gcnew System::Collections::Generic::List<AcGsNodeCLI^>();
        _reactors = gcnew System::Collections::Generic::List<AcGsModelReactorCLI^>();
        _transform = Identity4();
        _extentsValid = false;
    }

    AcGsModelCLI::AcGsModelCLI(AcGsRenderTypeCLI renderType) : AcGsModelCLI()
    {
        RenderType = renderType;
    }

    AcGsModelCLI::~AcGsModelCLI()
    {
        for each (AcGsModelReactorCLI^ r in _reactors)
        {
            if (r != nullptr) r->OnDestroyed(this);
        }
        _nodes->Clear();
        _reactors->Clear();
    }

    bool AcGsModelCLI::IsTransformIdentity::get()
    {
        for (int r = 0; r < 4; ++r)
        {
            for (int c = 0; c < 4; ++c)
            {
                double expected = (r == c) ? 1.0 : 0.0;
                if (std::fabs(_transform[r * 4 + c] - expected) > 1e-9) return false;
            }
        }
        return true;
    }

    array<double>^ AcGsModelCLI::Transform::get()
    {
        return safe_cast<array<double>^>(_transform->Clone());
    }

    void AcGsModelCLI::Transform::set(array<double>^ value)
    {
        if (value == nullptr || value->Length != 16) return;
        _transform = safe_cast<array<double>^>(value->Clone());
        Invalidate();
    }

    System::Collections::Generic::IReadOnlyList<AcGsNodeCLI^>^ AcGsModelCLI::Nodes::get()
    {
        return _nodes->AsReadOnly();
    }

    int AcGsModelCLI::NodeCount::get()
    {
        return _nodes->Count;
    }

    bool AcGsModelCLI::Add(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent)
    {
        if (drawable == nullptr) return false;
        for each (AcGsNodeCLI^ existing in _nodes)
        {
            if (existing->Drawable == drawable) return true;
        }
        auto node = gcnew AcGsNodeCLI(drawable, this);
        drawable->SetGsNode(node);
        _nodes->Add(node);
        _extentsValid = false;

        for each (AcGsModelReactorCLI^ r in _reactors)
        {
            if (r != nullptr) r->OnAdded(this, drawable, parent);
        }
        return true;
    }

    bool AcGsModelCLI::Erase(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent)
    {
        if (drawable == nullptr) return false;
        for (int i = 0; i < _nodes->Count; ++i)
        {
            if (_nodes[i]->Drawable == drawable)
            {
                _nodes->RemoveAt(i);
                drawable->SetGsNode(nullptr);
                _extentsValid = false;
                for each (AcGsModelReactorCLI^ r in _reactors)
                {
                    if (r != nullptr) r->OnErased(this, drawable, parent);
                }
                return true;
            }
        }
        return false;
    }

    bool AcGsModelCLI::OnModified(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent)
    {
        if (drawable == nullptr) return false;
        for each (AcGsNodeCLI^ node in _nodes)
        {
            if (node->Drawable == drawable)
            {
                node->Invalidate();
                _extentsValid = false;
                for each (AcGsModelReactorCLI^ r in _reactors)
                {
                    if (r != nullptr) r->OnModified(this, drawable, parent);
                }
                return true;
            }
        }
        return false;
    }

    void AcGsModelCLI::EraseAll()
    {
        for each (AcGsNodeCLI^ node in _nodes)
        {
            if (node->Drawable != nullptr) node->Drawable->SetGsNode(nullptr);
        }
        _nodes->Clear();
        _extentsValid = false;
    }

    void AcGsModelCLI::Invalidate()
    {
        _extentsValid = false;
        for each (AcGsNodeCLI^ node in _nodes) node->Invalidate();
    }

    AabbCLI AcGsModelCLI::GetExtents(AcGiWorldDrawCLI^ worldDraw)
    {
        if (_extentsValid) return _extents;
        bool hasAny = false;
        AabbCLI acc{};
        AcGiWorldDrawCLI^ wd = worldDraw != nullptr ? worldDraw : gcnew AcGiWorldDrawCLI();
        for each (AcGsNodeCLI^ node in _nodes)
        {
            node->Update(wd);
            if (node->CachedMesh != nullptr && node->CachedMesh->Vertices != nullptr && node->CachedMesh->Vertices->Length >= 3)
            {
                acc = hasAny ? UnionAabb(acc, node->WorldBounds) : node->WorldBounds;
                hasAny = true;
            }
        }
        _extents = acc;
        _extentsValid = hasAny;
        return _extents;
    }

    void AcGsModelCLI::AddModelReactor(AcGsModelReactorCLI^ reactor)
    {
        if (reactor != nullptr && !_reactors->Contains(reactor)) _reactors->Add(reactor);
    }

    void AcGsModelReactorCLI_RemoveHelper(System::Collections::Generic::List<AcGsModelReactorCLI^>^ list, AcGsModelReactorCLI^ reactor)
    {
        if (reactor != nullptr) list->Remove(reactor);
    }

    void AcGsModelCLI::RemoveModelReactor(AcGsModelReactorCLI^ reactor)
    {
        AcGsModelReactorCLI_RemoveHelper(_reactors, reactor);
    }

    // ==================== AcGsViewTransformCLI ====================
    AcGsViewTransformCLI::AcGsViewTransformCLI()
    {
        Position = MakeVec(100.0f, -100.0f, 100.0f);
        Target = MakeVec(0.0f, 0.0f, 0.0f);
        UpVector = MakeVec(0.0f, 0.0f, 1.0f);
        FieldWidth = 200.0;
        FieldHeight = 150.0;
        FrontClip = 0.1;
        BackClip = 10000.0;
        IsPerspective = false;
        ViewportWidth = 800;
        ViewportHeight = 600;
    }

    void AcGsViewTransformCLI::SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, double fieldWidth, double fieldHeight, bool perspective)
    {
        Position = position;
        Target = target;
        UpVector = NormalizeVec(upVector);
        FieldWidth = std::max(1e-3, fieldWidth);
        FieldHeight = std::max(1e-3, fieldHeight);
        IsPerspective = perspective;
    }

    void AcGsViewTransformCLI::SetViewportSize(int width, int height)
    {
        ViewportWidth = std::max(1, width);
        ViewportHeight = std::max(1, height);
    }

    void AcGsViewTransformCLI::SetViewPreset(GsViewPreset preset)
    {
        double dist = 150.0;
        Vec3CLI dir = MakeVec(1.0f, -1.0f, 1.0f);
        Vec3CLI up = MakeVec(0.0f, 0.0f, 1.0f);
        switch (preset)
        {
        case GsViewPreset::Top:    dir = MakeVec(0.0f, 0.0f, 1.0f); up = MakeVec(0.0f, 1.0f, 0.0f); break;
        case GsViewPreset::Bottom: dir = MakeVec(0.0f, 0.0f, -1.0f); up = MakeVec(0.0f, 1.0f, 0.0f); break;
        case GsViewPreset::Front:  dir = MakeVec(0.0f, -1.0f, 0.0f); break;
        case GsViewPreset::Back:   dir = MakeVec(0.0f, 1.0f, 0.0f); break;
        case GsViewPreset::Right:  dir = MakeVec(1.0f, 0.0f, 0.0f); break;
        case GsViewPreset::Left:   dir = MakeVec(-1.0f, 0.0f, 0.0f); break;
        default: break;
        }
        dir = NormalizeVec(dir);
        Position = AddVec(Target, ScaleVec(dir, static_cast<float>(dist)));
        UpVector = up;
    }

    void AcGsViewTransformCLI::Orbit(double yawDeltaDeg, double pitchDeltaDeg)
    {
        Vec3CLI offset = SubVec(Position, Target);
        double r = std::sqrt(offset.X * offset.X + offset.Y * offset.Y + offset.Z * offset.Z);
        if (r < 1e-4) r = 100.0;
        double yaw = std::atan2(offset.Y, offset.X) + yawDeltaDeg * (3.14159265358979323846 / 180.0);
        double pitch = std::asin(std::clamp(static_cast<double>(offset.Z) / r, -0.999, 0.999)) + pitchDeltaDeg * (3.14159265358979323846 / 180.0);
        pitch = std::clamp(pitch, -1.55, 1.55);
        double cp = std::cos(pitch);
        Position = MakeVec(
            Target.X + static_cast<float>(r * cp * std::cos(yaw)),
            Target.Y + static_cast<float>(r * cp * std::sin(yaw)),
            Target.Z + static_cast<float>(r * std::sin(pitch)));
    }

    void AcGsViewTransformCLI::Pan(double worldDx, double worldDy)
    {
        Vec3CLI forward = NormalizeVec(SubVec(Target, Position));
        Vec3CLI right = NormalizeVec(CrossVec(forward, UpVector));
        Vec3CLI up = NormalizeVec(CrossVec(right, forward));
        Vec3CLI shift = AddVec(ScaleVec(right, static_cast<float>(worldDx)), ScaleVec(up, static_cast<float>(worldDy)));
        Position = AddVec(Position, shift);
        Target = AddVec(Target, shift);
    }

    void AcGsViewTransformCLI::Zoom(double factor)
    {
        if (factor <= 1e-4) return;
        FieldWidth /= factor;
        FieldHeight /= factor;
        Vec3CLI offset = SubVec(Position, Target);
        Position = AddVec(Target, ScaleVec(offset, static_cast<float>(1.0 / factor)));
    }

    array<double>^ AcGsViewTransformCLI::GetViewingMatrix()
    {
        Vec3CLI f = NormalizeVec(SubVec(Target, Position)); // forward
        Vec3CLI s = NormalizeVec(CrossVec(f, UpVector));    // right
        Vec3CLI u = CrossVec(s, f);                         // true up

        auto m = Identity4();
        m[0] = s.X;  m[1] = s.Y;  m[2] = s.Z;  m[3] = -DotVec(s, Position);
        m[4] = u.X;  m[5] = u.Y;  m[6] = u.Z;  m[7] = -DotVec(u, Position);
        m[8] = -f.X; m[9] = -f.Y; m[10] = -f.Z; m[11] = DotVec(f, Position);
        return m;
    }

    array<double>^ AcGsViewTransformCLI::GetProjectionMatrix()
    {
        auto m = gcnew array<double>(16);
        double hw = std::max(1e-3, FieldWidth * 0.5);
        double hh = std::max(1e-3, FieldHeight * 0.5);
        double n = FrontClip;
        double f = BackClip;
        if (!IsPerspective)
        {
            m[0] = 1.0 / hw;
            m[5] = 1.0 / hh;
            m[10] = -2.0 / (f - n);
            m[11] = -(f + n) / (f - n);
            m[15] = 1.0;
        }
        else
        {
            double fovY = 2.0 * std::atan2(hh, std::max<double>(1.0, std::sqrt(
                (Position.X - Target.X) * (Position.X - Target.X) +
                (Position.Y - Target.Y) * (Position.Y - Target.Y) +
                (Position.Z - Target.Z) * (Position.Z - Target.Z))));
            double aspect = static_cast<double>(ViewportWidth) / std::max(1, ViewportHeight);
            double tanHalf = std::max(1e-4, std::tan(fovY * 0.5));
            m[0] = 1.0 / (aspect * tanHalf);
            m[5] = 1.0 / tanHalf;
            m[10] = -(f + n) / (f - n);
            m[11] = -(2.0 * f * n) / (f - n);
            m[14] = -1.0;
        }
        return m;
    }

    array<double>^ AcGsViewTransformCLI::GetScreenMatrix()
    {
        auto m = Identity4();
        double hw = ViewportWidth * 0.5;
        double hh = ViewportHeight * 0.5;
        m[0] = hw;  m[3] = hw;
        m[5] = -hh; m[7] = hh;
        return m;
    }

    array<double>^ AcGsViewTransformCLI::GetWorldToDeviceMatrix()
    {
        return Mul4(GetScreenMatrix(), Mul4(GetProjectionMatrix(), GetViewingMatrix()));
    }

    Vec3CLI AcGsViewTransformCLI::WorldToScreen(Vec3CLI worldPoint)
    {
        array<double>^ vp = Mul4(GetProjectionMatrix(), GetViewingMatrix());
        double x = vp[0] * worldPoint.X + vp[1] * worldPoint.Y + vp[2] * worldPoint.Z + vp[3];
        double y = vp[4] * worldPoint.X + vp[5] * worldPoint.Y + vp[6] * worldPoint.Z + vp[7];
        double z = vp[8] * worldPoint.X + vp[9] * worldPoint.Y + vp[10] * worldPoint.Z + vp[11];
        double w = vp[12] * worldPoint.X + vp[13] * worldPoint.Y + vp[14] * worldPoint.Z + vp[15];
        if (std::fabs(w) > 1e-6) { x /= w; y /= w; z /= w; }

        float sx = static_cast<float>((x * 0.5 + 0.5) * ViewportWidth);
        float sy = static_cast<float>((0.5 - y * 0.5) * ViewportHeight);
        return MakeVec(sx, sy, static_cast<float>(z));
    }

    void AcGsViewTransformCLI::ScreenToWorldRay(
        int screenX,
        int screenY,
        [System::Runtime::InteropServices::Out] Vec3CLI% outOrigin,
        [System::Runtime::InteropServices::Out] Vec3CLI% outDirection)
    {
        double ndcX = (2.0 * screenX) / std::max(1, ViewportWidth) - 1.0;
        double ndcY = 1.0 - (2.0 * screenY) / std::max(1, ViewportHeight);

        Vec3CLI forward = NormalizeVec(SubVec(Target, Position));
        Vec3CLI right = NormalizeVec(CrossVec(forward, UpVector));
        Vec3CLI up = NormalizeVec(CrossVec(right, forward));

        if (!IsPerspective)
        {
            double wx = ndcX * (FieldWidth * 0.5);
            double wy = ndcY * (FieldHeight * 0.5);
            outOrigin = AddVec(Position, AddVec(ScaleVec(right, static_cast<float>(wx)), ScaleVec(up, static_cast<float>(wy))));
            outDirection = forward;
        }
        else
        {
            outOrigin = Position;
            double wx = ndcX * (FieldWidth * 0.5);
            double wy = ndcY * (FieldHeight * 0.5);
            Vec3CLI targetPt = AddVec(Target, AddVec(ScaleVec(right, static_cast<float>(wx)), ScaleVec(up, static_cast<float>(wy))));
            outDirection = NormalizeVec(SubVec(targetPt, Position));
        }
    }

    // ==================== AcGsViewCLI ====================
    AcGsViewCLI::AcGsViewCLI(AcGsDeviceCLI^ device, GsViewCLI^ nativeView)
    {
        _device = device;
        _nativeView = nativeView;
        _transform = gcnew AcGsViewTransformCLI();
        _visualStyle = gcnew AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI::ShadedWithEdges);
        _models = gcnew System::Collections::Generic::List<AcGsModelCLI^>();
        _drawableModels = gcnew System::Collections::Generic::Dictionary<AcGiDrawableCLI^, AcGsModelCLI^>();
        _extentsValid = false;
        _isInvalid = true;

        if (_device != nullptr)
        {
            _transform->SetViewportSize(_device->Width, _device->Height);
        }
    }

    AcGsViewCLI::~AcGsViewCLI()
    {
        EraseAll();
        if (_nativeView != nullptr)
        {
            delete _nativeView;
            _nativeView = nullptr;
        }
    }

    GsViewCLI^ AcGsViewCLI::NativeView::get() { return _nativeView; }
    AcGsDeviceCLI^ AcGsViewCLI::Device::get() { return _device; }
    AcGsViewTransformCLI^ AcGsViewCLI::ViewTransform::get() { return _transform; }
    bool AcGsViewCLI::IsInvalid::get() { return _isInvalid; }
    bool AcGsViewCLI::HasValidExtents::get() { return _extentsValid; }

    AcGiVisualStyleCLI^ AcGsViewCLI::VisualStyle::get() { return _visualStyle; }
    void AcGsViewCLI::VisualStyle::set(AcGiVisualStyleCLI^ value)
    {
        if (value == nullptr) return;
        _visualStyle = value;
        if (_nativeView != nullptr) _nativeView->SetVisualStyle(_visualStyle->ToGsVisualStyle());
        Invalidate();
    }

    void AcGsViewCLI::SyncCameraToNative()
    {
        if (_nativeView == nullptr) return;
        Vec3CLI offset = SubVec(_transform->Position, _transform->Target);
        double r = std::sqrt(offset.X * offset.X + offset.Y * offset.Y + offset.Z * offset.Z);
        if (r < 1e-4) return;
        // Day DU camera (position/target/up/field) thay vi chi yaw/pitch; giu kieu chieu hien tai cua native
        _nativeView->SetView(_transform->Position, _transform->Target, _transform->UpVector,
                             static_cast<float>(_transform->FieldWidth), static_cast<float>(_transform->FieldHeight),
                             _nativeView->IsPerspective);
    }

    void AcGsViewCLI::SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, double fieldWidth, double fieldHeight, bool perspective)
    {
        _transform->SetView(position, target, upVector, fieldWidth, fieldHeight, perspective);
        if (_nativeView != nullptr)
            _nativeView->SetView(position, target, upVector, static_cast<float>(fieldWidth), static_cast<float>(fieldHeight), perspective);
    }

    void AcGsViewCLI::SetViewPreset(GsViewPreset preset)
    {
        _transform->SetViewPreset(preset);
        if (_nativeView != nullptr) _nativeView->SetViewPreset(preset);
    }

    bool AcGsViewCLI::Add(AcGiDrawableCLI^ drawable, AcGsModelCLI^ model)
    {
        if (drawable == nullptr || model == nullptr) return false;
        if (!_models->Contains(model)) _models->Add(model);
        _drawableModels[drawable] = model;
        model->Add(drawable, nullptr);
        _extentsValid = false;
        _isInvalid = true;
        return true;
    }

    bool AcGsViewCLI::Erase(AcGiDrawableCLI^ drawable)
    {
        if (drawable == nullptr) return false;
        AcGsModelCLI^ model = nullptr;
        if (_drawableModels->TryGetValue(drawable, model))
        {
            _drawableModels->Remove(drawable);
            if (model != nullptr) model->Erase(drawable, nullptr);
            _extentsValid = false;
            _isInvalid = true;
            return true;
        }
        return false;
    }

    void AcGsViewCLI::EraseAll()
    {
        for each (AcGsModelCLI^ m in _models)
        {
            if (m != nullptr) m->EraseAll();
        }
        _models->Clear();
        _drawableModels->Clear();
        _extentsValid = false;
        _isInvalid = true;
        if (_nativeView != nullptr) _nativeView->Clear();
    }

    void AcGsViewCLI::Invalidate()
    {
        _isInvalid = true;
        _extentsValid = false;
    }

    void AcGsViewCLI::Update()
    {
        auto context = gcnew AcGiContextCLI();
        context->ViewDirection = SubVec(_transform->Position, _transform->Target);
        auto wd = gcnew AcGiWorldDrawCLI(context);

        if (_nativeView != nullptr) _nativeView->Clear();

        bool hasAny = false;
        AabbCLI acc{};
        for each (AcGsModelCLI^ model in _models)
        {
            if (model == nullptr) continue;
            for each (AcGsNodeCLI^ node in model->Nodes)
            {
                if (node == nullptr) continue;
                node->Update(wd);
                if (node->CachedMesh != nullptr && node->CachedMesh->Vertices != nullptr && node->CachedMesh->Vertices->Length >= 3)
                {
                    if (_nativeView != nullptr) _nativeView->AddMesh(node->CachedMesh, 0.0f, 0.0f, 0.0f);
                    acc = hasAny ? UnionAabb(acc, node->WorldBounds) : node->WorldBounds;
                    hasAny = true;
                }
            }
        }

        _cachedExtents = acc;
        _extentsValid = hasAny;
        if (_nativeView != nullptr)
        {
            _nativeView->SetVisualStyle(_visualStyle->ToGsVisualStyle());
            _nativeView->Render();
        }
        _isInvalid = false;
    }

    AabbCLI AcGsViewCLI::GetExtents()
    {
        if (_extentsValid) return _cachedExtents;
        auto wd = gcnew AcGiWorldDrawCLI();
        bool hasAny = false;
        AabbCLI acc{};
        for each (AcGsModelCLI^ model in _models)
        {
            if (model == nullptr) continue;
            AabbCLI me = model->GetExtents(wd);
            if (model->NodeCount > 0)
            {
                acc = hasAny ? UnionAabb(acc, me) : me;
                hasAny = true;
            }
        }
        _cachedExtents = acc;
        _extentsValid = hasAny;
        return _cachedExtents;
    }

    void AcGsViewCLI::ZoomExtents()
    {
        AabbCLI ext = GetExtents();
        if (_extentsValid)
        {
            float span = std::max(10.0f, ext.Radius * 2.4f);
            Vec3CLI dir = NormalizeVec(SubVec(_transform->Position, _transform->Target));
            _transform->Target = ext.Center;
            _transform->Position = AddVec(ext.Center, ScaleVec(dir, span * 1.5f));
            _transform->FieldWidth = span;
            _transform->FieldHeight = span * 0.75;
        }
        if (_nativeView != nullptr)
        {
            _nativeView->ZoomExtents();
            PullNativeCamera(_nativeView, _transform);
        }
    }

    void AcGsViewCLI::ZoomWindow(Vec3CLI minPoint, Vec3CLI maxPoint)
    {
        PullNativeCamera(_nativeView, _transform);
        Vec3CLI center = MakeVec((minPoint.X + maxPoint.X) * 0.5f, (minPoint.Y + maxPoint.Y) * 0.5f, (minPoint.Z + maxPoint.Z) * 0.5f);
        double w = std::max(1.0, static_cast<double>(std::fabs(maxPoint.X - minPoint.X)));
        double h = std::max(1.0, static_cast<double>(std::fabs(maxPoint.Y - minPoint.Y)));
        Vec3CLI dir = NormalizeVec(SubVec(_transform->Position, _transform->Target));
        double dist = std::max(w, h) * 1.5;
        _transform->Target = center;
        _transform->Position = AddVec(center, ScaleVec(dir, static_cast<float>(dist)));
        _transform->FieldWidth = w;
        _transform->FieldHeight = h;
        SyncCameraToNative();
    }

    void AcGsViewCLI::Dolly(Vec3CLI delta)
    {
        PullNativeCamera(_nativeView, _transform);
        _transform->Position = AddVec(_transform->Position, delta);
        _transform->Target = AddVec(_transform->Target, delta);
        SyncCameraToNative();
    }

    void AcGsViewCLI::Orbit(double yawDeltaDeg, double pitchDeltaDeg)
    {
        PullNativeCamera(_nativeView, _transform);
        _transform->Orbit(yawDeltaDeg, pitchDeltaDeg);
        SyncCameraToNative();
    }

    void AcGsViewCLI::Roll(double angleDeg)
    {
        PullNativeCamera(_nativeView, _transform);
        double rad = angleDeg * (3.14159265358979323846 / 180.0);
        Vec3CLI f = NormalizeVec(SubVec(_transform->Target, _transform->Position));
        Vec3CLI r = NormalizeVec(CrossVec(f, _transform->UpVector));
        Vec3CLI u = CrossVec(r, f);
        _transform->UpVector = NormalizeVec(AddVec(ScaleVec(u, static_cast<float>(std::cos(rad))), ScaleVec(r, static_cast<float>(std::sin(rad)))));
        SyncCameraToNative();   // truoc day Roll khong bao gio toi native
    }

    int AcGsViewCLI::PickAt(int screenX, int screenY)
    {
        return _nativeView != nullptr ? _nativeView->PickAt(screenX, screenY) : -1;
    }

    int AcGsViewCLI::GetSelectedIndex()
    {
        return _nativeView != nullptr ? _nativeView->GetSelectedIndex() : -1;
    }

    void AcGsViewCLI::SetSelectedIndex(int index)
    {
        if (_nativeView != nullptr) _nativeView->SetSelectedIndex(index);
    }

    // ==================== AcGsDeviceCLI ====================
    AcGsDeviceCLI::AcGsDeviceCLI(System::IntPtr parentHwnd, int width, int height)
    {
        _parentHwnd = parentHwnd;
        _width = std::max(1, width);
        _height = std::max(1, height);
        BackgroundColor = 0xFF1E1E1Eu;
        _views = gcnew System::Collections::Generic::List<AcGsViewCLI^>();
    }

    AcGsDeviceCLI::~AcGsDeviceCLI()
    {
        EraseAll();
    }

    System::IntPtr AcGsDeviceCLI::ParentHwnd::get() { return _parentHwnd; }
    int AcGsDeviceCLI::Width::get() { return _width; }
    int AcGsDeviceCLI::Height::get() { return _height; }
    System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ AcGsDeviceCLI::Views::get() { return _views->AsReadOnly(); }

    bool AcGsDeviceCLI::Add(AcGsViewCLI^ view)
    {
        if (view == nullptr || _views->Contains(view)) return false;
        _views->Add(view);
        view->ViewTransform->SetViewportSize(_width, _height);
        return true;
    }

    bool AcGsDeviceCLI::Erase(AcGsViewCLI^ view)
    {
        return view != nullptr ? _views->Remove(view) : false;
    }

    void AcGsDeviceCLI::EraseAll()
    {
        _views->Clear();
    }

    void AcGsDeviceCLI::OnSize(int width, int height)
    {
        _width = std::max(1, width);
        _height = std::max(1, height);
        for each (AcGsViewCLI^ v in _views)
        {
            if (v == nullptr) continue;
            v->ViewTransform->SetViewportSize(_width, _height);
            if (v->NativeView != nullptr) v->NativeView->Resize(_width, _height);
        }
    }

    void AcGsDeviceCLI::Invalidate()
    {
        for each (AcGsViewCLI^ v in _views)
        {
            if (v != nullptr) v->Invalidate();
        }
    }

    void AcGsDeviceCLI::Update()
    {
        for each (AcGsViewCLI^ v in _views)
        {
            if (v != nullptr) v->Update();
        }
    }

    // ==================== AcGsManagerCLI ====================
    AcGsManagerCLI::AcGsManagerCLI()
    {
        _devices = gcnew System::Collections::Generic::List<AcGsDeviceCLI^>();
        _models = gcnew System::Collections::Generic::List<AcGsModelCLI^>();
        _views = gcnew System::Collections::Generic::List<AcGsViewCLI^>();
        _viewportMap = gcnew System::Collections::Generic::Dictionary<int, AcGsViewCLI^>();
    }

    AcGsManagerCLI::~AcGsManagerCLI()
    {
        for each (AcGsViewCLI^ v in _views) delete v;
        for each (AcGsModelCLI^ m in _models) delete m;
        for each (AcGsDeviceCLI^ d in _devices) delete d;
        _views->Clear();
        _models->Clear();
        _devices->Clear();
        _viewportMap->Clear();
    }

    System::Collections::Generic::IReadOnlyList<AcGsDeviceCLI^>^ AcGsManagerCLI::Devices::get() { return _devices->AsReadOnly(); }
    System::Collections::Generic::IReadOnlyList<AcGsModelCLI^>^ AcGsManagerCLI::Models::get() { return _models->AsReadOnly(); }
    System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ AcGsManagerCLI::Views::get() { return _views->AsReadOnly(); }

    AcGsDeviceCLI^ AcGsManagerCLI::CreateAutoCADDevice(System::IntPtr parentHwnd, int width, int height)
    {
        auto dev = gcnew AcGsDeviceCLI(parentHwnd, width, height);
        _devices->Add(dev);
        return dev;
    }

    AcGsModelCLI^ AcGsManagerCLI::CreateAutoCADModel()
    {
        return CreateAutoCADModel(AcGsRenderTypeCLI::Main);
    }

    AcGsModelCLI^ AcGsManagerCLI::CreateAutoCADModel(AcGsRenderTypeCLI renderType)
    {
        auto model = gcnew AcGsModelCLI(renderType);
        _models->Add(model);
        return model;
    }

    AcGsViewCLI^ AcGsManagerCLI::CreateAutoCADView(AcGsDeviceCLI^ device)
    {
        GsViewCLI^ nativeView = nullptr;
        if (device != nullptr && device->ParentHwnd != System::IntPtr::Zero)
        {
            nativeView = gcnew GsViewCLI(device->ParentHwnd, device->Width, device->Height);
        }
        return CreateAutoCADView(device, nativeView);
    }

    AcGsViewCLI^ AcGsManagerCLI::CreateAutoCADView(AcGsDeviceCLI^ device, GsViewCLI^ existingNativeView)
    {
        auto view = gcnew AcGsViewCLI(device, existingNativeView);
        _views->Add(view);
        if (device != nullptr) device->Add(view);
        if (!_viewportMap->ContainsKey(1)) _viewportMap[1] = view;
        return view;
    }

    void AcGsManagerCLI::DestroyAutoCADDevice(AcGsDeviceCLI^ device)
    {
        if (device == nullptr) return;
        _devices->Remove(device);
        delete device;
    }

    void AcGsManagerCLI::DestroyAutoCADModel(AcGsModelCLI^ model)
    {
        if (model == nullptr) return;
        _models->Remove(model);
        delete model;
    }

    void AcGsManagerCLI::DestroyAutoCADView(AcGsViewCLI^ view)
    {
        if (view == nullptr) return;
        if (view->Device != nullptr) view->Device->Erase(view);
        _views->Remove(view);
        delete view;
    }

    AcGsViewCLI^ AcGsManagerCLI::GetCurrentAcGsView(int viewportNumber)
    {
        AcGsViewCLI^ view = nullptr;
        _viewportMap->TryGetValue(viewportNumber, view);
        return view;
    }

    void AcGsManagerCLI::SetCurrentAcGsView(int viewportNumber, AcGsViewCLI^ view)
    {
        _viewportMap[viewportNumber] = view;
    }

} // namespace NativeCLI
} // namespace MyCAD
