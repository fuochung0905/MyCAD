using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;

namespace MyCAD.AutoCAD.Compat
{
    public interface IMyCadCompatBackend
    {
        string DocumentName { get; }
        Matrix3d CurrentUcs { get; }
        void WriteMessage(string message);
        PromptPointResult GetPoint(PromptPointOptions options);
        PromptEntityResult GetEntity(PromptEntityOptions options);
        PromptSelectionResult GetSelection(PromptSelectionOptions options, SelectionFilter? filter);
        PromptResult GetKeywords(PromptKeywordOptions options);
        PromptDoubleResult GetDouble(PromptDoubleOptions options);
        PromptIntegerResult GetInteger(PromptIntegerOptions options);
        PromptResult GetString(PromptStringOptions options);
        void SetImpliedSelection(ObjectId[] ids);
        void CommitTransaction(Database db, Transaction tx);
        void SendStringToExecute(string command);
    }

    public static class MyCadCompatRuntime
    {
        public static IMyCadCompatBackend? Backend { get; set; }
        public static Func<string, string> PresentText { get; set; } = text => text;
    }
}
