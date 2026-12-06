using System;
using System.Diagnostics;
using MyCAD.NativeCLI;
using Xunit;

namespace MyCAD.CSharp.Tests;

public class NativeCliAndBitmapTests
{
    [Fact]
    public void CadCoreCLI_Version_And_Primitives_Work()
    {
        string ver = CadCoreCLI.GetVersion();
        Assert.Contains("MyCAD C++ Core", ver);

        var box = CadCoreCLI.GenerateBox(100, 50, 20);
        Assert.True(box.Vertices.Length >= 24);
        Assert.True(box.Triangles.Length >= 36);
        Assert.True(box.Edges.Length >= 24);

        var cyl = CadCoreCLI.GenerateCylinder(25, 80, 32);
        Assert.True(cyl.Vertices.Length > 0);

        var sph = CadCoreCLI.GenerateSphere(30, 16, 24);
        Assert.True(sph.Vertices.Length > 0);
    }

    [Fact]
    public void CadCoreCLI_RaycastMesh_HitsBox()
    {
        var box = CadCoreCLI.GenerateBox(10, 10, 10);
        var hit = CadCoreCLI.RaycastMesh(
            new Vec3CLI { X = 0, Y = 0, Z = 50 },
            new Vec3CLI { X = 0, Y = 0, Z = -1 },
            new Vec3CLI { X = 0, Y = 0, Z = 0 },
            box.Vertices,
            box.Triangles,
            box.Bounds);

        Assert.True(hit.Hit);
        Assert.InRange(hit.HitPoint.Z, 4.9f, 5.1f);
    }

    [Fact]
    public void RenderIsometricPreviewBgra_100kEdges_ProducesNonEmptyBitmapFast()
    {
        const int edgeCount = 100_000;
        var edges = new float[edgeCount * 6];
        for (int i = 0; i < edgeCount; i++)
        {
            float x = (i % 100) * 2.0f;
            float y = (i / 100) * 2.0f;
            edges[i * 6 + 0] = x;
            edges[i * 6 + 1] = y;
            edges[i * 6 + 2] = 0;
            edges[i * 6 + 3] = x + 1.5f;
            edges[i * 6 + 4] = y + 1.5f;
            edges[i * 6 + 5] = 5.0f;
        }

        const uint bg = 0xFFFCFDFFu;
        const uint ink = 0xFF1E2D41u;

        var sw = Stopwatch.StartNew();
        byte[] bgra = CadCoreCLI.RenderIsometricPreviewBgra(800, 600, edges, bg, ink, maxEdgesLod: 100_000);
        sw.Stop();

        Assert.Equal(800 * 600 * 4, bgra.Length);

        // Verify ink pixels were actually rasterized onto the bitmap
        int inkPixels = 0;
        for (int i = 0; i < bgra.Length; i += 4)
        {
            uint px = (uint)(bgra[i] | (bgra[i + 1] << 8) | (bgra[i + 2] << 16) | (bgra[i + 3] << 24));
            if (px == ink) inkPixels++;
        }
        Assert.True(inkPixels > 100, $"Expected >100 rasterized ink pixels, got {inkPixels}");
        Assert.True(sw.ElapsedMilliseconds < 2000, $"Bitmap rasterization too slow: {sw.ElapsedMilliseconds} ms");
    }

