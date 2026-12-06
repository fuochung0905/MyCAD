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

    /// <summary>
    /// Managed C++/CLI wrapper for native C++ OpenGL GSView (HWND viewport).
    /// </summary>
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
        void Render();
    };

} // namespace NativeCLI
} // namespace MyCAD
