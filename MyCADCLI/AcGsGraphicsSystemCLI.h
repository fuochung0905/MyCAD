#pragma once

#include "CadCoreCLI.h"
#include "AcGiGraphicsInterfaceCLI.h"

namespace MyCAD {
namespace NativeCLI {

    ref class AcGsModelCLI;
    ref class AcGsViewCLI;
    ref class AcGsDeviceCLI;
    ref class AcGsNodeCLI;
    ref class AcGsModelReactorCLI;

    public enum class AcGsRenderTypeCLI
    {
        Main = 0,
        Sprite = 1,
        Direct = 2,
        Highlight = 3,
        HighlightSelection = 4
    };

    /// <summary>
    /// AcGsDrawable: Graphics System drawable abstraction wrapping or extending AcGiDrawable.
    /// </summary>
    public ref class AcGsDrawableCLI : public AcGiDrawableCLI
    {
    private:
        AcGiDrawableCLI^ _inner;

    public:
        AcGsDrawableCLI();
        AcGsDrawableCLI(AcGiDrawableCLI^ inner);

        property AcGiDrawableCLI^ InnerDrawable { AcGiDrawableCLI^ get(); }

        property bool IsPersistent { bool get() { return GetIsPersistent(); } }
        property System::Int64 Id { System::Int64 get() { return GetId(); } }
        property AcGiDrawableTypeCLI DrawableType { AcGiDrawableTypeCLI get() { return GetDrawableType(); } }
        property AabbCLI Bounds { AabbCLI get(); }
        property System::Object^ GsNode;
        property AcGsNodeCLI^ Node { AcGsNodeCLI^ get(); }

        virtual bool GetIsPersistent();
        virtual System::Int64 GetId();
        virtual AcGiDrawableTypeCLI GetDrawableType();
        virtual array<float>^ GetBoundsMinMax();
        virtual System::Object^ GetGsNode() { return GsNode; }
        virtual void SetGsNode(System::Object^ value) { GsNode = value; }

        virtual System::UInt32 SetAttributes(AcGiSubEntityTraitsCLI^ traits);
        virtual bool WorldDraw(AcGiWorldDrawCLI^ worldDraw);
        virtual void ViewportDraw(AcGiViewportDrawCLI^ viewportDraw);
    };

    /// <summary>
    /// AcGsNode: Represents a node in the Graphics System scene graph, caching world bounds and tessellated mesh.
    /// </summary>
    public ref class AcGsNodeCLI
    {
    public:
        property AcGiDrawableCLI^ Drawable;
        property AcGsModelCLI^ Model;
        property CadMeshCLI^ CachedMesh;
        property AabbCLI WorldBounds;
        property bool IsDirty;

        AcGsNodeCLI(AcGiDrawableCLI^ drawable, AcGsModelCLI^ model);

        void Invalidate();
        bool Update(AcGiWorldDrawCLI^ worldDraw);
    };

    /// <summary>
    /// AcGsModelReactor: Observes additions, modifications, erasures, and destruction on an AcGsModel.
    /// </summary>
    public ref class AcGsModelReactorCLI
    {
    public:
        virtual bool OnAdded(AcGsModelCLI^ model, AcGiDrawableCLI^ added, AcGiDrawableCLI^ parent);
        virtual bool OnModified(AcGsModelCLI^ model, AcGiDrawableCLI^ modified, AcGiDrawableCLI^ parent);
        virtual bool OnErased(AcGsModelCLI^ model, AcGiDrawableCLI^ erased, AcGiDrawableCLI^ parent);
        virtual void OnDestroyed(AcGsModelCLI^ model);
    };

