using System;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;
using Xunit;

namespace MyCAD.CSharp.Tests;
public class GsViewModelSharingTests
{
    private static Vec3CLI V(float x, float y, float z) => new Vec3CLI { X = x, Y = y, Z = z };

    [Fact]
    public void SharedModel_IsVectorizedOnce_And_HighlightVisibleInAllViews()
    {
        using var model = new GsModelCLI(GsModelRenderType.Main);
        using var viewA = new GsViewCLI(IntPtr.Zero, 800, 600);
        using var viewB = new GsViewCLI(IntPtr.Zero, 400, 300);
        viewA.AttachModel(model);
        viewB.AttachModel(model);

        var box = CadCoreCLI.GenerateBox(10, 10, 10);
        Assert.Equal(0, model.AddMesh(box, 0, 0, 0));
        Assert.Equal(1, model.AddMesh(box, 50, 0, 0));
        Assert.Equal(2, model.Count);

        model.Highlight(1, true);
        Assert.Equal(1, viewA.GetSelectedIndex());
        Assert.Equal(1, viewB.GetSelectedIndex());

        Assert.True(model.GetExtents(out var mn, out var mx));
        Assert.True(mx.X - mn.X > 55f);

        model.Hide(1, true);
        Assert.True(model.GetExtents(out _, out mx));
        Assert.True(mx.X < 20f);
        model.Hide(1, false);

        // Huy view A khong anh huong model va view B
        viewA.Dispose();
        Assert.Equal(2, model.Count);
        viewB.ZoomExtents();
        viewB.GetLodStats(out int l0, out int l1, out int l2, out int l3);
        Assert.Equal(2, l0 + l1 + l2 + l3);
    }

    [Fact]
    public void LargeLayerVisibilityUpdateKeepsSharedViewsAndIndividualHidesInSync()
    {
        const int layerSize = 10_000;
        var layers = new LayerManager();
        layers.AddOrUpdate("Roads", 7).IsOff = true;
        layers.AddOrUpdate("Contours", 7).IsFrozen = true;
        layers.AddOrUpdate("0", 7).IsLocked = true;
        var nodeLayers = Enumerable.Repeat("roads", layerSize)
            .Concat(Enumerable.Repeat("CONTOURS", layerSize))
            .Concat(Enumerable.Repeat("0", layerSize)).ToArray();
        var individuallyHidden = new HashSet<int> { nodeLayers.Length - 1 };

        using var model = new GsModelCLI(GsModelRenderType.Main);
        using var viewA = new GsViewCLI(IntPtr.Zero, 400, 300);
        using var viewB = new GsViewCLI(IntPtr.Zero, 400, 300);
        viewA.AttachModel(model);
        viewB.AttachModel(model);
        var shortLine = Line(10);
        var longLine = Line(200);
        var meshes = Enumerable.Repeat(longLine, layerSize * 2)
            .Concat(Enumerable.Repeat(shortLine, layerSize - 1)).Append(longLine).ToArray();
        model.AddMeshesBatch(meshes);
        model.Highlight(0, true);
        model.Highlight(layerSize * 2, true);
        viewA.Render();
        viewB.Render();
        Assert.True(viewA.GetExtents(out _, out var before) && before.X == 200f);

        byte[] mask = layers.BuildHiddenNodeMask(nodeLayers, individuallyHidden);
        Assert.Equal(layerSize * 2 + 1, model.ApplyHiddenMask(mask));
        Assert.Equal(0, model.ApplyHiddenMask(mask));
        viewA.Render();
        viewB.Render();
        Assert.True(viewA.GetExtents(out _, out var afterA) && afterA.X == 10f);
        Assert.True(viewB.GetExtents(out _, out var afterB) && afterB.X == 10f);
        Assert.Equal(new[] { layerSize * 2 }, viewB.GetSelectedIndices());

        layers.AllLayersOn();
        layers.ThawAllLayers();
        mask = layers.BuildHiddenNodeMask(nodeLayers, individuallyHidden);
        Assert.Equal(layerSize * 2, model.ApplyHiddenMask(mask));
        Assert.Equal(1, mask[^1]);
        Assert.True(viewB.GetExtents(out _, out var restored) && restored.X == 200f);
        Assert.Equal(nodeLayers.Length, model.Count);

        layers.TurnOffLayers(["0"]);
        mask = layers.BuildHiddenNodeMask(nodeLayers, individuallyHidden);
        Assert.Equal(layerSize - 1, model.ApplyHiddenMask(mask));

        static CadMeshCLI Line(float end) => new()
        {
            Vertices = [0, 0, 0, end, 0, 0],
            Edges = [0, 1]
        };
    }

