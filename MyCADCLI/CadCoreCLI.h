#pragma once

namespace MyCAD {
namespace NativeCLI {

    public value struct Vec3CLI
    {
        float X;
        float Y;
        float Z;
    };

    public value struct AabbCLI
    {
        Vec3CLI Min;
        Vec3CLI Max;
        Vec3CLI Center;
        Vec3CLI Size;
        float Radius;
    };

    public ref class CadMeshCLI sealed
    {
    public:
        property array<float>^ Vertices;   // flat [x0,y0,z0, ...]
        property array<float>^ Normals;    // flat [nx0,ny0,nz0, ...]
        property array<int>^ Triangles;    // flat [i0,i1,i2, ...]
        property array<int>^ Edges;        // flat [v0,v1, ...]
        property bool IsAnnotation;       // unlit fill in all visual styles
        property AabbCLI Bounds;
    };

    public value struct HitResultCLI
    {
        bool Hit;
        float T;
        int FaceIndex;
        Vec3CLI HitPoint;
        Vec3CLI Normal;
    };

    /// <summary>
    /// Managed C++/CLI wrapper around native cad_core.dll (modeled on SampleConvertARX InitCLI).
    /// </summary>
    public ref class CadCoreCLI abstract sealed
    {
    public:
        static System::String^ GetVersion();

        static CadMeshCLI^ GenerateBox(float dx, float dy, float dz);
        static CadMeshCLI^ GenerateCylinder(float radius, float height, int segments);
        static CadMeshCLI^ GenerateSphere(float radius, int rings, int sectors);
        static CadMeshCLI^ ClusterMeshLOD(CadMeshCLI^ mesh, float gridSize);

        static HitResultCLI RaycastMesh(
            Vec3CLI rayOrigin,
            Vec3CLI rayDirection,
            Vec3CLI objectPosition,
            array<float>^ vertices,
            array<int>^ triangles,
            AabbCLI bounds);

        /// <summary>
        /// High-speed native C++ 2D isometric wireframe rasterizer into a BGRA32 bitmap buffer.
        /// Eliminates per-frame vector redraw lag on large models (100k+ edges).
        /// </summary>
        static array<System::Byte>^ RenderIsometricPreviewBgra(
            int width,
            int height,
            array<float>^ worldEdgePoints, // flat [x0,y0,z0, x1,y1,z1, ...] (6 floats per edge)
            System::UInt32 bgColorBgra,
            System::UInt32 lineColorBgra,
            int maxEdgesLod);
    };

    public enum class GsSelectTool
    {
        Auto = 0,
        Window = 1,
        Crossing = 2,
        WPoly = 3,
        CPoly = 4,
        Fence = 5,
        Lasso = 6,
        Orbit = 7
    };

    public enum class GsViewPreset
    {
        Isometric = 0,
        Top = 1,
        Front = 2,
        Right = 3,
        Back = 4,
        Left = 5,
        Bottom = 6
    };

    public enum class GsVisualStyle
    {
        Wireframe2D = 0,
        Wireframe = 1,
        Hidden = 2,
        Conceptual = 3,
        Shaded = 4,
        ShadedWithEdges = 5,
        ShadesOfGray = 6,
        Sketchy = 7,
        XRay = 8,
        Realistic = 9
    };

    public enum class GsModelRenderType
    {
        UserBackground1 = -3,    
        UserBackground2 = -2,    
        UserBackground = -1,      
        Main = 0,                 
        Sprite = 1,               
        Direct = 2,               
        Highlight = 3,           
        HighlightSelection = 4,   
        DirectTopmost = 5,       
        Contrast = 6,            
        UserForeground1 = 7,     
        UserForeground2 = 8,     
        UserForeground3 = 9       
    };

    public enum class GsSelectionMode
    {
        Window = 0,              
        Crossing = 1,             
        Fence = 2,               
        WPoly = 3,                
        CPoly = 4,                
        Point = 16,              
        PointLast = 17,           
        Auto = 32                
    };

