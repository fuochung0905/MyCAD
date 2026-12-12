using System;
using System.Collections.Generic;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;

namespace Autodesk.AutoCAD.ApplicationServices
{
    public sealed class DocumentLock : IDisposable
    {
        public void Dispose() { }
    }

    public sealed class CommandEventArgs : EventArgs
    {
        public string GlobalCommandName { get; init; } = string.Empty;
    }

    public sealed class DocumentCollectionEventArgs : EventArgs
    {
        public Document? Document { get; init; }
    }

    public sealed class DocumentDestroyedEventArgs : EventArgs
    {
        public string FileName { get; init; } = string.Empty;
    }

    public delegate void CommandEventHandler(object sender, CommandEventArgs e);
    public delegate void DocumentCollectionEventHandler(object sender, DocumentCollectionEventArgs e);
    public delegate void DocumentDestroyedEventHandler(object sender, DocumentDestroyedEventArgs e);

    public sealed class Document
    {
        public string Name => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.DocumentName ?? "Drawing1.dwg";
        public bool IsDisposed { get; private set; }
        public string CommandInProgress => string.Empty;
        public System.Windows.Window? Window => Application.MainWindow;
        public Database Database { get; } = new();
        public Editor Editor { get; } = new();
        public TransactionManager TransactionManager => Database.TransactionManager;
        public event CommandEventHandler? CommandWillStart;
        public event CommandEventHandler? CommandEnded;
        public event CommandEventHandler? CommandCancelled;
        public event CommandEventHandler? CommandFailed;
        public event EventHandler? ImpliedSelectionChanged;
        public DocumentLock LockDocument() => new();
        public void SendStringToExecute(string command, bool activate, bool wrapUpInactiveDoc, bool echoCommand)
            => global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.Backend?.SendStringToExecute(command);
    }

    public sealed class DocumentCollection : List<Document>
    {
        public Document? MdiActiveDocument { get; set; } = new();
        public Document? CurrentDocument => MdiActiveDocument;
        public event DocumentCollectionEventHandler? DocumentActivated;
        public event DocumentCollectionEventHandler? DocumentCreated;
        public event DocumentDestroyedEventHandler? DocumentDestroyed;
        public event DocumentCollectionEventHandler? DocumentToBeDestroyed;
    }

    public static class Application
    {
        public static DocumentCollection DocumentManager { get; } = new();
        public static System.Windows.Window? MainWindow { get; set; }
        public static void ShowAlertDialog(string message) =>
            System.Windows.MessageBox.Show(global::MyCAD.AutoCAD.Compat.MyCadCompatRuntime.PresentText(message), "MyCAD");
        public static bool? ShowModalWindow(System.Windows.Window window)
        {
            if (MainWindow != null && window.Owner == null) window.Owner = MainWindow;
            return window.ShowDialog();
        }
        public static bool? ShowModalWindow(IntPtr owner, System.Windows.Window window) => ShowModalWindow(window);
        public static object? GetSystemVariable(string name) => name.ToUpperInvariant() switch
        {
            "INSUNITS" => 4,
            "MEASUREMENT" => 1,
            "CLAYER" => "0",
            _ => null
        };
        public static void SetSystemVariable(string name, object value) { }
    }
}

namespace Autodesk.AutoCAD.ApplicationServices.Core
{
    public static class Application
    {
        public static DocumentCollection DocumentManager => Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager;
        public static System.Windows.Window? MainWindow
        {
            get => Autodesk.AutoCAD.ApplicationServices.Application.MainWindow;
            set => Autodesk.AutoCAD.ApplicationServices.Application.MainWindow = value;
        }
        public static Version Version => new Version(25, 0, 0, 0);
        public static void ShowAlertDialog(string message) => Autodesk.AutoCAD.ApplicationServices.Application.ShowAlertDialog(message);
        public static bool? ShowModalWindow(System.Windows.Window window) => Autodesk.AutoCAD.ApplicationServices.Application.ShowModalWindow(window);
        public static bool? ShowModalWindow(IntPtr owner, System.Windows.Window window) => Autodesk.AutoCAD.ApplicationServices.Application.ShowModalWindow(owner, window);
        public static object? GetSystemVariable(string name) => Autodesk.AutoCAD.ApplicationServices.Application.GetSystemVariable(name);
        public static void SetSystemVariable(string name, object value) => Autodesk.AutoCAD.ApplicationServices.Application.SetSystemVariable(name, value);
    }
}
