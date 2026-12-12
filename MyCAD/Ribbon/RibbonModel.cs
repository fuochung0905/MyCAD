using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Ribbon
{
    /// <summary>
    /// AutoCAD-compatible Ribbon item size (mirrors Autodesk.Windows.RibbonItemSize).
    /// </summary>
    public enum RibbonItemSize
    {
        Standard,
        Large
    }

    /// <summary>
    /// Base entity for all Ribbon UI items (mirrors Autodesk.Windows.RibbonItem).
    /// </summary>
    public abstract class RibbonItem
    {
        public string Id { get; set; } = string.Empty;
        public string Text { get; set; } = string.Empty;
        public string? ToolTip { get; set; }
        public RibbonItemSize Size { get; set; } = RibbonItemSize.Standard;
        public bool IsVisible { get; set; } = true;
        public bool IsEnabled { get; set; } = true;
        public object? Tag { get; set; }
    }

    /// <summary>
    /// Clickable Ribbon button entity with SVG/XAML vector Path data and command binding
    /// (mirrors Autodesk.Windows.RibbonButton).
    /// </summary>
    public sealed class RibbonButton : RibbonItem
    {
        public string IconPathData { get; set; } = "M12,9 A3,3 0 1,1 11.99,9 Z M12,3 V5 M12,19 V21 M3,12 H5 M19,12 H21";
        public System.Windows.Media.ImageSource? IconImage { get; set; }
        public string? CommandParameter { get; set; }
        public Action<IPluginHost>? Handler { get; set; }
    }

    /// <summary>
    /// Toggleable Ribbon button entity (mirrors Autodesk.Windows.RibbonToggleButton).
    /// </summary>
    public sealed class RibbonToggleButton : RibbonItem
    {
        public bool IsChecked { get; set; }
        public Action<IPluginHost, bool>? Toggled { get; set; }
    }

    public sealed class RibbonComboItem
    {
        public string Text { get; set; } = string.Empty;
        public object? Tag { get; set; }
    }

    /// <summary>
    /// Dropdown Ribbon combo entity (mirrors Autodesk.Windows.RibbonCombo).
    /// </summary>
    public sealed class RibbonCombo : RibbonItem
    {
        public ObservableCollection<RibbonComboItem> Items { get; } = new();
        public int SelectedIndex { get; set; }
        public double Width { get; set; } = 135;
        public Action<IPluginHost, int>? SelectionChanged { get; set; }
    }

    /// <summary>
    /// Groups compact standard buttons into rows/columns inside a RibbonPanel
    /// (mirrors Autodesk.Windows.RibbonRowPanel).
    /// </summary>
    public sealed class RibbonRowPanel : RibbonItem
    {
        public ObservableCollection<RibbonItem> Items { get; } = new();
        public int Columns { get; set; } = 2;
        public int Rows { get; set; } = 2;
    }

    /// <summary>
    /// Visual separator inside a RibbonPanel (mirrors Autodesk.Windows.RibbonSeparator).
    /// </summary>
    public sealed class RibbonSeparator : RibbonItem
    {
    }

    /// <summary>
    /// Holds the title and items of a RibbonPanel (mirrors Autodesk.Windows.RibbonPanelSource).
    /// </summary>
    public sealed class RibbonPanelSource
    {
        public string Id { get; set; } = string.Empty;
        public string Title { get; set; } = string.Empty;
        public ObservableCollection<RibbonItem> Items { get; } = new();
    }

    /// <summary>
    /// A Ribbon panel container inside a RibbonTab (mirrors Autodesk.Windows.RibbonPanel).
    /// </summary>
    public sealed class RibbonPanel
    {
        public RibbonPanelSource Source { get; set; } = new();
        public bool IsVisible { get; set; } = true;

        public RibbonButton AddButton(
            string text,
            string commandParameter,
            string? iconPathData = null,
            RibbonItemSize size = RibbonItemSize.Standard,
            Action<IPluginHost>? handler = null)
        {
            var btn = new RibbonButton
            {
                Id = commandParameter,
                Text = text,
                ToolTip = text,
                CommandParameter = commandParameter,
                Size = size,
                Handler = handler
            };
            if (!string.IsNullOrWhiteSpace(iconPathData))
                btn.IconPathData = iconPathData;
            Source.Items.Add(btn);
            return btn;
        }

        public RibbonToggleButton AddToggle(string text, bool isChecked, Action<IPluginHost, bool>? toggled = null)
        {
            var btn = new RibbonToggleButton
            {
                Id = text,
                Text = text,
                ToolTip = text,
                IsChecked = isChecked,
                Toggled = toggled
            };
            Source.Items.Add(btn);
            return btn;
        }

        public RibbonRowPanel AddRowPanel(int columns = 2, int rows = 2)
        {
            var row = new RibbonRowPanel { Columns = columns, Rows = rows };
            Source.Items.Add(row);
            return row;
        }
    }

    /// <summary>
    /// Represents a Ribbon tab entity (mirrors Autodesk.Windows.RibbonTab).
    /// </summary>
    public sealed class RibbonTab
    {
        public string Id { get; set; } = string.Empty;
        public string Title { get; set; } = string.Empty;
        public bool IsVisible { get; set; } = true;
        public bool IsActive { get; set; }
        public ObservableCollection<RibbonPanel> Panels { get; } = new();

        public RibbonPanel AddPanel(string title, string? id = null)
        {
            var panel = new RibbonPanel
            {
                Source = new RibbonPanelSource
                {
                    Id = id ?? title.Replace(" ", "_").ToUpperInvariant(),
                    Title = title
                }
            };
            Panels.Add(panel);
            return panel;
        }

        public RibbonPanel? FindPanel(string titleOrId) =>
            Panels.FirstOrDefault(p =>
                string.Equals(p.Source.Id, titleOrId, StringComparison.OrdinalIgnoreCase) ||
                string.Equals(p.Source.Title, titleOrId, StringComparison.OrdinalIgnoreCase));
    }

    /// <summary>
    /// Root Ribbon entity collection (mirrors Autodesk.Windows.RibbonControl).
    /// Plugins add tabs/panels here and call Refresh() to update the WPF Ribbon.
    /// </summary>
    public sealed class RibbonControl
    {
        public ObservableCollection<RibbonTab> Tabs { get; } = new();
        public event Action? RibbonChanged;

        public RibbonTab? FindTab(string titleOrId) =>
            Tabs.FirstOrDefault(t =>
                string.Equals(t.Id, titleOrId, StringComparison.OrdinalIgnoreCase) ||
                string.Equals(t.Title, titleOrId, StringComparison.OrdinalIgnoreCase));

        public RibbonTab AddTab(string title, string? id = null)
        {
            var existing = FindTab(id ?? title);
            if (existing != null) return existing;
            var tab = new RibbonTab
            {
                Id = id ?? title.Replace(" ", "_").ToUpperInvariant(),
                Title = title
            };
            Tabs.Add(tab);
            return tab;
        }

        public void Refresh() => RibbonChanged?.Invoke();
    }

    /// <summary>
    /// Host context exposed to plugins (analogous to AutoCAD Application / Document / RibbonServices).
    /// </summary>
    public interface IPluginHost
    {
        RibbonControl Ribbon { get; }
        AcDbDatabaseCLI ActiveDatabase { get; }
        void ExecuteCommand(string command);
        void RegisterCommand(string commandName, Action<IPluginHost> handler);
        void Log(string message);
    }

    /// <summary>
    /// Entry interface for MyCAD plugins (mirrors AutoCAD IExtensionApplication).
    /// </summary>
    public interface IMyCadPlugin
    {
        string Name { get; }
        string Version { get; }
        void Initialize(IPluginHost host);
        void Terminate();
    }

    /// <summary>
    /// Loads and manages in-process and external .NET assembly (.dll) plugins
    /// (supports both MyCAD IMyCadPlugin and AutoCAD IExtensionApplication + [CommandMethod]).
    /// </summary>
    public sealed class PluginManager
    {
        public List<IMyCadPlugin> LoadedPlugins { get; } = new();
        public List<Autodesk.AutoCAD.Runtime.IExtensionApplication> LoadedAutoCadApps { get; } = new();
        private readonly HashSet<string> _loadedAssemblyPaths = new(StringComparer.OrdinalIgnoreCase);
        private readonly HashSet<string> _probingDirs = new(StringComparer.OrdinalIgnoreCase);
        private bool _resolverHooked;

        internal bool IsLoaded(string path) => _loadedAssemblyPaths.Contains(Path.GetFullPath(path));

        internal static string? GetInlinePluginPath(string command)
        {
            var input = command.AsSpan().Trim();
            int separator = input.IndexOfAny(' ', '\t');
            if (separator < 0 ||
                (!input[..separator].Equals("NETLOAD", StringComparison.OrdinalIgnoreCase) &&
                 !input[..separator].Equals("APPLOAD", StringComparison.OrdinalIgnoreCase)))
                return null;
            var path = input[(separator + 1)..].Trim().Trim('"');
            return path.IsEmpty ? null : path.ToString();
        }

        internal static bool IsLegacySampleAssembly(string path)
        {
            if (!string.Equals(Path.GetFileName(path), "MasterCAD.dll", StringComparison.OrdinalIgnoreCase))
                return false;
            using var file = File.OpenRead(path);
            using var pe = new System.Reflection.PortableExecutable.PEReader(file);
            if (!pe.HasMetadata) return false;
            var metadata = System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
            foreach (var handle in metadata.TypeDefinitions)
            {
                var type = metadata.GetTypeDefinition(handle);
                if (metadata.StringComparer.Equals(type.Namespace, "MasterCAD") &&
                    metadata.StringComparer.Equals(type.Name, "MasterCADApp"))
                    return true;
            }
            return false;
        }

        public void Register(IMyCadPlugin plugin, IPluginHost host)
        {
            if (LoadedPlugins.Any(p => p.GetType() == plugin.GetType()))
                return;
            plugin.Initialize(host);
            LoadedPlugins.Add(plugin);
            host.Ribbon.Refresh();
            host.Log($"> [Plugin] Loaded '{plugin.Name}' v{plugin.Version}.");
        }

        private void EnsureAssemblyResolver(string pluginDir)
        {
            if (!string.IsNullOrWhiteSpace(pluginDir))
                _probingDirs.Add(pluginDir);

            if (_resolverHooked) return;
            _resolverHooked = true;
            AppDomain.CurrentDomain.AssemblyResolve += (_, args) =>
            {
                var name = new AssemblyName(args.Name).Name;
                if (string.IsNullOrWhiteSpace(name)) return null;
                foreach (var dir in _probingDirs)
                {
                    string candidate = Path.Combine(dir, name + ".dll");
                    if (File.Exists(candidate))
                        return Assembly.LoadFrom(candidate);
                }
                return null;
            };
        }

        public int LoadFromAssembly(string dllPath, IPluginHost host)
        {
            if (!File.Exists(dllPath))
                throw new FileNotFoundException("Plugin assembly not found.", dllPath);

            string fullPath = Path.GetFullPath(dllPath);
            if (_loadedAssemblyPaths.Contains(fullPath))
                return 0;

            string pluginDir = Path.GetDirectoryName(fullPath)!;
            EnsureAssemblyResolver(pluginDir);

            // Native C++ ObjectARX-style plugin (.arx or native .dll)
            if (fullPath.EndsWith(".arx", StringComparison.OrdinalIgnoreCase))
            {
                if (Plugins.NativeArxPluginLoader.TryLoadNativePlugin(fullPath, host, out int arxCount))
                {
                    _loadedAssemblyPaths.Add(fullPath);
                    return arxCount;
                }
                return 0;
            }

            Assembly asm;
            try
            {
                asm = Assembly.LoadFrom(fullPath);
            }
            catch (BadImageFormatException)
            {
                if (Plugins.NativeArxPluginLoader.TryLoadNativePlugin(fullPath, host, out int arxCount))
                {
                    _loadedAssemblyPaths.Add(fullPath);
                    return arxCount;
                }
                throw;
            }
            int count = RegisterAssemblyEntries(asm, fullPath, host);
            _loadedAssemblyPaths.Add(fullPath);

            // Nếu IExtensionApplication.Initialize() tự nạp thêm các DLL plugin con cùng thư mục (vd: MasterCAD.dll -> MechanicalToolkit.dll...),
            // tự động đăng ký [CommandMethod] của các DLL đó vào MyCAD.
            foreach (var loadedAsm in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (loadedAsm.IsDynamic) continue;
                string? loc;
                try { loc = loadedAsm.Location; } catch { continue; }
                if (string.IsNullOrWhiteSpace(loc)) continue;

                string locFull = Path.GetFullPath(loc);
                if (_loadedAssemblyPaths.Contains(locFull)) continue;
                if (!string.Equals(Path.GetDirectoryName(locFull), pluginDir, StringComparison.OrdinalIgnoreCase)) continue;

                string fileName = Path.GetFileName(locFull);
                if (fileName.StartsWith("MyCAD", StringComparison.OrdinalIgnoreCase) ||
                    fileName.StartsWith("System.", StringComparison.OrdinalIgnoreCase) ||
                    fileName.StartsWith("Microsoft.", StringComparison.OrdinalIgnoreCase))
                    continue;

                count += RegisterAssemblyEntries(loadedAsm, locFull, host);
                _loadedAssemblyPaths.Add(locFull);
            }

            if (host is MainWindow mw)
                mw.SyncCompatRibbon();

            return count;
        }

        private int RegisterAssemblyEntries(Assembly asm, string fullPath, IPluginHost host)
        {
            int count = 0;

            Type[] types;
            try
            {
                types = asm.GetTypes();
            }
            catch (ReflectionTypeLoadException ex)
            {
                foreach (var message in ex.LoaderExceptions.Where(e => e != null).Select(e => e!.Message).Distinct())
                    host.Log($"> [Plugin] {Path.GetFileName(fullPath)}: {message}");
                types = ex.Types.Where(t => t != null).Cast<Type>().ToArray();
            }

            // 1. MyCAD native IMyCadPlugin
            foreach (var type in types.Where(t => !t.IsAbstract && typeof(IMyCadPlugin).IsAssignableFrom(t)))
            {
                if (Activator.CreateInstance(type) is IMyCadPlugin plugin)
                {
                    Register(plugin, host);
                    count++;
                }
            }

            // 2. AutoCAD IExtensionApplication
            foreach (var type in types.Where(t => !t.IsAbstract && typeof(Autodesk.AutoCAD.Runtime.IExtensionApplication).IsAssignableFrom(t)))
            {
                if (LoadedAutoCadApps.Any(a => a.GetType() == type))
                    continue;
                if (Activator.CreateInstance(type) is Autodesk.AutoCAD.Runtime.IExtensionApplication app)
                {
                    app.Initialize();
                    LoadedAutoCadApps.Add(app);
                    host.Log($"> [Plugin] Initialized AutoCAD Extension '{type.FullName}'.");
                    count++;
                }
            }

            // 3. AutoCAD [CommandMethod("...")]
            int cmdCount = 0;
            foreach (var type in types.Where(t => t.IsClass && (!t.IsAbstract || t.IsSealed)))
            {
                object? instance = null;
                foreach (var method in type.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static))
                {
                    var attrs = method.GetCustomAttributes(typeof(Autodesk.AutoCAD.Runtime.CommandMethodAttribute), false)
                        .OfType<Autodesk.AutoCAD.Runtime.CommandMethodAttribute>()
                        .ToArray();
                    if (attrs.Length == 0 || method.GetParameters().Length != 0)
                        continue;

                    var targetMethod = method;
                    var targetType = type;
                    foreach (var attr in attrs)
                    {
                        if (string.IsNullOrWhiteSpace(attr.GlobalName)) continue;
                        string cmdName = attr.GlobalName.Trim().ToUpperInvariant();
                        host.RegisterCommand(cmdName, h =>
                        {
                            try
                            {
                                object? target = targetMethod.IsStatic
                                    ? null
                                    : (instance ??= Activator.CreateInstance(targetType));
                                targetMethod.Invoke(target, null);
                            }
                            catch (TargetInvocationException tie) when (tie.InnerException != null)
                            {
                                LogCommandFailure(h, cmdName, tie.InnerException);
                            }
                            catch (Exception ex)
                            {
                                LogCommandFailure(h, cmdName, ex);
                            }
                        });
                        cmdCount++;
                    }
                }
            }

            if (cmdCount > 0)
            {
                host.Log($"> [Plugin] Registered {cmdCount} [CommandMethod] command(s) from '{Path.GetFileName(fullPath)}'.");
                count += cmdCount;
            }

            return count;
        }

        private static void LogCommandFailure(IPluginHost host, string cmdName, Exception ex)
        {
            string? topFrame = ex.StackTrace?
                .Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)
                .FirstOrDefault()?.Trim();
            host.Log($"> [{cmdName}] ERROR ({ex.GetType().Name}): {ex.Message}");
            if (!string.IsNullOrWhiteSpace(topFrame))
                host.Log($"> [{cmdName}] AT: {topFrame}");

            try
            {
                string logPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "plugin_commands.log");
                File.AppendAllText(logPath, $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss}] [{cmdName}] {ex}{Environment.NewLine}{Environment.NewLine}");
            }
            catch { }
        }
    }
}
