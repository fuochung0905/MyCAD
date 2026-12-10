using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;

namespace Autodesk.AutoCAD.GraphicsInterface
{
    public enum TransientDrawingMode
    {
        Main = 0,
        Sprite = 1,
        DirectShortTerm = 2,
        Highlight = 3,
        DirectTopmost = 4,
        Contrast = 5,
        Count = 6
    }

    public sealed class WorldGeometry
    {
        public bool WorldLine(Point3d start, Point3d end) => true;
        public bool Circle(Point3d center, double radius, Vector3d normal) => true;
        public bool Polygon(Point3dCollection pts) => true;
        public bool Polyline(Point3dCollection pts, Vector3d normal, IntPtr subEntityMarker) => true;
        public bool Text(Point3d position, Vector3d normal, Vector3d direction, double height, double widthFactor, double oblique, string message) => true;
        public bool Draw(Drawable drawable) => true;
        public void PushModelTransform(Matrix3d matrix) { }
        public void PopModelTransform() { }
    }

    public sealed class SubEntityTraits
    {
        public short Color { get; set; }
        public ObjectId Layer { get; set; }
    }

    public sealed class WorldDraw
    {
        public WorldGeometry Geometry { get; } = new();
        public SubEntityTraits SubEntityTraits { get; } = new();
    }

    public abstract class DrawableOverrule
    {
        public virtual bool WorldDraw(Drawable drawable, WorldDraw wd) => true;
        public virtual int SetAttributes(Drawable drawable, DrawableTraits traits) => 0;
        public void SetXDataFilter(string registeredAppName) { }
        public void SetExtensionDictionaryEntryFilter(string entryName) { }
        public static bool Overruling { get; set; }
        public static void AddOverrule(RXClass targetClass, DrawableOverrule overrule, bool addLast) { }
        public static void RemoveOverrule(RXClass targetClass, DrawableOverrule overrule) { }
    }

    public class DrawableTraits { }

    public sealed class TransientManager
    {
        public static TransientManager CurrentTransientManager { get; } = new();

        public bool AddTransient(Drawable drawable, TransientDrawingMode mode, int subDrawingMode, Geometry.IntegerCollection viewportNumbers) => true;
        public bool UpdateTransient(Drawable drawable, Geometry.IntegerCollection viewportNumbers) => true;
        public bool EraseTransient(Drawable drawable, Geometry.IntegerCollection viewportNumbers) => true;
        public void EraseTransients(TransientDrawingMode mode, int subDrawingMode, Geometry.IntegerCollection viewportNumbers) { }
    }
}