    [Fact]
    public void TopParallelView_WindowAndCrossingSelection_Work()
    {
        using var view = new GsViewCLI(IntPtr.Zero, 800, 600);
        var box = CadCoreCLI.GenerateBox(10, 10, 10);
        view.AddMesh(box, 0, 0, 0);
        view.AddMesh(box, 50, 0, 0);
        view.SetViewPreset(GsViewPreset.Top);
        view.IsPerspective = false;
        view.ZoomExtents();

        view.GetCamera(out float yaw, out float pitch);
        Assert.InRange(pitch, 89.9f, 90.1f);
        view.GetView(out _, out _, out var up, out _, out _, out bool persp);
        Assert.False(persp);
        Assert.InRange(up.Y, 0.99f, 1.01f);   // Top view: +Y huong len

        Assert.Equal(-1, view.GetSelectedIndex());

        // Tam hai hop tren man hinh
        Assert.True(view.WorldToScreen(BoxCenter(box, 0), out float ax, out float ay));
        Assert.True(view.WorldToScreen(BoxCenter(box, 50), out float bx, out float by));
        Assert.True(bx > ax);                  // +X sang phai

        Assert.Equal(0, view.PickAt((int)ax, (int)ay));
        Assert.Equal(1, view.PickAt((int)bx, (int)by));

        // Window trai->phai chi bao tron hop A
        Assert.True(view.WorldToScreen(BoxMin(box, 0), out float x0, out float y0));
        Assert.True(view.WorldToScreen(BoxMax(box, 0), out float x1, out float y1));
        int n = view.Select((int)Math.Min(x0, x1) - 3, (int)Math.Min(y0, y1) - 3,
                            (int)Math.Max(x0, x1) + 3, (int)Math.Max(y0, y1) + 3, GsSelectionMode.Auto, false);
        Assert.Equal(1, n);
        Assert.Equal(new[] { 0 }, view.GetSelectedIndices());

        // Crossing phai->trai cat ngang ca hai hop
        n = view.Select((int)bx + 100, (int)ay - 2, (int)ax, (int)ay + 2, GsSelectionMode.Auto, false);
        Assert.Equal(2, n);
        Assert.Equal(2, view.SelectedCount);

        view.ClearSelection();
        Assert.Equal(0, view.SelectedCount);
    }

    [Fact]
    public void SetView_GetView_And_Matrix_RoundTrip()
    {
        using var view = new GsViewCLI(IntPtr.Zero, 800, 600);
        view.SetView(V(0, -100, 0), V(0, 0, 0), V(0, 0, 1), 200, 150, false);
        view.GetView(out var pos, out var target, out var up, out float fw, out float fh, out bool persp);
        Assert.InRange(pos.Y, -100.01f, -99.99f);
        Assert.InRange(up.Z, 0.99f, 1.01f);
        Assert.InRange(fh, 149.9f, 150.1f);
        Assert.False(persp);

        // Goc toa do nam giua man hinh
        Assert.True(view.WorldToScreen(V(0, 0, 0), out float sx, out float sy));
        Assert.InRange(sx, 399f, 401f);
        Assert.InRange(sy, 299f, 301f);

        float[] m = view.GetMatrix(GsMatrixType.WorldToDevice);
        Assert.Equal(16, m.Length);

        // Zoom 2x quanh tam -> fieldHeight giam mot nua
        view.Zoom(2f);
        view.GetView(out _, out _, out _, out _, out float fh2, out _);
        Assert.InRange(fh2, 74.9f, 75.1f);
    }

    [Fact]
    public void OdaAlignedApi_Lens_RenderMode_Fence_ModelFlags_Work()
    {
        // Gia tri enum trung ODA 26.12
        Assert.Equal(0, (int)GsSelectionMode.Window);
        Assert.Equal(16, (int)GsSelectionMode.Point);
        Assert.Equal(0, (int)GsModelRenderType.Main);
        Assert.Equal(5, (int)GsModelRenderType.DirectTopmost);

        using var view = new GsViewCLI(IntPtr.Zero, 800, 600);
        var box = CadCoreCLI.GenerateBox(10, 10, 10);
        view.AddMesh(box, 0, 0, 0);
        view.AddMesh(box, 50, 0, 0);

        // Phoi canh theo lens (OdGsViewImpl: 50mm mac dinh)
        Assert.InRange(view.LensLength, 49.9f, 50.1f);
        float f50 = view.FocalLength;
        view.LensLength = 100f;
        Assert.InRange(view.FocalLength, f50 * 1.99f, f50 * 2.01f);
        view.LensLength = 50f;

        view.RenderMode = GsRenderMode.FlatShadedWithWireframe;
        Assert.Equal(GsRenderMode.FlatShadedWithWireframe, view.RenderMode);
        view.SetVisualStyle(GsVisualStyle.Wireframe);
        Assert.Equal(GsRenderMode.Wireframe, view.RenderMode);
        view.SetVisualStyle(GsVisualStyle.ShadedWithEdges);

        view.SetViewPreset(GsViewPreset.Top);
        view.IsPerspective = false;
        view.ZoomExtents();
        Assert.True(view.WorldToScreen(BoxCenter(box, 0), out float ax, out float ay));
        Assert.True(view.WorldToScreen(BoxCenter(box, 50), out float bx, out float by));

        // kFence: duong noi tam 2 hop cat ca 2
        int n = view.SelectPoints(new[] { (int)ax, (int)ay, (int)bx, (int)by }, GsSelectionMode.Fence, false);
        Assert.Equal(2, n);

        // pointInView / getNumPixelsInUnitSquare
        Assert.True(view.PointInView(BoxCenter(box, 0)));
        Assert.False(view.PointInView(V(1e6f, 0, 0)));
        Assert.True(view.GetNumPixelsInUnitSquare(V(0, 0, 0)) > 0f);

        // zoomExtents(min,max) chi hop 2
        view.ZoomExtents(BoxMin(box, 50), BoxMax(box, 50));
        view.GetView(out _, out var target, out _, out _, out float fh, out _);
        Assert.InRange(target.X, 49f, 51f);
        Assert.True(fh < 20f);

        // Model overlay: kDirectTopmost, khong tinh extents, khong chon duoc
        using var overlay = new GsModelCLI(GsModelRenderType.DirectTopmost);
        overlay.AddMesh(box, 5000, 5000, 0);
        overlay.SetViewExtentsCalculation(false);
        overlay.Selectable = false;
        overlay.RenderModeOverride = GsRenderMode.Optimized2D;
        Assert.Equal(GsRenderMode.Optimized2D, overlay.RenderModeOverride);
        view.AddModel(overlay);
        view.ZoomExtents();
        view.GetView(out _, out target, out _, out _, out _, out _);
        Assert.True(target.X < 100f);   // overlay o (5000,5000) khong keo zoom extents
        view.EraseModel(overlay);
    }