    [Fact]
    public void GsViewCLI_Create_SetMesh_Preset_And_Destroy_Works()
    {
        using var gs = new GsViewCLI(IntPtr.Zero, 640, 480);
        Assert.NotEqual(IntPtr.Zero, gs.Hwnd);

        var box = CadCoreCLI.GenerateBox(50, 30, 20);
        gs.SetMesh(box);
        gs.AddMesh(box, 60, 0, 0);
        gs.SetVisualStyle(GsVisualStyle.Wireframe2D);
        gs.SetVisualStyle(GsVisualStyle.Hidden);
        gs.SetVisualStyle(GsVisualStyle.Conceptual);
        gs.SetVisualStyle(GsVisualStyle.XRay);
        gs.SetVisualStyle(GsVisualStyle.Realistic);
        gs.SetVisualStyle(GsVisualStyle.ShadedWithEdges);
        gs.SetSelectionMode(true);
        gs.SetSelectionMode(false);
        gs.SetCamera(60.0f, 25.0f);
        gs.GetCamera(out float yaw, out float pitch);
        Assert.InRange(yaw, 59.9f, 60.1f);
        Assert.InRange(pitch, 24.9f, 25.1f);

        gs.SetViewPreset(GsViewPreset.Top);
        gs.SetViewPreset(GsViewPreset.Front);
        gs.SetViewPreset(GsViewPreset.Isometric);
        gs.ZoomExtents();
        gs.Resize(800, 600);
        gs.Clear();

        // Test C++ 4-tier Auto LOD & Stats
        var sph = CadCoreCLI.GenerateSphere(40, 24, 36);
        gs.SetMesh(sph);
        gs.SetAutoLod(true);
        gs.SetLodDebugColors(true);
        gs.GetLodStats(out int l0, out int l1, out int l2, out int l3);
        Assert.Equal(1, l0 + l1 + l2 + l3);

        var lod = CadCoreCLI.ClusterMeshLOD(sph, 15.0f);
        Assert.True(lod.Triangles.Length > 0);
        Assert.True(lod.Triangles.Length <= sph.Triangles.Length);

        // Test 3D Selection (SetSelectedIndex / GetSelectedIndex / PickAt)
        gs.SetSelectedIndex(0);
        Assert.Equal(0, gs.GetSelectedIndex());
        gs.SetSelectedIndex(-1);
        Assert.Equal(-1, gs.GetSelectedIndex());
        int picked = gs.PickAt(400, 300); // center of 800x600 viewport where sphere is centered
        Assert.Equal(0, picked);
    }

    [Fact]
    public void AcDbEntities_And_Database_Work_Matching_AutoCAD()
    {
        var db = new AcDbDatabaseCLI();
        var line = new AcDbLineCLI(new Vec3CLI { X = 0, Y = 0, Z = 0 }, new Vec3CLI { X = 30, Y = 40, Z = 0 });
        Assert.InRange(line.Length, 49.99, 50.01);
        long hLine = db.AddEntity(line);
        Assert.Same(line, db.FindByHandle(hLine));

        var circle = new AcDbCircleCLI(new Vec3CLI(), 25);
        var arc = new AcDbArcCLI(new Vec3CLI(), 20, 0, Math.PI);
        var pl = new AcDbPolylineCLI(true);
        pl.Vertices.Add(new PolylineVertexCLI { X = 0, Y = 0 });
        pl.Vertices.Add(new PolylineVertexCLI { X = 10, Y = 0 });
        pl.Vertices.Add(new PolylineVertexCLI { X = 10, Y = 10 });
        var pl3d = new AcDb3dPolylineCLI(false);
        pl3d.Points.Add(new Vec3CLI { X = 0, Y = 0, Z = 0 });
        pl3d.Points.Add(new Vec3CLI { X = 0, Y = 0, Z = 10 });
        var ell = new AcDbEllipseCLI(new Vec3CLI(), 30, 15);
        var spl = new AcDbSplineCLI();
        spl.ControlPoints.Add(new Vec3CLI { X = 0, Y = 0, Z = 0 });
        spl.ControlPoints.Add(new Vec3CLI { X = 10, Y = 20, Z = 0 });
        var pt = new AcDbPointCLI(new Vec3CLI { X = 5, Y = 5, Z = 0 });
        var txt = new AcDbTextCLI(new Vec3CLI(), "PLATE", 3.5);
        var mtxt = new AcDbMTextCLI(new Vec3CLI(), "NOTES", 3.5, 50);
        var cone = AcDb3dSolidCLI.CreateCone(20, 50, 24);
        var wedge = AcDb3dSolidCLI.CreateWedge(40, 20, 30);
        var pyr = AcDb3dSolidCLI.CreatePyramid(30, 40);
        var tor = AcDb3dSolidCLI.CreateTorus(25, 8, 24, 12);
        var dim = new AcDbDimensionCLI("Aligned", new Vec3CLI(), new Vec3CLI { X = 50, Y = 0, Z = 0 }, new Vec3CLI { X = 25, Y = 15, Z = 0 }, "50");
        var tbl = new AcDbTableCLI(new Vec3CLI(), "BOM", 4, 3);

        AcDbEntityCLI[] all = { circle, arc, pl, pl3d, ell, spl, pt, txt, mtxt, cone, wedge, pyr, tor, dim, tbl };
        foreach (var e in all)
        {
            db.AddEntity(e);
            Assert.True(e.ToMesh().Vertices.Length > 0);
        }

        db.DefineBlock("BLK1", new AcDbEntityCLI[] { line, circle });
        Assert.True(db.HasBlock("BLK1"));
        var blkRef = new AcDbBlockReferenceCLI("BLK1", new Vec3CLI { X = 10, Y = 10, Z = 0 });
        db.AddEntity(blkRef);
        Assert.True(db.EraseEntity(hLine));
        Assert.Null(db.FindByHandle(hLine));
    }