    public enum class GsRenderMode
    {
        Optimized2D = 0,
        Wireframe = 1,
        HiddenLine = 2,
        FlatShaded = 3,
        GouraudShaded = 4,
        FlatShadedWithWireframe = 5,
        GouraudShadedWithWireframe = 6,
        None = 7                  
    };

    public enum class GsMatrixType
    {
        Viewing = 0,          // World -> Eye
        Projection = 1,       // Eye -> NDC
        Screen = 2,           // NDC -> pixel
        WorldToDevice = 3     // World -> pixel
    };

    public ref class GsModelCLI sealed
    {
    private:
        void* _model;
        bool _disposed;

    internal:
        void* NativeHandle() { return _model; }

    public:
        GsModelCLI(GsModelRenderType renderType);
        ~GsModelCLI();
        !GsModelCLI();

        property int Count { int get(); }
        property GsModelRenderType RenderType { GsModelRenderType get(); void set(GsModelRenderType value); }
        property bool Selectable { bool get(); void set(bool value); }                       // setSelectable
        property GsRenderMode RenderModeOverride { GsRenderMode get(); void set(GsRenderMode value); }
        void SetViewExtentsCalculation(bool enable);                                          // setEnableViewExtentsCalculation
        void SetNodeColor(int index, System::UInt32 rgb, bool useColor);

        int AddMesh(CadMeshCLI^ mesh, float ox, float oy, float oz);                  // onAdded -> index
        array<int>^ AddMeshesBatch(array<CadMeshCLI^>^ meshes);                      // parallel BuildNode batch
        array<int>^ AddMeshesBatch(array<CadMeshCLI^>^ meshes, array<System::UInt32>^ rgbColors);
        int LoadAssimpFile(System::String^ filePath);                               // 40+ 3D formats via Assimp
        bool UpdateMesh(int index, CadMeshCLI^ mesh, float ox, float oy, float oz);   // onModified
        bool Erase(int index);                                                        // onErased
        void Clear();
        void Highlight(int index, bool on);
        void Hide(int index, bool hide);
        int ApplyHiddenMask(array<System::Byte>^ mask);
        void Invalidate();
        bool GetExtents(
            [System::Runtime::InteropServices::Out] Vec3CLI% minPoint,
            [System::Runtime::InteropServices::Out] Vec3CLI% maxPoint);
    };
    public ref class GsViewCLI sealed
    {
    private:
        void* _ctx;
        bool _disposed;

    public:
        GsViewCLI(System::IntPtr parentHwnd, int width, int height);
        ~GsViewCLI();
        !GsViewCLI();

        property System::IntPtr Hwnd { System::IntPtr get(); }
        void Resize(int width, int height);
        void Clear();
        void SetMesh(CadMeshCLI^ mesh);
        void AddMesh(CadMeshCLI^ mesh, float ox, float oy, float oz);
        void SetMeshRaw(array<float>^ vertices, array<float>^ normals, array<int>^ triangles, array<int>^ edges);
        void SetVisualStyle(GsVisualStyle style);
        void SetSelectionMode(bool enabled);
        void SetPickMode(bool enabled);
        bool PopPendingPick([System::Runtime::InteropServices::Out] Vec3CLI% point);
        void SetJigRubberBand(bool active, Vec3CLI basePoint, bool ortho, System::UInt32 rgb);
        void SetJigSegments(array<Vec3CLI>^ pts, System::UInt32 rgb);
        void ClearJig();
        int GetSelectedIndex();
        void SetSelectedIndex(int index);
        int PickAt(int screenX, int screenY);
        void SetAutoLod(bool enabled);
        void SetLodDebugColors(bool enabled);
        void GetLodStats(
            [System::Runtime::InteropServices::Out] int% lod0,
            [System::Runtime::InteropServices::Out] int% lod1,
            [System::Runtime::InteropServices::Out] int% lod2,
            [System::Runtime::InteropServices::Out] int% lod3);
        void GetCursorInfo(
            [System::Runtime::InteropServices::Out] int% screenX,
            [System::Runtime::InteropServices::Out] int% screenY,
            [System::Runtime::InteropServices::Out] float% worldX,
            [System::Runtime::InteropServices::Out] float% worldY,
            [System::Runtime::InteropServices::Out] float% worldZ,
            [System::Runtime::InteropServices::Out] int% snapType,
            [System::Runtime::InteropServices::Out] float% snapX,
            [System::Runtime::InteropServices::Out] float% snapY,
            [System::Runtime::InteropServices::Out] float% snapZ);
        void SetCamera(float yawDeg, float pitchDeg);
        void GetCamera([System::Runtime::InteropServices::Out] float% yawDeg, [System::Runtime::InteropServices::Out] float% pitchDeg);
        void SetViewPreset(GsViewPreset preset);
        void ZoomExtents();
        bool GetExtents(
            [System::Runtime::InteropServices::Out] Vec3CLI% minPoint,
            [System::Runtime::InteropServices::Out] Vec3CLI% maxPoint);
        void Render();

        void Invalidate();
        property System::UInt32 BackgroundColor { System::UInt32 get(); void set(System::UInt32 rgb); }
        void SetGridVisible(bool visible);

        void SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, float fieldWidth, float fieldHeight, bool perspective);
        void GetView(
            [System::Runtime::InteropServices::Out] Vec3CLI% position,
            [System::Runtime::InteropServices::Out] Vec3CLI% target,
            [System::Runtime::InteropServices::Out] Vec3CLI% upVector,
            [System::Runtime::InteropServices::Out] float% fieldWidth,
            [System::Runtime::InteropServices::Out] float% fieldHeight,
            [System::Runtime::InteropServices::Out] bool% perspective);
        property bool IsPerspective { bool get(); void set(bool value); }
        void Zoom(float factor);
        void ZoomAt(int screenX, int screenY, float factor);
        void ZoomWindow(int x0, int y0, int x1, int y1);
        void PanPixels(int dx, int dy);
        void Dolly(float eyeDx, float eyeDy, float eyeDz);
        void Orbit(float yawDeltaDeg, float pitchDeltaDeg);
        void Roll(float angleDeg);

