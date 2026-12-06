#include "AcDbEntityBaseCLI.h"

using namespace System;
using namespace System::Collections::Generic;

namespace MyCAD {
namespace NativeCLI {

    AcDbObjectCLI::AcDbObjectCLI()
    {
        Handle = 0;
        ObjectId = 0;
        OwnerId = 0;
        IsErased = false;
        IsReadEnabled = true;
        IsWriteEnabled = true;
        IsNotifyEnabled = false;
        IsNewObject = true;
        GsNode = nullptr;
        PersistentReactorIds = gcnew List<System::Int64>();
        ExtensionData = gcnew Dictionary<String^, String^>();
        XDataTags = gcnew Dictionary<String^, String^>();
        ExtensionDictionary = gcnew Dictionary<String^, System::Int64>();
    }

    bool AcDbObjectCLI::UpgradeOpen()
    {
        IsWriteEnabled = true;
        return true;
    }

    bool AcDbObjectCLI::DowngradeOpen()
    {
        IsWriteEnabled = false;
        return true;
    }

    void AcDbObjectCLI::Erase(bool eraseIt)
    {
        IsErased = eraseIt;
    }

    void AcDbObjectCLI::Close()
    {
        IsNewObject = false;
    }

    void AcDbObjectCLI::Goodbye()
    {
    }

    bool AcDbObjectCLI::Audit()
    {
        return Handle > 0 || ObjectId > 0 || !IsErased;
    }

    void AcDbObjectCLI::CreateExtensionDictionary()
    {
        if (ExtensionDictionary == nullptr) ExtensionDictionary = gcnew Dictionary<String^, System::Int64>();
    }

    void AcDbObjectCLI::ReleaseExtensionDictionary()
    {
        if (ExtensionDictionary != nullptr) ExtensionDictionary->Clear();
    }

    void AcDbObjectCLI::AddPersistentReactor(System::Int64 reactorId)
    {
        if (!PersistentReactorIds->Contains(reactorId)) PersistentReactorIds->Add(reactorId);
    }

    void AcDbObjectCLI::RemovePersistentReactor(System::Int64 reactorId)
    {
        PersistentReactorIds->Remove(reactorId);
    }

    AabbCLI AcDbObjectCLI::Bounds::get()
    {
        array<float>^ b = GetBoundsMinMax();
        AabbCLI box{};
        if (b != nullptr && b->Length >= 6)
        {
            box.Min = Vec3CLI{ b[0], b[1], b[2] };
            box.Max = Vec3CLI{ b[3], b[4], b[5] };
            box.Center = Vec3CLI{ (b[0] + b[3]) * 0.5f, (b[1] + b[4]) * 0.5f, (b[2] + b[5]) * 0.5f };
            box.Size = Vec3CLI{ b[3] - b[0], b[4] - b[1], b[5] - b[2] };
            box.Radius = MathF::Sqrt(box.Size.X * box.Size.X + box.Size.Y * box.Size.Y + box.Size.Z * box.Size.Z) * 0.5f;
        }
        return box;
    }

    array<float>^ AcDbObjectCLI::GetBoundsMinMax()
    {
        return gcnew array<float>(6);
    }

    System::UInt32 AcDbObjectCLI::SetAttributes(AcGiSubEntityTraitsCLI^ traits)
    {
        return 0;
    }

    bool AcDbObjectCLI::WorldDraw(AcGiWorldDrawCLI^ worldDraw)
    {
        return true;
    }

    void AcDbObjectCLI::ViewportDraw(AcGiViewportDrawCLI^ viewportDraw)
    {
    }

    AcDbEntityCLI::AcDbEntityCLI()
    {
        Layer = "0";
        ColorIndex = 256;
        Linetype = "ByLayer";
        LinetypeScale = 1.0;
        LineWeight = -1;
        Transparency = 0.0;
        Visible = true;
        IsHighlighted = false;
        MaterialId = "ByLayer";
    }

    AabbCLI AcDbEntityCLI::GetGeomExtents()
    {
        return Bounds;
    }

    void AcDbEntityCLI::Highlight()
    {
        IsHighlighted = true;
    }

    void AcDbEntityCLI::Unhighlight()
    {
        IsHighlighted = false;
    }

    void AcDbEntityCLI::TransformBy(array<double>^ matrix4x4)
    {
    }

    array<Vec3CLI>^ AcDbEntityCLI::GetGripPoints()
    {
        AabbCLI b = Bounds;
        return gcnew array<Vec3CLI>{ b.Min, b.Center, b.Max };
    }

    void AcDbEntityCLI::MoveGripPointsAt(array<int>^ indices, Vec3CLI offset)
    {
    }

    array<Vec3CLI>^ AcDbEntityCLI::GetOsnapPoints()
    {
        return GetGripPoints();
    }

