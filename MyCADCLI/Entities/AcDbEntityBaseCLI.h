#pragma once

#include "../CadCoreCLI.h"
#include "../AcGiGraphicsInterfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public enum class AcDbEntityKindCLI
    {
        Unknown = 0,
        Line,
        Circle,
        Arc,
        Polyline,
        Polyline3d,
        Spline,
        Ellipse,
        Text,
        MText,
        BlockReference,
        Solid3d,
        Dimension,
        Table,
        Point,
        Ray,
        Xline,
        Solid2d,
        Trace,
        Face3d,
        Shape,
        Polyline2d,
        Helix,
        Body,
        Region,
        Surface,
        SubDMesh,
        PolygonMesh,
        PolyFaceMesh,
        AttributeDefinition,
        Attribute,
        Leader,
        MLeader,
        Tolerance,
        MInsertBlock,
        Hatch,
        Mline,
        Wipeout,
        RasterImage,
        UnderlayReference,
        Ole2Frame,
        PointCloud,
        Viewport,
        ViewBorder,
        Section,
        SectionSymbol,
        Camera,
        Light,
        GeoPositionMarker,
        DetailSymbol,
        ProxyEntity
    };

    public value struct PolylineVertexCLI
    {
        double X;
        double Y;
        double Bulge;
    };

    public ref class AcDbObjectCLI abstract : public AcGiDrawableCLI
    {
    public:
        property System::Int64 Handle;
        property System::Int64 ObjectId;
        property System::Int64 OwnerId;
        property bool IsErased;
        property bool IsReadEnabled;
        property bool IsWriteEnabled;
        property bool IsNotifyEnabled;
        property bool IsNewObject;
        property System::Collections::Generic::List<System::Int64>^ PersistentReactorIds;
        property System::Collections::Generic::Dictionary<System::String^, System::String^>^ ExtensionData;
        property System::Collections::Generic::Dictionary<System::String^, System::String^>^ XDataTags;
        property System::Collections::Generic::Dictionary<System::String^, System::Int64>^ ExtensionDictionary;
        property System::Object^ GsNode;

        property bool IsPersistent { bool get() { return GetIsPersistent(); } }
        property System::Int64 Id { System::Int64 get() { return GetId(); } }
        property AcGiDrawableTypeCLI DrawableType { AcGiDrawableTypeCLI get() { return GetDrawableType(); } }
        property AabbCLI Bounds { AabbCLI get(); }

        virtual bool GetIsPersistent() { return Handle > 0; }
        virtual System::Int64 GetId() { return Handle; }
        virtual AcGiDrawableTypeCLI GetDrawableType() { return AcGiDrawableTypeCLI::Geometry; }
        virtual array<float>^ GetBoundsMinMax();
        virtual System::Object^ GetGsNode() { return GsNode; }
        virtual void SetGsNode(System::Object^ value) { GsNode = value; }

        bool UpgradeOpen();
        bool DowngradeOpen();
        void Erase(bool eraseIt);
        virtual void Close();
        virtual void Goodbye();
        virtual bool Audit();
        void CreateExtensionDictionary();
        void ReleaseExtensionDictionary();
        void AddPersistentReactor(System::Int64 reactorId);
        void RemovePersistentReactor(System::Int64 reactorId);

        virtual System::UInt32 SetAttributes(AcGiSubEntityTraitsCLI^ traits);
        virtual bool WorldDraw(AcGiWorldDrawCLI^ worldDraw);
        virtual void ViewportDraw(AcGiViewportDrawCLI^ viewportDraw);

    protected:
        AcDbObjectCLI();
    };

    public ref class AcDbEntityCLI abstract : public AcDbObjectCLI
    {
    public:
        property System::String^ Layer;
        property int ColorIndex;
        property System::String^ Linetype;
        property double LinetypeScale;
        property int LineWeight;
        property double Transparency;
        property bool Visible;
        property bool IsHighlighted;
        property System::String^ MaterialId;
        property AcDbEntityKindCLI Kind { virtual AcDbEntityKindCLI get() = 0; }

        virtual CadMeshCLI^ ToMesh() = 0;
        virtual array<float>^ GetBoundsMinMax() override;
        virtual System::UInt32 SetAttributes(AcGiSubEntityTraitsCLI^ traits) override;
        virtual bool WorldDraw(AcGiWorldDrawCLI^ worldDraw) override;

        AabbCLI GetGeomExtents();
        void Highlight();
        void Unhighlight();
        virtual void TransformBy(array<double>^ matrix4x4);
        virtual array<Vec3CLI>^ GetGripPoints();
        virtual void MoveGripPointsAt(array<int>^ indices, Vec3CLI offset);
        virtual array<Vec3CLI>^ GetOsnapPoints();
        virtual array<Vec3CLI>^ IntersectWith(AcDbEntityCLI^ other);
        virtual array<AcDbEntityCLI^>^ Explode();

    protected:
        AcDbEntityCLI();
    };

    ref class AcDbMeshHelperCLI abstract sealed
    {
    internal:
        static CadMeshCLI^ MakeWireMesh(array<float>^ verts, array<int>^ edges);
        static CadMeshCLI^ BuildRectMesh(Vec3CLI center, double width, double height);
    };

} // namespace NativeCLI
} // namespace MyCAD