        property GsRenderMode RenderMode { GsRenderMode get(); void set(GsRenderMode value); }
        property float LensLength { float get(); void set(float value); }       // mm, mac dinh 50
        property float FocalLength { float get(); }
        void SetFrontClip(bool enable, float distance);
        void SetBackClip(bool enable, float distance);
        void OrbitCamera(float xOrbitRad, float yOrbitRad);                     // OdGsView::orbit
        void PanCamera(float xPanRad, float yPanRad);                           // OdGsView::pan
        void ZoomExtents(Vec3CLI minPoint, Vec3CLI maxPoint);                   // zoomExtents(min,max)
        void ZoomWindowNdc(float lowerLeftX, float lowerLeftY, float upperRightX, float upperRightY);
        bool PointInView(Vec3CLI point);
        bool ExtentsInView(Vec3CLI minPoint, Vec3CLI maxPoint);
        float GetNumPixelsInUnitSquare(Vec3CLI point);

        array<float>^ GetMatrix(GsMatrixType type);        // column-major 16 phan tu
        bool WorldToScreen(Vec3CLI world,
            [System::Runtime::InteropServices::Out] float% screenX,
            [System::Runtime::InteropServices::Out] float% screenY);
        void ScreenToWorldRay(int screenX, int screenY,
            [System::Runtime::InteropServices::Out] Vec3CLI% origin,
            [System::Runtime::InteropServices::Out] Vec3CLI% direction);

        int Select(int x0, int y0, int x1, int y1, GsSelectionMode mode, bool append);
        int SelectPoints(array<int>^ xy, GsSelectionMode mode, bool append);   
        property int SelectedCount { int get(); }
        array<int>^ GetSelectedIndices();
        void ClearSelection();
        void SetSelectTool(GsSelectTool tool);
        GsSelectTool GetSelectTool();
        int SelectAll();

        void AttachModel(GsModelCLI^ model);     
        void AddModel(GsModelCLI^ model);        
        void EraseModel(GsModelCLI^ model);
    };

} 
} 
