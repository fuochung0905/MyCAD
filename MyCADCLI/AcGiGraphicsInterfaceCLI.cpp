#include "AcGiGraphicsInterfaceCLI.h"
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

        inline Vec3CLI NormalizeVec(Vec3CLI v)
        {
            float len = std::sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z);
            if (len < 1e-6f) return MakeVec(0.0f, 0.0f, 1.0f);
            return MakeVec(v.X / len, v.Y / len, v.Z / len);
        }

        inline Vec3CLI CrossVec(Vec3CLI a, Vec3CLI b)
        {
            return MakeVec(
                a.Y * b.Z - a.Z * b.Y,
                a.Z * b.X - a.X * b.Z,
                a.X * b.Y - a.Y * b.X);
        }

        void ComputeOrthonormalBasis(Vec3CLI normal, Vec3CLI& uAxis, Vec3CLI& vAxis)
        {
            Vec3CLI n = NormalizeVec(normal);
            Vec3CLI ref = (std::fabs(n.Z) < 0.9f) ? MakeVec(0.0f, 0.0f, 1.0f) : MakeVec(1.0f, 0.0f, 0.0f);
            uAxis = NormalizeVec(CrossVec(ref, n));
            vAxis = NormalizeVec(CrossVec(n, uAxis));
        }

        AabbCLI ComputeBoundsFromVerts(System::Collections::Generic::List<float>^ verts)
        {
            AabbCLI box{};
            if (verts == nullptr || verts->Count < 3) return box;

            float minX = verts[0], minY = verts[1], minZ = verts[2];
            float maxX = minX, maxY = minY, maxZ = minZ;
            for (int i = 3; i + 2 < verts->Count; i += 3)
            {
                float x = verts[i], y = verts[i + 1], z = verts[i + 2];
                if (x < minX) minX = x; if (x > maxX) maxX = x;
                if (y < minY) minY = y; if (y > maxY) maxY = y;
                if (z < minZ) minZ = z; if (z > maxZ) maxZ = z;
            }
            box.Min = MakeVec(minX, minY, minZ);
            box.Max = MakeVec(maxX, maxY, maxZ);
            box.Center = MakeVec((minX + maxX) * 0.5f, (minY + maxY) * 0.5f, (minZ + maxZ) * 0.5f);
            box.Size = MakeVec(maxX - minX, maxY - minY, maxZ - minZ);
            box.Radius = 0.5f * std::sqrt(box.Size.X * box.Size.X + box.Size.Y * box.Size.Y + box.Size.Z * box.Size.Z);
            return box;
        }
    }

    // ==================== AcGiVisualStyleCLI ====================
    AcGiVisualStyleCLI::AcGiVisualStyleCLI()
    {
        Configure(AcGiVisualStyleTypeCLI::ShadedWithEdges);
    }

    AcGiVisualStyleCLI::AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI styleType)
    {
        Configure(styleType);
    }

    void AcGiVisualStyleCLI::Configure(AcGiVisualStyleTypeCLI styleType)
    {
        Type = styleType;
        Name = styleType.ToString();
        DisplaySilhouettes = false;
        EdgeJitter = 0.0;
        Opacity = 1.0;

        switch (styleType)
        {
        case AcGiVisualStyleTypeCLI::Wireframe2D:
        case AcGiVisualStyleTypeCLI::Wireframe3D:
            DisplayEdges = true;
            FaceLighting = false;
            break;
        case AcGiVisualStyleTypeCLI::Hidden:
            DisplayEdges = true;
            DisplaySilhouettes = true;
            FaceLighting = false;
            break;
        case AcGiVisualStyleTypeCLI::Shaded:
        case AcGiVisualStyleTypeCLI::Realistic:
            DisplayEdges = false;
            FaceLighting = true;
            break;
        case AcGiVisualStyleTypeCLI::Sketchy:
            DisplayEdges = true;
            FaceLighting = false;
            EdgeJitter = 1.5;
            break;
        case AcGiVisualStyleTypeCLI::XRay:
            DisplayEdges = true;
            FaceLighting = true;
            Opacity = 0.5;
            break;
        default:
            DisplayEdges = true;
            FaceLighting = true;
            break;
        }
    }

    GsVisualStyle AcGiVisualStyleCLI::ToGsVisualStyle()
    {
        return static_cast<GsVisualStyle>(static_cast<int>(Type));
    }

    AcGiVisualStyleCLI^ AcGiVisualStyleCLI::FromGsVisualStyle(GsVisualStyle style)
    {
        return gcnew AcGiVisualStyleCLI(static_cast<AcGiVisualStyleTypeCLI>(static_cast<int>(style)));
    }

    // ==================== AcGiSubEntityTraitsCLI ====================
    AcGiSubEntityTraitsCLI::AcGiSubEntityTraitsCLI()
    {
        Reset();
    }

    void AcGiSubEntityTraitsCLI::Reset()
    {
        Color = 7;
        TrueColor = 0xFFFFFFFFu;
        Layer = "0";
        Linetype = "ByLayer";
        LineWeight = 25;
        FillType = AcGiFillTypeCLI::FillAlways;
        SelectionMarker = System::IntPtr::Zero;
        Transparency = 0.0;
        VisualStyle = gcnew AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI::ShadedWithEdges);
    }

    // ==================== AcGiContextCLI ====================
    AcGiContextCLI::AcGiContextCLI()
    {
        Database = nullptr;
        IsGsView = true;
        IsPlotGeneration = false;
        IsBoundaryClipping = false;
        SupportsTrueColor = true;
        ViewDirection = MakeVec(1.0f, -1.0f, 1.0f);
        EffectiveColor = 7;
    }

    AcGiContextCLI::AcGiContextCLI(System::Object^ database) : AcGiContextCLI()
    {
        Database = database;
    }

    // ==================== AcGiGeometryCLI ====================
    array<double>^ AcGiGeometryCLI::CreateIdentityMatrix()
    {
        auto m = gcnew array<double>(16);
        m[0] = 1.0; m[5] = 1.0; m[10] = 1.0; m[15] = 1.0;
        return m;
    }

    array<double>^ AcGiGeometryCLI::MultiplyMatrix4x4(array<double>^ a, array<double>^ b)
    {
        auto r = gcnew array<double>(16);
        for (int row = 0; row < 4; ++row)
        {
            for (int col = 0; col < 4; ++col)
            {
                double sum = 0.0;
                for (int k = 0; k < 4; ++k)
                {
                    sum += a[row * 4 + k] * b[k * 4 + col];
                }
                r[row * 4 + col] = sum;
            }
        }
        return r;
    }

    AcGiGeometryCLI::AcGiGeometryCLI()
    {
        _transformStack = gcnew System::Collections::Generic::Stack<array<double>^>();
        _currentTransform = CreateIdentityMatrix();
    }

    array<double>^ AcGiGeometryCLI::ModelToWorldTransform::get()
    {
        return safe_cast<array<double>^>(_currentTransform->Clone());
    }

    bool AcGiGeometryCLI::PushModelTransform(array<double>^ matrix4x4)
    {
        if (matrix4x4 == nullptr || matrix4x4->Length != 16) return false;
        _transformStack->Push(_currentTransform);
        _currentTransform = MultiplyMatrix4x4(_currentTransform, matrix4x4);
        return true;
    }

    bool AcGiGeometryCLI::PopModelTransform()
    {
        if (_transformStack->Count == 0) return false;
        _currentTransform = _transformStack->Pop();
        return true;
    }

    Vec3CLI AcGiGeometryCLI::TransformPoint(Vec3CLI p)
    {
        array<double>^ m = _currentTransform;
        double x = m[0] * p.X + m[1] * p.Y + m[2] * p.Z + m[3];
        double y = m[4] * p.X + m[5] * p.Y + m[6] * p.Z + m[7];
        double z = m[8] * p.X + m[9] * p.Y + m[10] * p.Z + m[11];
        return MakeVec(static_cast<float>(x), static_cast<float>(y), static_cast<float>(z));
    }

    // ==================== AcGiWorldGeometryCLI ====================
    AcGiWorldGeometryCLI::AcGiWorldGeometryCLI()
    {
        _vertices = gcnew System::Collections::Generic::List<float>();
        _normals = gcnew System::Collections::Generic::List<float>();
        _triangles = gcnew System::Collections::Generic::List<int>();
        _edges = gcnew System::Collections::Generic::List<int>();
        _hasExplicitExtents = false;
    }

    void AcGiWorldGeometryCLI::Clear()
    {
        _vertices->Clear();
        _normals->Clear();
        _triangles->Clear();
        _edges->Clear();
        _hasExplicitExtents = false;
    }

    void AcGiWorldGeometryCLI::SetExtents(array<Vec3CLI>^ newExtents)
    {
        if (newExtents == nullptr || newExtents->Length < 2) return;
        float minX = newExtents[0].X, minY = newExtents[0].Y, minZ = newExtents[0].Z;
        float maxX = minX, maxY = minY, maxZ = minZ;
        for (int i = 1; i < newExtents->Length; ++i)
        {
            Vec3CLI p = newExtents[i];
            if (p.X < minX) minX = p.X; if (p.X > maxX) maxX = p.X;
            if (p.Y < minY) minY = p.Y; if (p.Y > maxY) maxY = p.Y;
            if (p.Z < minZ) minZ = p.Z; if (p.Z > maxZ) maxZ = p.Z;
        }
        _explicitExtents.Min = MakeVec(minX, minY, minZ);
        _explicitExtents.Max = MakeVec(maxX, maxY, maxZ);
        _explicitExtents.Center = MakeVec((minX + maxX) * 0.5f, (minY + maxY) * 0.5f, (minZ + maxZ) * 0.5f);
        _explicitExtents.Size = MakeVec(maxX - minX, maxY - minY, maxZ - minZ);
        _explicitExtents.Radius = 0.5f * std::sqrt(_explicitExtents.Size.X * _explicitExtents.Size.X +
            _explicitExtents.Size.Y * _explicitExtents.Size.Y +
            _explicitExtents.Size.Z * _explicitExtents.Size.Z);
        _hasExplicitExtents = true;
    }

    int AcGiWorldGeometryCLI::AddVertex(Vec3CLI p, Vec3CLI n)
    {
        Vec3CLI tp = TransformPoint(p);
        int idx = _vertices->Count / 3;
        _vertices->Add(tp.X);
        _vertices->Add(tp.Y);
        _vertices->Add(tp.Z);
        _normals->Add(n.X);
        _normals->Add(n.Y);
        _normals->Add(n.Z);
        return idx;
    }

    void AcGiWorldGeometryCLI::AddEdgeSegment(Vec3CLI a, Vec3CLI b)
    {
        Vec3CLI up = MakeVec(0.0f, 0.0f, 1.0f);
        int ia = AddVertex(a, up);
        int ib = AddVertex(b, up);
        _edges->Add(ia);
        _edges->Add(ib);
    }

    void AcGiWorldGeometryCLI::AppendMesh(CadMeshCLI^ mesh)
    {
        if (mesh == nullptr || mesh->Vertices == nullptr || mesh->Vertices->Length < 3) return;
        int baseIdx = _vertices->Count / 3;
        int vCount = mesh->Vertices->Length / 3;
        for (int i = 0; i < vCount; ++i)
        {
            Vec3CLI p = MakeVec(mesh->Vertices[i * 3], mesh->Vertices[i * 3 + 1], mesh->Vertices[i * 3 + 2]);
            Vec3CLI tp = TransformPoint(p);
            _vertices->Add(tp.X);
            _vertices->Add(tp.Y);
            _vertices->Add(tp.Z);

            if (mesh->Normals != nullptr && i * 3 + 2 < mesh->Normals->Length)
            {
                _normals->Add(mesh->Normals[i * 3]);
                _normals->Add(mesh->Normals[i * 3 + 1]);
                _normals->Add(mesh->Normals[i * 3 + 2]);
            }
            else
            {
                _normals->Add(0.0f); _normals->Add(0.0f); _normals->Add(1.0f);
            }
        }
        if (mesh->Triangles != nullptr)
        {
            for each (int t in mesh->Triangles) _triangles->Add(baseIdx + t);
        }
        if (mesh->Edges != nullptr)
        {
            for each (int e in mesh->Edges) _edges->Add(baseIdx + e);
        }
    }

    void AcGiWorldGeometryCLI::AppendCadMesh(CadMeshCLI^ mesh)
    {
        AppendMesh(mesh);
    }

    CadMeshCLI^ AcGiWorldGeometryCLI::ToCadMesh()
    {
        auto mesh = gcnew CadMeshCLI();
        mesh->Vertices = _vertices->ToArray();
        mesh->Normals = _normals->ToArray();
        mesh->Triangles = _triangles->ToArray();
        mesh->Edges = _edges->ToArray();
        mesh->Bounds = _hasExplicitExtents ? _explicitExtents : ComputeBoundsFromVerts(_vertices);
        return mesh;
    }

    bool AcGiWorldGeometryCLI::Circle(Vec3CLI center, double radius, Vec3CLI normal)
    {
        const int segs = 36;
        Vec3CLI u, v;
        ComputeOrthonormalBasis(normal, u, v);
        Vec3CLI n = NormalizeVec(normal);
        int baseIdx = _vertices->Count / 3;
        for (int i = 0; i < segs; ++i)
        {
            double a = (2.0 * 3.14159265358979323846 * i) / segs;
            float ca = static_cast<float>(std::cos(a) * radius);
            float sa = static_cast<float>(std::sin(a) * radius);
            Vec3CLI pt = MakeVec(
                center.X + u.X * ca + v.X * sa,
                center.Y + u.Y * ca + v.Y * sa,
                center.Z + u.Z * ca + v.Z * sa);
            AddVertex(pt, n);
            _edges->Add(baseIdx + i);
            _edges->Add(baseIdx + ((i + 1) % segs));
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::CircularArc(Vec3CLI center, double radius, Vec3CLI normal, Vec3CLI startVector, double sweepAngle)
    {
        const int segs = 24;
        Vec3CLI n = NormalizeVec(normal);
        Vec3CLI u = NormalizeVec(startVector);
        Vec3CLI v = NormalizeVec(CrossVec(n, u));
        int baseIdx = _vertices->Count / 3;
        for (int i = 0; i <= segs; ++i)
        {
            double a = (sweepAngle * i) / segs;
            float ca = static_cast<float>(std::cos(a) * radius);
            float sa = static_cast<float>(std::sin(a) * radius);
            Vec3CLI pt = MakeVec(
                center.X + u.X * ca + v.X * sa,
                center.Y + u.Y * ca + v.Y * sa,
                center.Z + u.Z * ca + v.Z * sa);
            AddVertex(pt, n);
            if (i > 0)
            {
                _edges->Add(baseIdx + i - 1);
                _edges->Add(baseIdx + i);
            }
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::Polyline(array<Vec3CLI>^ points, Vec3CLI normal, System::IntPtr subEntityMarker)
    {
        if (points == nullptr || points->Length < 2) return false;
        Vec3CLI n = NormalizeVec(normal);
        int baseIdx = _vertices->Count / 3;
        for (int i = 0; i < points->Length; ++i)
        {
            AddVertex(points[i], n);
            if (i > 0)
            {
                _edges->Add(baseIdx + i - 1);
                _edges->Add(baseIdx + i);
            }
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::Polygon(array<Vec3CLI>^ points)
    {
        if (points == nullptr || points->Length < 3) return false;
        Vec3CLI n = MakeVec(0.0f, 0.0f, 1.0f);
        int baseIdx = _vertices->Count / 3;
        for (int i = 0; i < points->Length; ++i)
        {
            AddVertex(points[i], n);
            _edges->Add(baseIdx + i);
            _edges->Add(baseIdx + ((i + 1) % points->Length));
        }
        for (int i = 1; i + 1 < points->Length; ++i)
        {
            _triangles->Add(baseIdx);
            _triangles->Add(baseIdx + i);
            _triangles->Add(baseIdx + i + 1);
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::Mesh(int rows, int cols, array<Vec3CLI>^ vertexList, array<int>^ faceList)
    {
        if (vertexList == nullptr || rows < 2 || cols < 2) return false;
        int baseIdx = _vertices->Count / 3;
        Vec3CLI up = MakeVec(0.0f, 0.0f, 1.0f);
        for (int i = 0; i < vertexList->Length; ++i) AddVertex(vertexList[i], up);

        if (faceList != nullptr && faceList->Length >= 3)
        {
            for (int i = 0; i + 2 < faceList->Length; i += 3)
            {
                _triangles->Add(baseIdx + faceList[i]);
                _triangles->Add(baseIdx + faceList[i + 1]);
                _triangles->Add(baseIdx + faceList[i + 2]);
            }
        }
        else
        {
            for (int r = 0; r < rows - 1; ++r)
            {
                for (int c = 0; c < cols - 1; ++c)
                {
                    int i0 = baseIdx + r * cols + c;
                    int i1 = i0 + 1;
                    int i2 = i0 + cols;
                    int i3 = i2 + 1;
                    _triangles->Add(i0); _triangles->Add(i1); _triangles->Add(i3);
                    _triangles->Add(i0); _triangles->Add(i3); _triangles->Add(i2);
                    _edges->Add(i0); _edges->Add(i1);
                    _edges->Add(i0); _edges->Add(i2);
                }
            }
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::Shell(array<Vec3CLI>^ vertexList, array<int>^ faceList)
    {
        if (vertexList == nullptr || vertexList->Length == 0) return false;
        int baseIdx = _vertices->Count / 3;
        Vec3CLI up = MakeVec(0.0f, 0.0f, 1.0f);
        for (int i = 0; i < vertexList->Length; ++i) AddVertex(vertexList[i], up);

        if (faceList != nullptr)
        {
            int idx = 0;
            while (idx < faceList->Length)
            {
                int count = std::abs(faceList[idx++]);
                if (count < 3 || idx + count > faceList->Length) break;
                for (int k = 0; k < count; ++k)
                {
                    _edges->Add(baseIdx + faceList[idx + k]);
                    _edges->Add(baseIdx + faceList[idx + ((k + 1) % count)]);
                }
                for (int k = 1; k + 1 < count; ++k)
                {
                    _triangles->Add(baseIdx + faceList[idx]);
                    _triangles->Add(baseIdx + faceList[idx + k]);
                    _triangles->Add(baseIdx + faceList[idx + k + 1]);
                }
                idx += count;
            }
        }
        return true;
    }

    bool AcGiWorldGeometryCLI::Text(Vec3CLI position, Vec3CLI normal, Vec3CLI direction, double height, double width, double oblique, System::String^ message)
    {
        if (System::String::IsNullOrEmpty(message)) return false;
        double len = std::max(1.0, static_cast<double>(message->Length)) * height * 0.6;
        Vec3CLI d = NormalizeVec(direction);
        Vec3CLI n = NormalizeVec(normal);
        Vec3CLI up = NormalizeVec(CrossVec(n, d));
        Vec3CLI p0 = position;
        Vec3CLI p1 = MakeVec(p0.X + d.X * static_cast<float>(len), p0.Y + d.Y * static_cast<float>(len), p0.Z + d.Z * static_cast<float>(len));
        Vec3CLI p2 = MakeVec(p1.X + up.X * static_cast<float>(height), p1.Y + up.Y * static_cast<float>(height), p1.Z + up.Z * static_cast<float>(height));
        Vec3CLI p3 = MakeVec(p0.X + up.X * static_cast<float>(height), p0.Y + up.Y * static_cast<float>(height), p0.Z + up.Z * static_cast<float>(height));
        AddEdgeSegment(p0, p1);
        AddEdgeSegment(p1, p2);
        AddEdgeSegment(p2, p3);
        AddEdgeSegment(p3, p0);
        return true;
    }

    bool AcGiWorldGeometryCLI::Xline(Vec3CLI firstPoint, Vec3CLI secondPoint)
    {
        Vec3CLI dir = NormalizeVec(MakeVec(secondPoint.X - firstPoint.X, secondPoint.Y - firstPoint.Y, secondPoint.Z - firstPoint.Z));
        Vec3CLI a = MakeVec(firstPoint.X - dir.X * 1000.0f, firstPoint.Y - dir.Y * 1000.0f, firstPoint.Z - dir.Z * 1000.0f);
        Vec3CLI b = MakeVec(firstPoint.X + dir.X * 1000.0f, firstPoint.Y + dir.Y * 1000.0f, firstPoint.Z + dir.Z * 1000.0f);
        AddEdgeSegment(a, b);
        return true;
    }

    bool AcGiWorldGeometryCLI::Ray(Vec3CLI basePoint, Vec3CLI point)
    {
        Vec3CLI dir = NormalizeVec(MakeVec(point.X - basePoint.X, point.Y - basePoint.Y, point.Z - basePoint.Z));
        Vec3CLI b = MakeVec(basePoint.X + dir.X * 1000.0f, basePoint.Y + dir.Y * 1000.0f, basePoint.Z + dir.Z * 1000.0f);
        AddEdgeSegment(basePoint, b);
        return true;
    }

    bool AcGiWorldGeometryCLI::Draw(AcGiDrawableCLI^ drawable)
    {
        if (drawable == nullptr) return false;
        auto subWd = gcnew AcGiWorldDrawCLI();
        bool ok = drawable->WorldDraw(subWd);
        AppendMesh(subWd->BuildCompositeMesh());
        return ok;
    }

    // ==================== AcGiViewportGeometryCLI ====================
    AcGiViewportGeometryCLI::AcGiViewportGeometryCLI()
    {
        _eyePolylines = gcnew System::Collections::Generic::List<array<Vec3CLI>^>();
        _dcPolylines = gcnew System::Collections::Generic::List<array<Vec3CLI>^>();
    }

    int AcGiViewportGeometryCLI::EyePolylineCount::get()
    {
        return _eyePolylines->Count;
    }

    int AcGiViewportGeometryCLI::DcPolylineCount::get()
    {
        return _dcPolylines->Count;
    }

    bool AcGiViewportGeometryCLI::PolylineEye(array<Vec3CLI>^ points)
    {
        if (points == nullptr || points->Length < 2) return false;
        _eyePolylines->Add(points);
        return true;
    }

    bool AcGiViewportGeometryCLI::PolygonEye(array<Vec3CLI>^ points)
    {
        if (points == nullptr || points->Length < 3) return false;
        _eyePolylines->Add(points);
        return true;
    }

    bool AcGiViewportGeometryCLI::PolylineDc(array<Vec3CLI>^ points)
    {
        if (points == nullptr || points->Length < 2) return false;
        _dcPolylines->Add(points);
        return true;
    }

    bool AcGiViewportGeometryCLI::PolygonDc(array<Vec3CLI>^ points)
    {
        if (points == nullptr || points->Length < 3) return false;
        _dcPolylines->Add(points);
        return true;
    }

    bool AcGiViewportGeometryCLI::RasterImageDc(Vec3CLI origin, Vec3CLI uVector, Vec3CLI vVector, int width, int height)
    {
        if (width <= 0 || height <= 0) return false;
        auto quad = gcnew array<Vec3CLI>(4);
        quad[0] = origin;
        quad[1] = MakeVec(origin.X + uVector.X, origin.Y + uVector.Y, origin.Z + uVector.Z);
        quad[2] = MakeVec(quad[1].X + vVector.X, quad[1].Y + vVector.Y, quad[1].Z + vVector.Z);
        quad[3] = MakeVec(origin.X + vVector.X, origin.Y + vVector.Y, origin.Z + vVector.Z);
        _dcPolylines->Add(quad);
        return true;
    }

    // ==================== AcGiCommonDrawCLI ====================
    AcGiCommonDrawCLI::AcGiCommonDrawCLI()
    {
        RegenType = AcGiRegenTypeCLI::StandardDisplay;
        IsDragging = false;
        NumberOfIsolines = 4;
        SubEntityTraits = gcnew AcGiSubEntityTraitsCLI();
        Context = gcnew AcGiContextCLI();
    }

    double AcGiCommonDrawCLI::Deviation(int deviationType, Vec3CLI pointOnCurve)
    {
        return 0.05;
    }

    // ==================== AcGiWorldDrawCLI ====================
    AcGiWorldDrawCLI::AcGiWorldDrawCLI()
    {
        _geometry = gcnew AcGiWorldGeometryCLI();
    }

    AcGiWorldDrawCLI::AcGiWorldDrawCLI(AcGiContextCLI^ context)
    {
        Context = context != nullptr ? context : gcnew AcGiContextCLI();
        _geometry = gcnew AcGiWorldGeometryCLI();
    }

    AcGiWorldGeometryCLI^ AcGiWorldDrawCLI::Geometry::get()
    {
        return _geometry;
    }

    AcGiGeometryCLI^ AcGiWorldDrawCLI::RawGeometry::get()
    {
        return _geometry;
    }

    CadMeshCLI^ AcGiWorldDrawCLI::BuildCompositeMesh()
    {
        return _geometry->ToCadMesh();
    }

    void AcGiWorldDrawCLI::Reset()
    {
        _geometry->Clear();
        SubEntityTraits->Reset();
    }

    // ==================== AcGiViewportDrawCLI ====================
    AcGiViewportDrawCLI::AcGiViewportDrawCLI()
    {
        ViewportId = 1;
        ViewDirection = MakeVec(1.0f, -1.0f, 1.0f);
        _geometry = gcnew AcGiViewportGeometryCLI();
    }

    AcGiViewportDrawCLI::AcGiViewportDrawCLI(int viewportId, Vec3CLI viewDirection, AcGiContextCLI^ context)
    {
        ViewportId = viewportId;
        ViewDirection = viewDirection;
        Context = context != nullptr ? context : gcnew AcGiContextCLI();
        _geometry = gcnew AcGiViewportGeometryCLI();
    }

    AcGiViewportGeometryCLI^ AcGiViewportDrawCLI::Geometry::get()
    {
        return _geometry;
    }

    AcGiGeometryCLI^ AcGiViewportDrawCLI::RawGeometry::get()
    {
        return _geometry;
    }

    void AcGiViewportDrawCLI::Reset()
    {
        _geometry->Clear();
        SubEntityTraits->Reset();
    }

} // namespace NativeCLI
} // namespace MyCAD
