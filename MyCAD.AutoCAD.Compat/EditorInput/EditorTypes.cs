using System;
using System.Collections.Generic;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;

namespace Autodesk.AutoCAD.EditorInput
{
    public enum PromptStatus
    {
        Cancel = -5002,
        Error = -5001,
        None = 5000,
        Other = 5001,
        Keyword = -5005,
        OK = 5100
    }

    public sealed class Keyword
    {
        public string GlobalName { get; }
        public string LocalName { get; }
        public string DisplayName { get; }
        public Keyword(string globalName, string? localName = null, string? displayName = null)
        { GlobalName = globalName; LocalName = localName ?? globalName; DisplayName = displayName ?? globalName; }
    }

    public sealed class KeywordCollection : List<Keyword>
    {
        public string Default { get; set; } = string.Empty;
        public void Add(string globalName) => base.Add(new Keyword(globalName));
        public void Add(string globalName, string localName, string displayName) => base.Add(new Keyword(globalName, localName, displayName));
    }

    public abstract class PromptOptions
    {
        public string Message { get; set; } = string.Empty;
        public KeywordCollection Keywords { get; } = new();
        public bool AllowNone { get; set; }
    }

    public sealed class PromptPointOptions : PromptOptions
    {
        public Point3d BasePoint { get; set; }
        public bool UseBasePoint { get; set; }
        public bool UseDashedLine { get; set; }
        public PromptPointOptions() { }
        public PromptPointOptions(string message) { Message = message; }
    }

    public sealed class PromptEntityOptions : PromptOptions
    {
        internal List<(Type Type, bool Exact)> AllowedClasses { get; } = new();
        internal string RejectMessage { get; private set; } = string.Empty;
        public bool AllowObjectOnLockedLayer { get; set; }
        public PromptEntityOptions(string message) { Message = message; }
        public void SetRejectMessage(string message) => RejectMessage = message;
        public void AddAllowedClass(Type type, bool exactMatch) => AllowedClasses.Add((type, exactMatch));
    }

    public sealed class SelectionTextInputEventArgs : EventArgs
    {
        public string Input { get; init; } = string.Empty;
    }

    public delegate void SelectionTextInputEventHandler(object sender, SelectionTextInputEventArgs e);

    public sealed class PromptSelectionOptions
    {
        public string MessageForAdding { get; set; } = string.Empty;
        public string MessageForRemoval { get; set; } = string.Empty;
        public bool SingleOnly { get; set; }
        public bool RejectObjectsFromNonCurrentSpace { get; set; }
        public KeywordCollection Keywords { get; } = new();
        public event SelectionTextInputEventHandler? KeywordInput;
    }

    public sealed class PromptKeywordOptions : PromptOptions
    {
        public PromptKeywordOptions(string message) { Message = message; }
    }

    public sealed class PromptDoubleOptions : PromptOptions
    {
        public double DefaultValue { get; set; }
        public bool UseDefaultValue { get; set; }
        public bool AllowZero { get; set; }
        public bool AllowNegative { get; set; }
        public PromptDoubleOptions(string message) { Message = message; }
    }

    public sealed class PromptIntegerOptions : PromptOptions
    {
        public int DefaultValue { get; set; }
        public bool UseDefaultValue { get; set; }
        public bool AllowNegative { get; set; }
        public bool AllowZero { get; set; }
        public int LowerLimit { get; set; } = int.MinValue;
        public int UpperLimit { get; set; } = int.MaxValue;
        public PromptIntegerOptions(string message) { Message = message; }
    }

    public sealed class PromptStringOptions : PromptOptions
    {
        public string DefaultValue { get; set; } = string.Empty;
        public bool UseDefaultValue { get; set; }
        public bool AllowSpaces { get; set; } = true;
        public PromptStringOptions(string message) { Message = message; }
    }

    public sealed class SelectionFilter
    {
        private readonly TypedValue[] _filter;
        public SelectionFilter(TypedValue[] value) => _filter = value ?? Array.Empty<TypedValue>();
        public TypedValue[] GetFilter() => _filter;
    }

    public sealed class SelectedObject
    {
        public ObjectId ObjectId { get; }
        public SelectedObject(ObjectId id) => ObjectId = id;
    }

    public sealed class SelectionSet
    {
        private readonly ObjectId[] _ids;
        private SelectionSet(ObjectId[] ids) => _ids = ids;
        public int Count => _ids.Length;
        public SelectedObject this[int index] => new(_ids[index]);
        public ObjectId[] GetObjectIds() => _ids;
        public static SelectionSet FromObjectIds(ObjectId[] ids) => new(ids ?? Array.Empty<ObjectId>());
        public IEnumerator<SelectedObject> GetEnumerator()
        {
            foreach (var id in _ids) yield return new SelectedObject(id);
        }
    }