    private sealed class TestModelReactor : AcGsModelReactorCLI
    {
        public int AddedCount;
        public int ModifiedCount;
        public int ErasedCount;
        public int DestroyedCount;

        public override bool OnAdded(AcGsModelCLI model, AcGiDrawableCLI added, AcGiDrawableCLI parent)
        {
            AddedCount++;
            return true;
        }

        public override bool OnModified(AcGsModelCLI model, AcGiDrawableCLI modified, AcGiDrawableCLI parent)
        {
            ModifiedCount++;
            return true;
        }

        public override bool OnErased(AcGsModelCLI model, AcGiDrawableCLI erased, AcGiDrawableCLI parent)
        {
            ErasedCount++;
            return true;
        }

        public override void OnDestroyed(AcGsModelCLI model)
        {
            DestroyedCount++;
        }
    }

    [Fact]
    public void AcGs_And_AcGi_ViewSystem_Work_EndToEnd()
    {
        // 1. Graphics Interface (AcGi*)
        var db = new AcDbDatabaseCLI();
        var ctx = new AcGiContextCLI(db);
        Assert.Same(db, ctx.Database);

        var vs = new AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI.ShadedWithEdges);
        Assert.Equal(GsVisualStyle.ShadedWithEdges, vs.ToGsVisualStyle());

        var wd = new AcGiWorldDrawCLI(ctx);
        wd.SubEntityTraits.Color = 3;
        wd.SubEntityTraits.Layer = "SOLID";
        wd.Geometry.Circle(new Vec3CLI(), 20.0, new Vec3CLI { X = 0, Y = 0, Z = 1 });
        wd.Geometry.Polyline(new[]
        {
            new Vec3CLI { X = 0, Y = 0, Z = 0 },
            new Vec3CLI { X = 50, Y = 0, Z = 0 }
        }, new Vec3CLI { X = 0, Y = 0, Z = 1 }, IntPtr.Zero);
        var giMesh = wd.BuildCompositeMesh();
        Assert.True(giMesh.Vertices.Length > 0);
        Assert.True(giMesh.Edges.Length > 0);

        var vpDraw = new AcGiViewportDrawCLI(1, new Vec3CLI { X = 1, Y = -1, Z = 1 }, ctx);
        vpDraw.Geometry.PolylineEye(new[] { new Vec3CLI(), new Vec3CLI { X = 10, Y = 10, Z = 0 } });
        vpDraw.Geometry.PolylineDc(new[] { new Vec3CLI(), new Vec3CLI { X = 100, Y = 100, Z = 0 } });
        Assert.Equal(1, vpDraw.Geometry.EyePolylineCount);
        Assert.Equal(1, vpDraw.Geometry.DcPolylineCount);

