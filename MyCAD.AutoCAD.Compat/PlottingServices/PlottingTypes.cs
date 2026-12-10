using System;
using Autodesk.AutoCAD.DatabaseServices;

namespace Autodesk.AutoCAD.PlottingServices
{
    public enum PreviewEndPlotStatus { Normal, Cancel }
    public enum SheetType { SinglePlot, MultiLayout }
    public enum ProcessPlotState { NotPlotting = 0, ForegroundPlotting = 1, BackgroundPlotting = 2 }
    public enum MatchingPolicy { MatchDisabled = 0, MatchEnabled = 1, MatchEnabledCustom = 2, MatchEnabledTemporaryCustom = 3 }
    public enum PlotMessageIndex { DialogTitle = 0, CancelJobButtonMessage = 1, CancelSheetButtonMessage = 2, SheetSetProgressCaption = 3, SheetProgressCaption = 4, Status = 5 }

    public sealed class PlotInfoValidator
    {
        public MatchingPolicy MediaMatchingPolicy { get; set; }
        public void Validate(PlotInfo info) { }
    }

    public sealed class PlotProgressDialog : IDisposable
    {
        public bool IsVisible { get; set; }
        public string? StatusMsgString { get; set; }
        public int LowerPlotProgressRange { get; set; }
        public int UpperPlotProgressRange { get; set; }
        public int PlotProgressPos { get; set; }
        public int LowerSheetProgressRange { get; set; }
        public int UpperSheetProgressRange { get; set; }
        public int SheetProgressPos { get; set; }
        public bool IsCancelled => false;
        public bool IsPlotCancelled => false;
        public string this[PlotMessageIndex index] { get => string.Empty; set { } }
        public void set_PlotMsgString(PlotMessageIndex index, string value) { }
        public PlotProgressDialog(bool isPreview, int sheetCount, bool showCancelSheetButton) { }
        public void OnBeginPlot() { }
        public void OnEndPlot() { }
        public void OnBeginSheet() { }
        public void OnEndSheet() { }
        public void Destroy() { }
        public void Dispose() { }
    }

    public sealed class PlotInfo
    {
        public ObjectId Layout { get; set; }
        public PlotSettings? OverrideSettings { get; set; }
        public object? ValidatedSettings { get; set; }
        public bool IsValidated => true;
    }

    public sealed class PlotPageInfo { }

    public sealed class PlotEngine : IDisposable
    {
        public void BeginPlot(object? progress, object? param) { }
        public void BeginDocument(PlotInfo info, string docName, object? param, int copies, bool plotToFile, string fileName) { }
        public void BeginPage(PlotPageInfo pageInfo, PlotInfo info, bool lastPage, object? param) { }
        public void BeginGenerateGraphics(object? param) { }
        public void EndGenerateGraphics(object? param) { }
        public void EndPage(object? param) { }
        public void EndDocument(object? param) { }
        public void EndPlot(object? param) { }
        public void Destroy() { }
        public void Dispose() { }
    }

    public static class PlotFactory
    {
        public static ProcessPlotState ProcessPlotState => ProcessPlotState.NotPlotting;
        public static PlotEngine CreatePublishEngine() => new();
        public static PlotEngine CreatePreviewEngine(int previewFlags) => new();
    }
}
