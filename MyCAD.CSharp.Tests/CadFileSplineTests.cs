using System;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using ACadSharp.Entities;
using MyCAD.CSharp;
using Xunit;

namespace MyCAD.CSharp.Tests;

public sealed class CadFileSplineTests
{
    [Fact]
    public async Task OpenDrawingWithFitPointSplineAndLineKeepsBothEntities()
    {
        const string fitData = """
            0
            SPLINE
            100
            AcDbEntity
            8
            0
            100
            AcDbSpline
            70
            0
            71
            3
            72
            0
            73
            0
            74
            3
            11
            0.0
            21
            0.0
            31
            0.0
            11
            5.0
            21
            6.0
            31
            0.0
            11
            10.0
            21
            0.0
            31
            0.0
            """;

        var loaded = await LoadDrawing(fitData);
        Assert.Single(loaded.Items.Where(item => item.Type == "LINE"));
        var spline = Assert.Single(loaded.Items.Where(item => item.Type == "SPLINE"));
        Assert.True(spline.Mesh.Vertices.Length >= 9);
        Assert.All(spline.Mesh.Vertices, coordinate => Assert.True(float.IsFinite(coordinate)));
        Assert.Equal(0, loaded.SkippedSplineCount);
        Assert.Equal(3, Assert.Single(loaded.Document!.Entities.OfType<Spline>()).FitPoints.Count);
    }

    [Fact]
    public async Task OpenDrawingWithEmptySplineContinuesWithRemainingEntities()
    {
        const string emptySpline = """
            0
            SPLINE
            100
            AcDbEntity
            8
            0
            100
            AcDbSpline
            70
            0
            71
            3
            72
            0
            73
            0
            74
            0
            """;
        var loaded = await LoadDrawing(emptySpline);
        Assert.Equal("LINE", Assert.Single(loaded.Items).Type);
        Assert.Equal(1, loaded.SkippedSplineCount);
        Assert.Single(loaded.Document!.Entities.OfType<Spline>());
    }

    private static async Task<LoadedFileResult> LoadDrawing(string splineData)
    {
        const string drawingHeader = """
            0
            SECTION
            2
            HEADER
            9
            $ACADVER
            1
            AC1027
            0
            ENDSEC
            0
            SECTION
            2
            ENTITIES
            """;
        const string lineAndEnd = """
            0
            LINE
            100
            AcDbEntity
            8
            0
            100
            AcDbLine
            10
            0.0
            20
            0.0
            30
            0.0
            11
            2.0
            21
            3.0
            31
            0.0
            0
            ENDSEC
            0
            EOF
            """;

        string path = Path.Combine(Path.GetTempPath(), $"mycad-spline-{Guid.NewGuid():N}.dxf");
        try
        {
            await File.WriteAllTextAsync(path, string.Join("\n", drawingHeader, splineData, lineAndEnd, ""));
            return await ParallelFileLoader.LoadCadAsync(path);
        }
        finally
        {
            if (File.Exists(path)) File.Delete(path);
        }
    }
}