    array<Vec3CLI>^ AcDbEntityCLI::IntersectWith(AcDbEntityCLI^ other)
    {
        if (other == nullptr) return gcnew array<Vec3CLI>(0);
        AabbCLI a = Bounds;
        AabbCLI b = other->Bounds;
        bool overlap =
            a.Min.X <= b.Max.X && a.Max.X >= b.Min.X &&
            a.Min.Y <= b.Max.Y && a.Max.Y >= b.Min.Y &&
            a.Min.Z <= b.Max.Z && a.Max.Z >= b.Min.Z;
        if (!overlap) return gcnew array<Vec3CLI>(0);
        return gcnew array<Vec3CLI>{
            Vec3CLI{
                (Math::Max(a.Min.X, b.Min.X) + Math::Min(a.Max.X, b.Max.X)) * 0.5f,
                (Math::Max(a.Min.Y, b.Min.Y) + Math::Min(a.Max.Y, b.Max.Y)) * 0.5f,
                (Math::Max(a.Min.Z, b.Min.Z) + Math::Min(a.Max.Z, b.Max.Z)) * 0.5f
            }
        };
    }

    array<AcDbEntityCLI^>^ AcDbEntityCLI::Explode()
    {
        return gcnew array<AcDbEntityCLI^>{ this };
    }

    array<float>^ AcDbEntityCLI::GetBoundsMinMax()
    {
        CadMeshCLI^ mesh = ToMesh();
        if (mesh == nullptr) return gcnew array<float>(6);
        AabbCLI b = mesh->Bounds;
        return gcnew array<float>(6) { b.Min.X, b.Min.Y, b.Min.Z, b.Max.X, b.Max.Y, b.Max.Z };
    }

    System::UInt32 AcDbEntityCLI::SetAttributes(AcGiSubEntityTraitsCLI^ traits)
    {
        if (traits != nullptr)
        {
            traits->Layer = Layer;
            traits->Color = ColorIndex;
            traits->Linetype = Linetype;
            traits->LineWeight = LineWeight;
        }
        return 0;
    }

    bool AcDbEntityCLI::WorldDraw(AcGiWorldDrawCLI^ worldDraw)
    {
        if (worldDraw == nullptr || IsErased) return false;
        SetAttributes(worldDraw->SubEntityTraits);
        CadMeshCLI^ mesh = ToMesh();
        if (mesh != nullptr)
        {
            worldDraw->Geometry->AppendCadMesh(mesh);
        }
        return true;
    }

    CadMeshCLI^ AcDbMeshHelperCLI::MakeWireMesh(array<float>^ verts, array<int>^ edges)
    {
        auto m = gcnew CadMeshCLI();
        m->Vertices = verts != nullptr ? verts : gcnew array<float>(0);
        m->Normals = gcnew array<float>(m->Vertices->Length);
        m->Triangles = gcnew array<int>(0);
        m->Edges = edges != nullptr ? edges : gcnew array<int>(0);

        AabbCLI b{};
        if (m->Vertices->Length >= 3)
        {
            float minx = m->Vertices[0], miny = m->Vertices[1], minz = m->Vertices[2];
            float maxx = minx, maxy = miny, maxz = minz;
            for (int i = 0; i + 2 < m->Vertices->Length; i += 3)
            {
                minx = Math::Min(minx, m->Vertices[i]);
                miny = Math::Min(miny, m->Vertices[i + 1]);
                minz = Math::Min(minz, m->Vertices[i + 2]);
                maxx = Math::Max(maxx, m->Vertices[i]);
                maxy = Math::Max(maxy, m->Vertices[i + 1]);
                maxz = Math::Max(maxz, m->Vertices[i + 2]);
            }
            b.Min = Vec3CLI{ minx, miny, minz };
            b.Max = Vec3CLI{ maxx, maxy, maxz };
            b.Center = Vec3CLI{ (minx + maxx) * 0.5f, (miny + maxy) * 0.5f, (minz + maxz) * 0.5f };
            b.Size = Vec3CLI{ maxx - minx, maxy - miny, maxz - minz };
            b.Radius = MathF::Sqrt(b.Size.X * b.Size.X + b.Size.Y * b.Size.Y + b.Size.Z * b.Size.Z) * 0.5f;
        }
        m->Bounds = b;
        return m;
    }

    CadMeshCLI^ AcDbMeshHelperCLI::BuildRectMesh(Vec3CLI center, double width, double height)
    {
        auto wd = gcnew AcGiWorldDrawCLI();
        float hw = static_cast<float>(width * 0.5);
        float hh = static_cast<float>(height * 0.5);
        auto pts = gcnew array<Vec3CLI>(5);
        pts[0] = Vec3CLI{ center.X - hw, center.Y - hh, center.Z };
        pts[1] = Vec3CLI{ center.X + hw, center.Y - hh, center.Z };
        pts[2] = Vec3CLI{ center.X + hw, center.Y + hh, center.Z };
        pts[3] = Vec3CLI{ center.X - hw, center.Y + hh, center.Z };
        pts[4] = pts[0];
        wd->Geometry->Polyline(pts, Vec3CLI{ 0, 0, 1 }, IntPtr::Zero);
        return wd->BuildCompositeMesh();
    }

} // namespace NativeCLI
} // namespace MyCAD
