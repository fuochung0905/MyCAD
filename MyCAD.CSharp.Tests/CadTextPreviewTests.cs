using System;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using ACadSharp;
using ACadSharp.Entities;
using ACadSharp.IO;
using ACadSharp.Tables;
using CSMath;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;
using Xunit;

namespace MyCAD.CSharp.Tests;

public sealed class CadTextPreviewTests
{
    [Theory]
    [InlineData(".dxf")]
    [InlineData(".dwg")]
    public async Task OpensTextAndMultilineTextAsVisibleGlyphOutlines(string extension)
    {
        string path = Path.Combine(Path.GetTempPath(), $"mycad-text-{Guid.NewGuid():N}{extension}");
        try
        {
            var drawing = new CadDocument(ACadVersion.AC1027);
            drawing.Entities.Add(new TextEntity("AØ6")
            {
                InsertPoint = new XYZ(10, 20, 0), Height = 2.5, Rotation = Math.PI / 2
            });
            drawing.Entities.Add(new MText(@"Цех/Chi tiết\PBEND 90°")
            {
                InsertPoint = new XYZ(10, 40, 3), Height = 2, RectangleWidth = 35
            });
            if (extension == ".dwg")
                DwgWriter.Write(path, drawing);
            else
                DxfWriter.Write(path, drawing);

            var loaded = await ParallelFileLoader.LoadCadAsync(path);
            Assert.Equal(2, loaded.Items.Count);
            var text = Assert.Single(loaded.Items.Where(item => item.Type == "TEXT")).Mesh;
            var multiline = Assert.Single(loaded.Items.Where(item => item.Type == "MTEXT")).Mesh;
            Assert.True(text.Edges.Length > 8);
            Assert.True(multiline.Edges.Length > text.Edges.Length);
            Assert.True(text.IsAnnotation);
            Assert.True(multiline.IsAnnotation);
            Assert.NotEmpty(multiline.Triangles);
            Assert.InRange(text.Vertices[0], 6, 11);
            Assert.All(multiline.Vertices.Where((_, index) => index % 3 == 2), z => Assert.Equal(3f, z));

            using var model = new GsModelCLI(GsModelRenderType.Main);
            model.AddMeshesBatch([text, multiline]);
            using var view = new GsViewCLI(IntPtr.Zero, 400, 300);
            view.AttachModel(model);
            view.SetVisualStyle(GsVisualStyle.Wireframe2D);
            view.Render();
            Assert.Equal(2, model.Count);
            Assert.True(view.GetExtents(out var minimum, out var maximum) && maximum.Y > minimum.Y);
            model.AddMeshesBatch(Enumerable.Repeat(multiline, 62).ToArray());
            view.Render();
            Assert.Equal(64, model.Count);
        }
        finally
        {
            if (File.Exists(path)) File.Delete(path);
        }
    }

    [Fact]
    public void CommandMultilineAnnotationProducesGlyphsAndParagraphs()
    {
        var location = new Vec3CLI { X = 10, Y = 20, Z = 4 };
        var singleLine = CadTextMesh.ForEntity(new AcDbMTextCLI(location, "Đường kính Ø12", 3, 35));
        var multiline = CadTextMesh.ForEntity(new AcDbMTextCLI(location, @"Đường kính Ø12\PTolerance ±0.1", 3, 35));
        Assert.True(singleLine.Edges.Length > 8);
        Assert.NotEmpty(singleLine.Triangles);
        Assert.True(multiline.Edges.Length > singleLine.Edges.Length);
        Assert.True(multiline.Vertices.Where((_, index) => index % 3 == 1).Min() <
                    singleLine.Vertices.Where((_, index) => index % 3 == 1).Min());
    }

    [Fact]
    public void CyrillicGlyphHasFilledStrokesAndAnOpenCounter()
    {
        var mesh = CadTextMesh.ForText(new TextEntity("О") { Height = 10 }, point => point);
        Assert.NotEmpty(mesh.Triangles);
        var xs = mesh.Vertices.Where((_, index) => index % 3 == 0).ToArray();
        var ys = mesh.Vertices.Where((_, index) => index % 3 == 1).ToArray();
        float centerX = (xs.Min() + xs.Max()) / 2;
        float centerY = (ys.Min() + ys.Max()) / 2;
        float triangleArea = 0;
        for (int i = 0; i < mesh.Triangles.Length; i += 3)
        {
            int a = mesh.Triangles[i], b = mesh.Triangles[i + 1], c = mesh.Triangles[i + 2];
            float cross = Cross(a, b, xs[c], ys[c]);
            triangleArea += Math.Abs(cross) / 2;
            if (Math.Abs(cross) < 1e-6f) continue;
            float ab = Cross(a, b, centerX, centerY);
            float bc = Cross(b, c, centerX, centerY);
            float ca = Cross(c, a, centerX, centerY);
            Assert.False((ab >= 0 && bc >= 0 && ca >= 0) || (ab <= 0 && bc <= 0 && ca <= 0));
        }
        Assert.InRange(triangleArea, 7f, 50f);

        float Cross(int a, int b, float x, float y) => (xs[b] - xs[a]) * (y - ys[a]) - (ys[b] - ys[a]) * (x - xs[a]);
    }

    [Fact]
    public void MultilineTextUsesDrawingLineSpacing()
    {
        var annotation = new MText(@"ЦЕХ\PЦЕХ\PЦЕХ") { Height = 3, LineSpacing = 1 };
        var normal = CadTextMesh.ForMultiline(annotation, point => point);
        annotation.LineSpacing = 0.8;
        var compact = CadTextMesh.ForMultiline(annotation, point => point);
        Assert.InRange(YRange(normal) - YRange(compact), 1.9f, 2.1f);

        static float YRange(CadMeshCLI mesh)
        {
            var y = mesh.Vertices.Where((_, index) => index % 3 == 1).ToArray();
            return y.Max() - y.Min();
        }
    }

    [Fact]
    public void TextUsesInstalledDrawingFontAndWidthFactor()
    {
        var annotation = new TextEntity("iiiiii") { Height = 3 };
        var fallback = CadTextMesh.ForText(annotation, point => point);
        annotation.Style = new TextStyle("Courier") { Filename = "cour.ttf" };
        var courier = CadTextMesh.ForText(annotation, point => point);
        Assert.True(Width(courier) > Width(fallback) * 1.25f);

        annotation.WidthFactor = 0.5;
        var condensed = CadTextMesh.ForText(annotation, point => point);
        Assert.InRange(Width(condensed) / Width(courier), 0.49f, 0.51f);

        static float Width(CadMeshCLI mesh)
        {
            var x = mesh.Vertices.Where((_, index) => index % 3 == 0).ToArray();
            return x.Max() - x.Min();
        }
    }
}