    /// <summary>
    /// AcGsModel: Manages a collection of graphics nodes, model transform, scene extents, and reactors.
    /// </summary>
    public ref class AcGsModelCLI
    {
    private:
        System::Collections::Generic::List<AcGsNodeCLI^>^ _nodes;
        System::Collections::Generic::List<AcGsModelReactorCLI^>^ _reactors;
        array<double>^ _transform;
        bool _extentsValid;
        AabbCLI _extents;

    public:
        property AcGsRenderTypeCLI RenderType;
        property bool IsTransformIdentity { bool get(); }
        property array<double>^ Transform { array<double>^ get(); void set(array<double>^ value); }
        property System::Collections::Generic::IReadOnlyList<AcGsNodeCLI^>^ Nodes { System::Collections::Generic::IReadOnlyList<AcGsNodeCLI^>^ get(); }
        property int NodeCount { int get(); }

        AcGsModelCLI();
        AcGsModelCLI(AcGsRenderTypeCLI renderType);
        ~AcGsModelCLI();

        bool Add(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent);
        bool Erase(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent);
        bool OnModified(AcGiDrawableCLI^ drawable, AcGiDrawableCLI^ parent);
        void EraseAll();

        void Invalidate();
        AabbCLI GetExtents(AcGiWorldDrawCLI^ worldDraw);

        void AddModelReactor(AcGsModelReactorCLI^ reactor);
        void RemoveModelReactor(AcGsModelReactorCLI^ reactor);
    };

    /// <summary>
    /// AcGsViewTransform: Computes viewing, projection, screen matrices and World <-> Screen coordinate transforms.
    /// </summary>
    public ref class AcGsViewTransformCLI
    {
    public:
        property Vec3CLI Position;
        property Vec3CLI Target;
        property Vec3CLI UpVector;
        property double FieldWidth;
        property double FieldHeight;
        property double FrontClip;
        property double BackClip;
        property bool IsPerspective;
        property int ViewportWidth;
        property int ViewportHeight;

        AcGsViewTransformCLI();

        void SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, double fieldWidth, double fieldHeight, bool perspective);
        void SetViewportSize(int width, int height);
        void SetViewPreset(GsViewPreset preset);
        void Orbit(double yawDeltaDeg, double pitchDeltaDeg);
        void Pan(double worldDx, double worldDy);
        void Zoom(double factor);

        array<double>^ GetViewingMatrix();
        array<double>^ GetProjectionMatrix();
        array<double>^ GetScreenMatrix();
        array<double>^ GetWorldToDeviceMatrix();

        Vec3CLI WorldToScreen(Vec3CLI worldPoint);
        void ScreenToWorldRay(
            int screenX,
            int screenY,
            [System::Runtime::InteropServices::Out] Vec3CLI% outOrigin,
            [System::Runtime::InteropServices::Out] Vec3CLI% outDirection);
    };

    /// <summary>
    /// AcGsView: Manages camera, visual style, attached models, cached extents, and native GsView rendering.
    /// </summary>
    public ref class AcGsViewCLI sealed
    {
    private:
        GsViewCLI^ _nativeView;
        AcGsDeviceCLI^ _device;
        AcGsViewTransformCLI^ _transform;
        AcGiVisualStyleCLI^ _visualStyle;
        System::Collections::Generic::List<AcGsModelCLI^>^ _models;
        System::Collections::Generic::Dictionary<AcGiDrawableCLI^, AcGsModelCLI^>^ _drawableModels;
        bool _extentsValid;
        AabbCLI _cachedExtents;
        bool _isInvalid;

        void SyncCameraToNative();

    public:
        AcGsViewCLI(AcGsDeviceCLI^ device, GsViewCLI^ nativeView);
        ~AcGsViewCLI();

        property GsViewCLI^ NativeView { GsViewCLI^ get(); }
        property AcGsDeviceCLI^ Device { AcGsDeviceCLI^ get(); }
        property AcGsViewTransformCLI^ ViewTransform { AcGsViewTransformCLI^ get(); }
        property AcGiVisualStyleCLI^ VisualStyle { AcGiVisualStyleCLI^ get(); void set(AcGiVisualStyleCLI^ value); }
        property bool IsInvalid { bool get(); }
        property bool HasValidExtents { bool get(); }

        void SetView(Vec3CLI position, Vec3CLI target, Vec3CLI upVector, double fieldWidth, double fieldHeight, bool perspective);
        void SetViewPreset(GsViewPreset preset);

        bool Add(AcGiDrawableCLI^ drawable, AcGsModelCLI^ model);
        bool Erase(AcGiDrawableCLI^ drawable);
        void EraseAll();

        void Invalidate();
        void Update();

        AabbCLI GetExtents();
        void ZoomExtents();
        void ZoomWindow(Vec3CLI minPoint, Vec3CLI maxPoint);
        void Dolly(Vec3CLI delta);
        void Orbit(double yawDeltaDeg, double pitchDeltaDeg);
        void Roll(double angleDeg);

        int PickAt(int screenX, int screenY);
        int GetSelectedIndex();
        void SetSelectedIndex(int index);
    };