        // 2. Graphics System (AcGs*)
        using var mgr = new AcGsManagerCLI();
        var device = mgr.CreateAutoCADDevice(IntPtr.Zero, 800, 600);
        var model = mgr.CreateAutoCADModel(AcGsRenderTypeCLI.Main);
        var reactor = new TestModelReactor();
        model.AddModelReactor(reactor);

        using var nativeView = new GsViewCLI(IntPtr.Zero, 800, 600);
        var gsView = mgr.CreateAutoCADView(device, nativeView);
        mgr.SetCurrentAcGsView(1, gsView);
        Assert.Same(gsView, mgr.GetCurrentAcGsView(1));

        var box = AcDb3dSolidCLI.CreateBox(60, 40, 30);
        var gsDrawable = new AcGsDrawableCLI(box);
        Assert.True(gsView.Add(gsDrawable, model));
        Assert.Equal(1, reactor.AddedCount);
        Assert.Equal(1, model.NodeCount);
        Assert.NotNull(gsDrawable.GsNode);

        gsView.VisualStyle = new AcGiVisualStyleCLI(AcGiVisualStyleTypeCLI.Conceptual);
        gsView.Update();
        Assert.False(gsView.IsInvalid);
        Assert.True(gsView.HasValidExtents);

        var ext = gsView.GetExtents();
        Assert.True(ext.Size.X > 59.0f);

        // AcGsViewTransform matrix & ray math
        var xform = gsView.ViewTransform;
        Assert.Equal(16, xform.GetViewingMatrix().Length);
        Assert.Equal(16, xform.GetProjectionMatrix().Length);
        Assert.Equal(16, xform.GetScreenMatrix().Length);
        Assert.Equal(16, xform.GetWorldToDeviceMatrix().Length);

        var scr = xform.WorldToScreen(new Vec3CLI { X = 0, Y = 0, Z = 0 });
        Assert.InRange(scr.X, 399.0f, 401.0f);
        Assert.InRange(scr.Y, 299.0f, 301.0f);

        xform.ScreenToWorldRay(400, 300, out Vec3CLI rayOrigin, out Vec3CLI rayDir);
        Assert.True(Math.Abs(rayDir.X) + Math.Abs(rayDir.Y) + Math.Abs(rayDir.Z) > 0.5f);

        gsView.ZoomExtents();
        Assert.Equal(0, gsView.PickAt(400, 300));

        model.OnModified(gsDrawable, null);
        Assert.Equal(1, reactor.ModifiedCount);

        Assert.True(gsView.Erase(gsDrawable));
        Assert.Equal(1, reactor.ErasedCount);

