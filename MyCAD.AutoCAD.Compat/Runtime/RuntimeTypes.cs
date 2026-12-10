using System;

namespace Autodesk.AutoCAD.Runtime
{
    [Flags]
    public enum CommandFlags
    {
        Modal = 0,
        Transparent = 1,
        UsePickSet = 2,
        Redraw = 4,
        NoPerspective = 8,
        NoMultiple = 16,
        NoTileMode = 32,
        NoPaperSpace = 64,
        NoOem = 128,
        Undefined = 256,
        InProgress = 512,
        Defun = 2048,
        NoUndoMarker = 4096,
        NoBlockEditor = 8192,
        Session = 2097152
    }

    [AttributeUsage(AttributeTargets.Assembly, AllowMultiple = false)]
    public sealed class ExtensionApplicationAttribute : Attribute
    {
        public Type Type { get; }
        public ExtensionApplicationAttribute(Type type) => Type = type;
    }

    [AttributeUsage(AttributeTargets.Assembly, AllowMultiple = true)]
    public sealed class CommandClassAttribute : Attribute
    {
        public Type Type { get; }
        public CommandClassAttribute(Type type) => Type = type;
    }

    [AttributeUsage(AttributeTargets.Method, AllowMultiple = true, Inherited = false)]
    public sealed class CommandMethodAttribute : Attribute
    {
        public string GlobalName { get; }
        public string? GroupName { get; }
        public string? LocalizedNameId { get; }
        public CommandFlags Flags { get; }

        public CommandMethodAttribute(string globalName) => GlobalName = globalName;
        public CommandMethodAttribute(string globalName, CommandFlags flags) { GlobalName = globalName; Flags = flags; }
        public CommandMethodAttribute(string groupName, string globalName, CommandFlags flags) { GroupName = groupName; GlobalName = globalName; Flags = flags; }
        public CommandMethodAttribute(string groupName, string globalName, string localizedNameId, CommandFlags flags)
        {
            GroupName = groupName; GlobalName = globalName; LocalizedNameId = localizedNameId; Flags = flags;
        }
    }

    public interface IExtensionApplication
    {
        void Initialize();
        void Terminate();
    }

    public abstract class RXObject : IDisposable
    {
        public static RXClass GetClass(Type t) => new(t);
        public virtual void Dispose() { GC.SuppressFinalize(this); }
    }

    public sealed class RXClass
    {
        public Type ClrType { get; }
        public RXClass(Type t) => ClrType = t;
    }

    public abstract class DisposableWrapper : RXObject
    {
    }

    public sealed class IntegerCollection : System.Collections.Generic.List<int>
    {
        public IntegerCollection() { }
        public IntegerCollection(System.Collections.Generic.IEnumerable<int> items) : base(items) { }
    }

    public sealed class Point3dCollection : System.Collections.Generic.List<Geometry.Point3d>
    {
        public Point3dCollection() { }
        public Point3dCollection(System.Collections.Generic.IEnumerable<Geometry.Point3d> items) : base(items) { }
    }

    public sealed class DoubleCollection : System.Collections.Generic.List<double>
    {
        public DoubleCollection() { }
        public DoubleCollection(System.Collections.Generic.IEnumerable<double> items) : base(items) { }
    }

    public class Exception : System.Exception
    {
        public ErrorStatus ErrorStatus { get; }
        public Exception(ErrorStatus status = ErrorStatus.OK, string? message = null)
            : base(message ?? status.ToString()) => ErrorStatus = status;
    }

    public enum ErrorStatus
    {
        OK = 0,
        NotApplicable = 1,
        InvalidInput = 2,
        KeyNotFound = 3,
        DuplicateRecordName = 4,
        NullObjectId = 5,
        WasErased = 6
    }
}