    /// <summary>
    /// AcGsDevice: Manages display device HWND, viewport dimensions, background color, and owned AcGsView instances.
    /// </summary>
    public ref class AcGsDeviceCLI sealed
    {
    private:
        System::IntPtr _parentHwnd;
        int _width;
        int _height;
        System::Collections::Generic::List<AcGsViewCLI^>^ _views;

    public:
        property System::IntPtr ParentHwnd { System::IntPtr get(); }
        property int Width { int get(); }
        property int Height { int get(); }
        property System::UInt32 BackgroundColor;
        property System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ Views { System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ get(); }

        AcGsDeviceCLI(System::IntPtr parentHwnd, int width, int height);
        ~AcGsDeviceCLI();

        bool Add(AcGsViewCLI^ view);
        bool Erase(AcGsViewCLI^ view);
        void EraseAll();

        void OnSize(int width, int height);
        void Invalidate();
        void Update();
    };

    /// <summary>
    /// AcGsManager: Top-level Graphics System manager for creating/destroying devices, models, and views.
    /// </summary>
    public ref class AcGsManagerCLI sealed
    {
    private:
        System::Collections::Generic::List<AcGsDeviceCLI^>^ _devices;
        System::Collections::Generic::List<AcGsModelCLI^>^ _models;
        System::Collections::Generic::List<AcGsViewCLI^>^ _views;
        System::Collections::Generic::Dictionary<int, AcGsViewCLI^>^ _viewportMap;

    public:
        property System::Collections::Generic::IReadOnlyList<AcGsDeviceCLI^>^ Devices { System::Collections::Generic::IReadOnlyList<AcGsDeviceCLI^>^ get(); }
        property System::Collections::Generic::IReadOnlyList<AcGsModelCLI^>^ Models { System::Collections::Generic::IReadOnlyList<AcGsModelCLI^>^ get(); }
        property System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ Views { System::Collections::Generic::IReadOnlyList<AcGsViewCLI^>^ get(); }

        AcGsManagerCLI();
        ~AcGsManagerCLI();

        AcGsDeviceCLI^ CreateAutoCADDevice(System::IntPtr parentHwnd, int width, int height);
        AcGsModelCLI^ CreateAutoCADModel();
        AcGsModelCLI^ CreateAutoCADModel(AcGsRenderTypeCLI renderType);
        AcGsViewCLI^ CreateAutoCADView(AcGsDeviceCLI^ device);
        AcGsViewCLI^ CreateAutoCADView(AcGsDeviceCLI^ device, GsViewCLI^ existingNativeView);

        void DestroyAutoCADDevice(AcGsDeviceCLI^ device);
        void DestroyAutoCADModel(AcGsModelCLI^ model);
        void DestroyAutoCADView(AcGsViewCLI^ view);

        AcGsViewCLI^ GetCurrentAcGsView(int viewportNumber);
        void SetCurrentAcGsView(int viewportNumber, AcGsViewCLI^ view);
    };

} // namespace NativeCLI
} // namespace MyCAD
