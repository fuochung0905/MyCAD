#pragma once

#include "CadCoreCLI.h"

namespace MyCAD {
namespace NativeCLI {

    ref class AcGiWorldDrawCLI;
    ref class AcGiViewportDrawCLI;
    interface class AcGiDrawableCLI;

    public enum class AcGiRegenTypeCLI
    {
        StandardDisplay = 0,
        HideOrShadeCommand = 1,
        RenderCommand = 2,
        ForExplode = 3,
        SaveWorldDrawForProxy = 4
    };

    public enum class AcGiFillTypeCLI
    {
        FillAlways = 1,
        FillNever = 2
    };

    public enum class AcGiDrawableTypeCLI
    {
        Geometry = 0,
        DistantLight = 1,
        PointLight = 2,
        SpotLight = 3,
        AmbientLight = 4,
        SolidBackground = 5,
        GradientBackground = 6,
        Viewport = 11
    };

    public enum class AcGiVisualStyleTypeCLI
    {
        Wireframe2D = 0,
        Wireframe3D = 1,
        Hidden = 2,
        Conceptual = 3,
        Shaded = 4,
        ShadedWithEdges = 5,
        ShadesOfGray = 6,
        Sketchy = 7,
        XRay = 8,
        Realistic = 9
    };

    /// <summary>
    /// AcGiVisualStyle: Manages visual style settings for viewport display.
    /// </summary>
    public ref class AcGiVisualStyleCLI
    {
    public:
        property AcGiVisualStyleTypeCLI Type;
        property System::String^ Name;
        property bool DisplayEdges;
        property bool DisplaySilhouettes;
        property bool FaceLighting;
        property double Opacity;
        property double EdgeJitter;

        AcGiVisualStyleCLI();
        AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI styleType);

        void Configure(AcGiVisualStyleTypeCLI styleType);
        GsVisualStyle ToGsVisualStyle();
        static AcGiVisualStyleCLI^ FromGsVisualStyle(GsVisualStyle style);
    };

    /// <summary>
    /// AcGiSubEntityTraits: Graphic attributes (color, layer, linetype, lineweight, fill, selection marker) for sub-entities.
    /// </summary>
    public ref class AcGiSubEntityTraitsCLI
    {
    public:
        property int Color;
        property System::UInt32 TrueColor;
        property System::String^ Layer;
        property System::String^ Linetype;
        property int LineWeight;
        property AcGiFillTypeCLI FillType;
        property System::IntPtr SelectionMarker;
        property double Transparency;
        property AcGiVisualStyleCLI^ VisualStyle;

        AcGiSubEntityTraitsCLI();
        void Reset();
    };

    /// <summary>
    /// AcGiContext: Provides drawing context (database, plot state, view direction, true-color support).
    /// </summary>
    public ref class AcGiContextCLI
    {
    public:
        property System::Object^ Database;
        property bool IsGsView;
        property bool IsPlotGeneration;
        property bool IsBoundaryClipping;
        property bool SupportsTrueColor;
        property Vec3CLI ViewDirection;
        property int EffectiveColor;

        AcGiContextCLI();
        AcGiContextCLI(System::Object^ database);
    };

    /// <summary>
    /// AcGiGeometry: Base interface for geometry generation in World or Viewport space.
    /// </summary>
    public ref class AcGiGeometryCLI abstract
    {
    protected:
        System::Collections::Generic::Stack<array<double>^>^ _transformStack;
        array<double>^ _currentTransform;

        static array<double>^ CreateIdentityMatrix();
        static array<double>^ MultiplyMatrix4x4(array<double>^ a, array<double>^ b);
        Vec3CLI TransformPoint(Vec3CLI p);

    public:
        AcGiGeometryCLI();

        property array<double>^ ModelToWorldTransform { array<double>^ get(); }

        virtual bool PushModelTransform(array<double>^ matrix4x4);
        virtual bool PopModelTransform();

        virtual bool Circle(Vec3CLI center, double radius, Vec3CLI normal) = 0;
        virtual bool CircularArc(Vec3CLI center, double radius, Vec3CLI normal, Vec3CLI startVector, double sweepAngle) = 0;
        virtual bool Polyline(array<Vec3CLI>^ points, Vec3CLI normal, System::IntPtr subEntityMarker) = 0;
        virtual bool Polygon(array<Vec3CLI>^ points) = 0;
        virtual bool Mesh(int rows, int cols, array<Vec3CLI>^ vertexList, array<int>^ faceList) = 0;
        virtual bool Shell(array<Vec3CLI>^ vertexList, array<int>^ faceList) = 0;
        virtual bool Text(Vec3CLI position, Vec3CLI normal, Vec3CLI direction, double height, double width, double oblique, System::String^ message) = 0;
        virtual bool Xline(Vec3CLI firstPoint, Vec3CLI secondPoint) = 0;
        virtual bool Ray(Vec3CLI basePoint, Vec3CLI point) = 0;
        virtual bool Draw(AcGiDrawableCLI^ drawable) = 0;
    };

