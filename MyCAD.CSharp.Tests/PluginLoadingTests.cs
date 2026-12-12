using Autodesk.AutoCAD.Runtime;
using MyCAD.CSharp.Ribbon;
using MyCAD.NativeCLI;
using Xunit;

namespace MyCAD.CSharp.Tests;

public sealed class PluginLoadingTests
{
    [Theory]
    [InlineData("NETLOAD \"D:\\CAD Tools\\MasterCAD.dll\"", "D:\\CAD Tools\\MasterCAD.dll")]
    [InlineData("appload\tTest.arx", "Test.arx")]
    [InlineData("NETLOAD", null)]
    [InlineData("LINE 0,0", null)]
    public void ReadsInlinePluginPaths(string command, string? expected)
    {
        Assert.Equal(expected, PluginManager.GetInlinePluginPath(command));
    }

    [Fact]
    public void LoadsStaticCommandsAndSkipsReregisteringTheSameAssembly()
    {
        var host = new TestHost();
        var loader = new PluginManager();
        string assemblyPath = typeof(PluginLoadingTests).Assembly.Location;
        Assert.Equal(1, loader.LoadFromAssembly(assemblyPath, host));
        host.ExecuteCommand("NETLOAD_STATIC_FIXTURE");
        Assert.True(StaticCommand.Executed);
        Assert.True(loader.IsLoaded(assemblyPath));
        Assert.Equal(0, loader.LoadFromAssembly(assemblyPath, host));
        Assert.Single(host.Commands);
    }

    public static class StaticCommand
    {
        public static bool Executed { get; private set; }

        [CommandMethod("NETLOAD_STATIC_FIXTURE")]
        public static void Run() => Executed = true;
    }

    private sealed class TestHost : IPluginHost
    {
        public RibbonControl Ribbon { get; } = new();
        public AcDbDatabaseCLI ActiveDatabase { get; } = new();
        public Dictionary<string, Action<IPluginHost>> Commands { get; } = new();

        public void ExecuteCommand(string command) => Commands[command](this);
        public void RegisterCommand(string commandName, Action<IPluginHost> handler) => Commands[commandName] = handler;
        public void Log(string message) { }
    }
}