        mgr.DestroyAutoCADModel(model);
        Assert.Equal(1, reactor.DestroyedCount);
    }

    [Fact]
    public void ExtendedAutoCADEntities_AllCategories_Work()
    {
        var db = new AcDbDatabaseCLI();
        var wd = new AcGiWorldDrawCLI();

        var p0 = new Vec3CLI { X = 0, Y = 0, Z = 0 };
        var p1 = new Vec3CLI { X = 20, Y = 0, Z = 0 };
        var p2 = new Vec3CLI { X = 20, Y = 20, Z = 0 };
        var p3 = new Vec3CLI { X = 0, Y = 20, Z = 0 };

        var pl2d = new AcDb2dPolylineCLI(true);
        pl2d.Vertices.Add(p0);
        pl2d.Vertices.Add(p1);
        pl2d.Vertices.Add(p2);

        var region = new AcDbRegionCLI();
        region.Boundary.Add(p0);
        region.Boundary.Add(p1);
        region.Boundary.Add(p2);

        var subD = new AcDbSubDMeshCLI();
        subD.Vertices.Add(p0); subD.Vertices.Add(p1); subD.Vertices.Add(p2); subD.Vertices.Add(p3);
        subD.FaceArray.Add(4); subD.FaceArray.Add(0); subD.FaceArray.Add(1); subD.FaceArray.Add(2); subD.FaceArray.Add(3);

        var polyMesh = new AcDbPolygonMeshCLI(2, 2);
        polyMesh.Vertices.Add(p0); polyMesh.Vertices.Add(p1); polyMesh.Vertices.Add(p3); polyMesh.Vertices.Add(p2);

        var polyFace = new AcDbPolyFaceMeshCLI();
        polyFace.Vertices.Add(p0); polyFace.Vertices.Add(p1); polyFace.Vertices.Add(p2);
        polyFace.Faces.Add(3); polyFace.Faces.Add(0); polyFace.Faces.Add(1); polyFace.Faces.Add(2);

        var leader = new AcDbLeaderCLI();
        leader.Vertices.Add(p0); leader.Vertices.Add(p2);

        var hatch = new AcDbHatchCLI("ANSI31");
        hatch.BoundaryLoop.Add(p0); hatch.BoundaryLoop.Add(p1); hatch.BoundaryLoop.Add(p2); hatch.BoundaryLoop.Add(p3);

        var mline = new AcDbMlineCLI(2.0);
        mline.Vertices.Add(p0); mline.Vertices.Add(p1);

        var pc = new AcDbPointCloudExCLI("scan.rcp");
        pc.Points.Add(p0); pc.Points.Add(p1);

        AcDbEntityCLI[] entities =
        {
            new AcDbRayCLI(p0, new Vec3CLI { X = 1, Y = 0, Z = 0 }),
            new AcDbXlineCLI(p0, new Vec3CLI { X = 0, Y = 1, Z = 0 }),
            new AcDbSolidCLI(p0, p1, p3, p2),
            new AcDbTraceCLI(p0, p1, p3, p2),
            new AcDbFaceCLI(p0, p1, p2, p3),
            new AcDbShapeCLI(p0, "BOX", 5.0),
            pl2d,
            new AcDbHelixCLI(p0, 10, 5, 3, 30),
            new AcDbBodyCLI("CustomBody", null),
            region,
            new AcDbPlaneSurfaceCLI(p0, 20, 10),
            new AcDbExtrudedSurfaceCLI(10, 10, 20),
            new AcDbRevolvedSurfaceCLI(10, 20, 16),
            new AcDbSweptSurfaceCLI(5, 30),
            new AcDbLoftedSurfaceCLI(12, 6, 20),
            new AcDbNurbSurfaceCLI(4, 4, 20),
            subD,
            polyMesh,
            polyFace,
            new AcDbAttributeDefinitionCLI(p0, "PART", "Enter part", "P1", 3.5),
            new AcDbAttributeCLI(p0, "PART", "P1", 3.5),
            leader,
            new AcDbMLeaderCLI(p0, p2, "NOTE"),
            new AcDbFcfCLI(p0, "0.05|A|B", 3.5),
            new AcDbRotatedDimensionCLI(0.0, p0, p1, p2, "20"),
            new AcDbAlignedDimensionCLI(p0, p1, p2, "20"),
            new AcDb2LineAngularDimensionCLI(p0, p1, p2, "90"),
            new AcDb3PointAngularDimensionCLI(p0, p1, p3, p2, "90"),
            new AcDbRadialDimensionCLI(p0, p1, "R20"),
            new AcDbDiametricDimensionCLI(p0, p1, "D20"),
            new AcDbOrdinateDimensionCLI(true, p0, p2, "20"),
            new AcDbArcDimensionCLI(p0, p1, p3, p2, "31.4"),
            new AcDbMInsertBlockCLI("BLK", p0, 2, 2, 15, 15),
            hatch,
            mline,
            new AcDbWipeoutCLI(p0, p2),
            new AcDbRasterImageCLI(p0, 50, 30, "logo.png"),
            new AcDbUnderlayReferenceCLI(p0, 100, 70, "plan.pdf", "PDF"),
            new AcDbOle2FrameCLI(p0, 40, 25),
            pc,
            new AcDbViewportCLI(p0, 100, 60),
            new AcDbViewBorderCLI(p0, 80, 50),
            new AcDbSectionCLI(p0, p1, 20),
            new AcDbSectionSymbolCLI(p0, p1, "A-A"),
            new AcDbCameraCLI(new Vec3CLI { X = 50, Y = -50, Z = 50 }, p0, 35.0),
            new AcDbLightCLI(new Vec3CLI { X = 0, Y = 0, Z = 50 }, "Point", 1.0),
            new AcDbGeoPositionMarkerCLI(p0, 5.0, "GPS"),
            new AcDbDetailSymbolCLI(p0, 12.0, "B"),
            new AcDbProxyEntityCLI("AecWall", "Architecture", p0, 15.0)
        };

        foreach (var e in entities)
        {
            long h = db.AddEntity(e);
            Assert.True(h > 0);
            var mesh = e.ToMesh();
            Assert.NotNull(mesh);
            Assert.True(mesh.Vertices.Length > 0, $"Empty mesh for {e.GetType().Name}");
            Assert.True(e.WorldDraw(wd));
        }
    }

    [Fact]
    public void ObjectARX_EntityMethods_And_SymbolTables_Work()
    {
        var db = new AcDbDatabaseCLI();
        var box1 = AcDb3dSolidCLI.CreateBox(20, 20, 20);
        var box2 = AcDb3dSolidCLI.CreateBox(10, 10, 10);
        long h1 = db.AddEntity(box1);
        long h2 = db.AddEntity(box2);

        // AcDbObject lifecycle & reactors
        Assert.True(box1.Audit());
        Assert.True(box1.DowngradeOpen());
        Assert.False(box1.IsWriteEnabled);
        Assert.True(box1.UpgradeOpen());
        Assert.True(box1.IsWriteEnabled);
        box1.AddPersistentReactor(999);
        Assert.Contains(999L, box1.PersistentReactorIds);
        box1.RemovePersistentReactor(999);
        Assert.DoesNotContain(999L, box1.PersistentReactorIds);
        box1.CreateExtensionDictionary();
        box1.ExtensionDictionary["META"] = 123;
        box1.ReleaseExtensionDictionary();
        Assert.Empty(box1.ExtensionDictionary);
        box1.Close();
        Assert.False(box1.IsNewObject);

        // AcDbEntity methods
        box1.Highlight();
        Assert.True(box1.IsHighlighted);
        box1.Unhighlight();
        Assert.False(box1.IsHighlighted);
        Assert.True(box1.GetGeomExtents().Size.X > 19.0f);
        Assert.Equal(3, box1.GetGripPoints().Length);
        Assert.Equal(3, box1.GetOsnapPoints().Length);
        Assert.NotEmpty(box1.IntersectWith(box2));
        Assert.Single(box1.Explode());

        // Symbol Tables & DBObjects
        var layerTable = new AcDbLayerTableCLI();
        Assert.True(layerTable.Has("0"));
        var wallsLayer = new AcDbLayerTableRecordCLI("WALLS", 1) { IsFrozen = false, IsLocked = true };
        Assert.True(layerTable.Add(wallsLayer));
        Assert.Same(wallsLayer, layerTable.GetAt("WALLS"));

        var dict = new AcDbDictionaryCLI();
        var xrec = new AcDbXrecordCLI();
        xrec.SetFromRbChain(new[] { new KeyValuePair<int, string>(1, "STEEL") });
        Assert.True(dict.SetAt("SPEC", xrec));
        Assert.Same(xrec, dict.GetAt("SPEC"));

        var group = new AcDbGroupCLI("FRAME");
        group.Append(h1);
        group.Append(h2);
        Assert.True(group.Has(h1));
        Assert.Equal(2, group.AllEntityIds.Count);
        Assert.True(group.Remove(h2));
        Assert.False(group.Has(h2));
    }
}