    /// <summary>
    /// AcGiWorldGeometry: Generates tessellated World Space geometry (vertices, normals, triangles, edges).
    /// </summary>
    public ref class AcGiWorldGeometryCLI : public AcGiGeometryCLI
    {
    private:
        System::Collections::Generic::List<float>^ _vertices;
        System::Collections::Generic::List<float>^ _normals;
        System::Collections::Generic::List<int>^ _triangles;
        System::Collections::Generic::List<int>^ _edges;
        bool _hasExplicitExtents;
        AabbCLI _explicitExtents;

        int AddVertex(Vec3CLI p, Vec3CLI n);
        void AddEdgeSegment(Vec3CLI a, Vec3CLI b);
        void AppendMesh(CadMeshCLI^ mesh);

    public:
        AcGiWorldGeometryCLI();

        void Clear();
        void SetExtents(array<Vec3CLI>^ newExtents);
        void AppendCadMesh(CadMeshCLI^ mesh);
        CadMeshCLI^ ToCadMesh();

        virtual bool Circle(Vec3CLI center, double radius, Vec3CLI normal) override;
        virtual bool CircularArc(Vec3CLI center, double radius, Vec3CLI normal, Vec3CLI startVector, double sweepAngle) override;
        virtual bool Polyline(array<Vec3CLI>^ points, Vec3CLI normal, System::IntPtr subEntityMarker) override;
        virtual bool Polygon(array<Vec3CLI>^ points) override;
        virtual bool Mesh(int rows, int cols, array<Vec3CLI>^ vertexList, array<int>^ faceList) override;
        virtual bool Shell(array<Vec3CLI>^ vertexList, array<int>^ faceList) override;
        virtual bool Text(Vec3CLI position, Vec3CLI normal, Vec3CLI direction, double height, double width, double oblique, System::String^ message) override;
        virtual bool Xline(Vec3CLI firstPoint, Vec3CLI secondPoint) override;
        virtual bool Ray(Vec3CLI basePoint, Vec3CLI point) override;
        virtual bool Draw(AcGiDrawableCLI^ drawable) override;
    };

    /// <summary>
    /// AcGiViewportGeometry: Generates view-dependent geometry in World, Eye, or Device coordinates.
    /// </summary>
    public ref class AcGiViewportGeometryCLI : public AcGiWorldGeometryCLI
    {
    private:
        System::Collections::Generic::List<array<Vec3CLI>^>^ _eyePolylines;
        System::Collections::Generic::List<array<Vec3CLI>^>^ _dcPolylines;

    public:
        AcGiViewportGeometryCLI();

        property int EyePolylineCount { int get(); }
        property int DcPolylineCount { int get(); }

        bool PolylineEye(array<Vec3CLI>^ points);
        bool PolygonEye(array<Vec3CLI>^ points);
        bool PolylineDc(array<Vec3CLI>^ points);
        bool PolygonDc(array<Vec3CLI>^ points);
        bool RasterImageDc(Vec3CLI origin, Vec3CLI uVector, Vec3CLI vVector, int width, int height);
    };

    /// <summary>
    /// AcGiCommonDraw: Common base interface for WorldDraw and ViewportDraw.
    /// </summary>
    public ref class AcGiCommonDrawCLI abstract
    {
    public:
        property AcGiRegenTypeCLI RegenType;
        property bool IsDragging;
        property int NumberOfIsolines;
        property AcGiSubEntityTraitsCLI^ SubEntityTraits;
        property AcGiContextCLI^ Context;
        property AcGiGeometryCLI^ RawGeometry { virtual AcGiGeometryCLI^ get() = 0; }

        AcGiCommonDrawCLI();
        virtual double Deviation(int deviationType, Vec3CLI pointOnCurve);
    };

    /// <summary>
    /// AcGiWorldDraw: Draws view-independent geometry in World Space.
    /// </summary>
    public ref class AcGiWorldDrawCLI : public AcGiCommonDrawCLI
    {
    private:
        AcGiWorldGeometryCLI^ _geometry;

    public:
        AcGiWorldDrawCLI();
        AcGiWorldDrawCLI(AcGiContextCLI^ context);

        property AcGiWorldGeometryCLI^ Geometry { AcGiWorldGeometryCLI^ get(); }
        virtual property AcGiGeometryCLI^ RawGeometry { AcGiGeometryCLI^ get() override; }

        CadMeshCLI^ BuildCompositeMesh();
        void Reset();
    };

    /// <summary>
    /// AcGiViewportDraw: Draws view-dependent geometry for a specific viewport.
    /// </summary>
    public ref class AcGiViewportDrawCLI : public AcGiCommonDrawCLI
    {
    private:
        AcGiViewportGeometryCLI^ _geometry;

    public:
        property int ViewportId;
        property Vec3CLI ViewDirection;
        property AabbCLI ViewportBounds;

        AcGiViewportDrawCLI();
        AcGiViewportDrawCLI(int viewportId, Vec3CLI viewDirection, AcGiContextCLI^ context);

        property AcGiViewportGeometryCLI^ Geometry { AcGiViewportGeometryCLI^ get(); }
        virtual property AcGiGeometryCLI^ RawGeometry { AcGiGeometryCLI^ get() override; }

        void Reset();
    };

    /// <summary>
    /// AcGiDrawable: Base interface for any object that can be drawn by the Graphics Interface.
    /// </summary>
    public interface class AcGiDrawableCLI
    {
        bool GetIsPersistent();
        System::Int64 GetId();
        AcGiDrawableTypeCLI GetDrawableType();
        array<float>^ GetBoundsMinMax();
        System::Object^ GetGsNode();
        void SetGsNode(System::Object^ value);

        System::UInt32 SetAttributes(AcGiSubEntityTraitsCLI^ traits);
        bool WorldDraw(AcGiWorldDrawCLI^ worldDraw);
        void ViewportDraw(AcGiViewportDrawCLI^ viewportDraw);
    };

} // namespace NativeCLI
} // namespace MyCAD