    public class PromptResult
    {
        public PromptStatus Status { get; init; } = PromptStatus.OK;
        public string StringResult { get; init; } = string.Empty;
    }

    public sealed class PromptPointResult : PromptResult
    {
        public Point3d Value { get; init; }
    }

    public sealed class PromptEntityResult : PromptResult
    {
        public ObjectId ObjectId { get; init; }
        public Point3d PickedPoint { get; init; }
    }

    public sealed class PromptDoubleResult : PromptResult
    {
        public double Value { get; init; }
    }

    public sealed class PromptIntegerResult : PromptResult
    {
        public int Value { get; init; }
    }

    public sealed class PromptSelectionResult : PromptResult
    {
        public SelectionSet Value { get; init; } = SelectionSet.FromObjectIds(Array.Empty<ObjectId>());
    }

    public enum SamplerStatus { Cancel = -1, NoChange = 0, OK = 1 }

    public sealed class JigPromptPointOptions : PromptOptions
    {
        public Point3d BasePoint { get; set; }
        public bool UseBasePoint { get; set; }
        public UserInputControls UserInputControls { get; set; }
        public JigPromptPointOptions() { }
        public JigPromptPointOptions(string message) { Message = message; }
    }

    [Flags]
    public enum UserInputControls
    {
        None = 0,
        GovernedByOrthoMode = 1,
        NullResponseAccepted = 2,
        DoNotUpdateLastPoint = 4,
        Accept3dCoordinates = 128,
        NoZeroResponseAccepted = 256
    }

    public sealed class JigPrompts
    {
        public PromptPointResult AcquirePoint(JigPromptPointOptions options)
            => new() { Status = PromptStatus.OK, Value = options.BasePoint };
    }

    public abstract class DrawJig
    {
        protected abstract SamplerStatus Sampler(JigPrompts prompts);
        protected abstract bool WorldDraw(GraphicsInterface.WorldDraw draw);
    }

    public sealed class Editor
    {
        public Matrix3d CurrentUserCoordinateSystem
        {
            get => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.CurrentUcs ?? Matrix3d.Identity;
            set { }
        }

        public void WriteMessage(string message)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.WriteMessage(message);

        public void WriteMessage(string format, params object[] args)
            => WriteMessage(string.Format(format, args));

        public PromptPointResult GetPoint(PromptPointOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetPoint(options)
               ?? new PromptPointResult { Status = PromptStatus.Cancel };

        public PromptPointResult GetPoint(string message) => GetPoint(new PromptPointOptions(message));

        public PromptEntityResult GetEntity(PromptEntityOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetEntity(options)
               ?? new PromptEntityResult { Status = PromptStatus.Cancel };

        public PromptEntityResult GetEntity(string message) => GetEntity(new PromptEntityOptions(message));

        public PromptSelectionResult GetSelection(PromptSelectionOptions options, SelectionFilter? filter = null)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetSelection(options, filter)
               ?? new PromptSelectionResult { Status = PromptStatus.Cancel };

        public PromptSelectionResult GetSelection(SelectionFilter filter)
            => GetSelection(new PromptSelectionOptions(), filter);

        public PromptSelectionResult GetSelection()
            => GetSelection(new PromptSelectionOptions(), null);

        public PromptSelectionResult SelectImplied()
            => new() { Status = PromptStatus.Error, Value = SelectionSet.FromObjectIds(Array.Empty<ObjectId>()) };

        public void SetImpliedSelection(ObjectId[] ids)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.SetImpliedSelection(ids);

        public PromptResult GetKeywords(PromptKeywordOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetKeywords(options)
               ?? new PromptResult { Status = PromptStatus.Cancel };

        public PromptDoubleResult GetDouble(PromptDoubleOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetDouble(options)
               ?? new PromptDoubleResult { Status = PromptStatus.Cancel };

        public PromptDoubleResult GetDouble(string message) => GetDouble(new PromptDoubleOptions(message));

        public PromptIntegerResult GetInteger(PromptIntegerOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetInteger(options)
               ?? new PromptIntegerResult { Status = PromptStatus.Cancel };

        public PromptResult GetString(PromptStringOptions options)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.GetString(options)
               ?? new PromptResult { Status = PromptStatus.Cancel };

        public PromptResult Drag(DrawJig jig) => new() { Status = PromptStatus.OK };

        public ViewTableRecord GetCurrentView() => new();
        public void SetCurrentView(ViewTableRecord view) { }
        public void Command(params object[] args) { }

        public void Regen() { }
        public void UpdateScreen() { }
    }
}