    [Fact]
    public void ParallelBatchAdd_And_CachedExtents_Work_O1()
    {
        using var model = new GsModelCLI(GsModelRenderType.Main);
        var box = CadCoreCLI.GenerateBox(10f, 10f, 10f);
        var batch = new CadMeshCLI[100];
        for (int i = 0; i < batch.Length; i++) batch[i] = box;

        int[] indices = model.AddMeshesBatch(batch);
        Assert.Equal(100, indices.Length);
        Assert.Equal(100, model.Count);

        using var view = new GsViewCLI(IntPtr.Zero, 400, 300);
        view.AttachModel(model);
        view.Render();

        Assert.True(view.GetExtents(out var mn, out var mx));
        Assert.True(mx.X > mn.X && mx.Y > mn.Y && mx.Z > mn.Z);
    }

    [Fact]
    public void Database_SymbolTables_NOD_SysVars_And_Transaction_Work()
    {
        var db = new AcDbDatabaseCLI();
        Assert.True(db.LayerTable.Has("0"));
        Assert.True(db.BlockTable.Has("*Model_Space"));
        Assert.True(db.BlockTable.Has("*Paper_Space"));
        Assert.True(db.LinetypeTable.Has("Continuous"));
        Assert.True(db.TextStyleTable.Has("Standard"));
        Assert.True(db.DimStyleTable.Has("Standard"));
        Assert.True(db.ViewportTable.Has("*ACTIVE"));
        Assert.True(db.UcsTable.Has("WCS"));
        Assert.True(db.RegAppTable.Has("ACAD"));

        Assert.True(db.NamedObjectsDictionary.Has("ACAD_GROUP"));
        Assert.True(db.NamedObjectsDictionary.Has("ACAD_LAYOUT"));
        Assert.True(db.NamedObjectsDictionary.Has("ACAD_VISUALSTYLE"));

        Assert.Equal("0", db.Clayer);
        db.LayerTable.Add(new AcDbLayerTableRecordCLI("WALLS", 1));
        db.Clayer = "WALLS";
        Assert.Equal("WALLS", db.Clayer);

        using (var tr = db.StartTransaction())
        {
            db.AddEntity(new AcDbLineCLI(V(0, 0, 0), V(10, 0, 0)));
            Assert.Single(db.Entities);
            tr.Abort();
        }
        Assert.Empty(db.Entities);
    }

    private static (Vec3CLI Min, Vec3CLI Max) LocalBounds(CadMeshCLI mesh)
    {
        var v = mesh.Vertices;
        var mn = V(v[0], v[1], v[2]);
        var mx = mn;
        for (int i = 0; i < v.Length; i += 3)
        {
            mn = V(Math.Min(mn.X, v[i]), Math.Min(mn.Y, v[i + 1]), Math.Min(mn.Z, v[i + 2]));
            mx = V(Math.Max(mx.X, v[i]), Math.Max(mx.Y, v[i + 1]), Math.Max(mx.Z, v[i + 2]));
        }
        return (mn, mx);
    }

    private static Vec3CLI BoxMin(CadMeshCLI mesh, float ox) { var b = LocalBounds(mesh); return V(b.Min.X + ox, b.Min.Y, b.Min.Z); }
    private static Vec3CLI BoxMax(CadMeshCLI mesh, float ox) { var b = LocalBounds(mesh); return V(b.Max.X + ox, b.Max.Y, b.Max.Z); }
    private static Vec3CLI BoxCenter(CadMeshCLI mesh, float ox)
    {
        var b = LocalBounds(mesh);
        return V((b.Min.X + b.Max.X) * 0.5f + ox, (b.Min.Y + b.Max.Y) * 0.5f, b.Max.Z);
    }
}
