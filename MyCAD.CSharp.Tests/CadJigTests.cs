using System;
using System.Collections.Generic;
using MyCAD.CSharp.Commands.Modify2D;
using MyCAD.CSharp.Presentation;
using MyCAD.NativeCLI;
using Xunit;

namespace MyCAD.CSharp.Tests;

public class CadJigTests
{
    private static Vec3CLI V(float x, float y, float z = 0) => new Vec3CLI { X = x, Y = y, Z = z };

    [Fact]
    public void LineJig_Sampler_ReturnsNoChange_WhenPointUnchanged()
    {
        var jig = new LineJig(V(0, 0, 0));
        var prompts = new JigPrompts { CursorPoint = V(100, 0, 0), HasCursorPoint = true };

        Assert.Equal(SamplerStatus.OK, jig.RunSampler(prompts));
        Assert.True(jig.RunUpdate());

        // Same cursor position -> SamplerStatus.NoChange
        Assert.Equal(SamplerStatus.NoChange, jig.RunSampler(prompts));

        // Moved cursor -> SamplerStatus.OK
        prompts.CursorPoint = V(100, 50, 0);
        Assert.Equal(SamplerStatus.OK, jig.RunSampler(prompts));
        Assert.True(jig.RunUpdate());

        var line = Assert.IsType<AcDbLineCLI>(jig.Entity);
        Assert.Equal(100f, line.EndPoint.X, 3);
        Assert.Equal(50f, line.EndPoint.Y, 3);
    }

    [Fact]
    public void CircleJig_UpdatesRadiusAndDiameterMode()
    {
        var jig = new CircleJig(V(10, 20, 0));
        var prompts = new JigPrompts { CursorPoint = V(60, 20, 0), HasCursorPoint = true };

        Assert.Equal(SamplerStatus.OK, jig.RunSampler(prompts));
        Assert.True(jig.RunUpdate());

        var circle = Assert.IsType<AcDbCircleCLI>(jig.Entity);
        Assert.Equal(50.0, circle.Radius, 3);

        jig.DiameterMode = true;
        prompts.CursorPoint = V(70, 20, 0);
        Assert.Equal(SamplerStatus.OK, jig.RunSampler(prompts));
        Assert.True(jig.RunUpdate());
        Assert.Equal(30.0, circle.Radius, 3);
    }

    [Fact]
    public void InteractiveSession_ParsesAutoCadCoordinatesAndDirectDistance()
    {
        var basePt = V(10, 20, 0);
        var cursorPt = V(50, 20, 0); // +X direction

        // Relative Cartesian: @30,-5
        Assert.True(InteractiveCommandSession.TryResolvePointInput("@30,-5", basePt, cursorPt, orthoEnabled: false, out var rel));
        Assert.Equal(40f, rel.X, 3);
        Assert.Equal(15f, rel.Y, 3);

        // Relative Polar: @100<90
        Assert.True(InteractiveCommandSession.TryResolvePointInput("@100<90", basePt, cursorPt, orthoEnabled: false, out var polar));
        Assert.Equal(10f, polar.X, 3);
        Assert.Equal(120f, polar.Y, 3);

        // Direct Distance Entry: 75 along cursor direction (+X)
        Assert.True(InteractiveCommandSession.TryResolvePointInput("75", basePt, cursorPt, orthoEnabled: false, out var dde));
        Assert.Equal(85f, dde.X, 3);
        Assert.Equal(20f, dde.Y, 3);

        // Ortho snap
        var ortho = InteractiveCommandSession.ApplyOrtho(V(0, 0, 0), V(80, 15, 0));
        Assert.Equal(80f, ortho.X, 3);
        Assert.Equal(0f, ortho.Y, 3);
    }

    [Fact]
    public void InteractiveSession_Line_RefreshesJigAndKeywords()
    {
        var session = new InteractiveCommandSession();
        session.Start(InteractiveCommandKind.Line);
        Assert.Null(session.ActiveJig);

        session.Points.Add(V(0, 0, 0));
        session.RefreshJig();
        Assert.IsType<LineJig>(session.ActiveJig);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "U");

        session.Points.Add(V(100, 0, 0));
        session.Points.Add(V(100, 100, 0));
        session.RefreshJig();
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "C");
    }

    [Fact]
    public void PolygonAndEllipseAndOffsetAndDimJigs_WorkWithSamplerUpdate()
    {
        // PolygonJig
        var polyJig = new PolygonJig(V(0, 0), 6, circumscribed: false);
        var prompts = new JigPrompts { CursorPoint = V(50, 0), HasCursorPoint = true };
        Assert.Equal(SamplerStatus.OK, polyJig.RunSampler(prompts));
        Assert.True(polyJig.RunUpdate());
        var poly = Assert.IsType<AcDbPolylineCLI>(polyJig.Entity);
        Assert.Equal(6, poly.Vertices.Count);

        // EllipseJig
        var elJig = new EllipseJig(V(-40, 0), V(40, 0));
        prompts.CursorPoint = V(0, 20);
        Assert.Equal(SamplerStatus.OK, elJig.RunSampler(prompts));
        Assert.True(elJig.RunUpdate());
        var el = Assert.IsType<AcDbEllipseCLI>(elJig.Entity);
        Assert.Equal(40.0, el.MajorRadius, 3);
        Assert.Equal(20.0, el.MinorRadius, 3);

        // OffsetJig
        var srcLine = new AcDbLineCLI(V(0, 0), V(100, 0));
        var offsetJig = new OffsetJig(srcLine, 15.0);
        prompts.CursorPoint = V(50, 30);
        Assert.Equal(SamplerStatus.OK, offsetJig.RunSampler(prompts));
        Assert.True(offsetJig.RunUpdate());
        var offEnt = Assert.Single(offsetJig.GetPreviewEntities()).Entity;
        var offLine = Assert.IsType<AcDbLineCLI>(offEnt);
        Assert.Equal(15f, offLine.StartPoint.Y, 3);

        // DimPreviewJig
        var dimJig = new DimPreviewJig("Aligned", V(0, 0), V(30, 40));
        prompts.CursorPoint = V(15, 50);
        Assert.Equal(SamplerStatus.OK, dimJig.RunSampler(prompts));
        Assert.True(dimJig.RunUpdate());
        var dim = Assert.IsType<AcDbDimensionCLI>(dimJig.Entity);
        Assert.Equal("50.00", dim.DimensionText);
    }

    [Fact]
    public void Modify2D_FilletChamferTrimExtendExplode_Work()
    {
        var l1 = new AcDbLineCLI(V(0, 0), V(100, 0));
        var l2 = new AcDbLineCLI(V(0, 0), V(0, 100));

        // Fillet R=10
        Assert.True(Modify2DService.TryFilletLines(l1, l2, 10.0, out var fl1, out var fl2, out var arc));
        Assert.NotNull(arc);
        Assert.Equal(10.0, arc!.Radius, 3);
        Assert.Equal(10f, fl1.EndPoint.X, 2);
        Assert.Equal(10f, fl2.EndPoint.Y, 2);

        // Chamfer D1=10, D2=20
        Assert.True(Modify2DService.TryChamferLines(l1, l2, 10.0, 20.0, out var cl1, out var cl2, out var cham));
        Assert.Equal(10f, cl1.EndPoint.X, 2);
        Assert.Equal(20f, cl2.EndPoint.Y, 2);
        Assert.Equal(10f, cham.StartPoint.X, 2);

        // Trim
        var target = new AcDbLineCLI(V(0, 50), V(100, 50));
        var cutter = new AcDbLineCLI(V(40, 0), V(40, 100));
        Assert.True(Modify2DService.TryTrimLineAtPoint(target, V(10, 50), new[] { cutter }, out var trimmed));
        Assert.Equal(40f, trimmed.StartPoint.X, 2);

        // Extend
        var shortLine = new AcDbLineCLI(V(0, 50), V(20, 50));
        Assert.True(Modify2DService.TryExtendLineToBoundary(shortLine, V(18, 50), new[] { cutter }, out var extended));
        Assert.Equal(40f, extended.EndPoint.X, 2);

        // Explode
        var rect = Modify2DService.BuildPolygon(V(0, 0), 10, 4, circumscribed: false);
        var segments = Modify2DService.ExplodePolyline(rect);
        Assert.Equal(4, segments.Count);
    }

    [Fact]
    public void CommandManager_ResolvesAll30AutoCadAliases()
    {
        var mgr = new CommandManager();
        Assert.Equal("LINE", mgr.ResolveCommand("L"));
        Assert.Equal("PLINE", mgr.ResolveCommand("PL"));
        Assert.Equal("CIRCLE", mgr.ResolveCommand("C"));
        Assert.Equal("ARC", mgr.ResolveCommand("A"));
        Assert.Equal("RECT", mgr.ResolveCommand("REC"));
        Assert.Equal("POLYGON", mgr.ResolveCommand("POL"));
        Assert.Equal("ELLIPSE", mgr.ResolveCommand("EL"));
        Assert.Equal("HATCH", mgr.ResolveCommand("H"));
        Assert.Equal("MTEXT", mgr.ResolveCommand("T"));
        Assert.Equal("MTEXT", mgr.ResolveCommand("MT"));
        Assert.Equal("MOVE", mgr.ResolveCommand("M"));
        Assert.Equal("COPY", mgr.ResolveCommand("CO"));
        Assert.Equal("COPY", mgr.ResolveCommand("CP"));
        Assert.Equal("ROTATE", mgr.ResolveCommand("RO"));
        Assert.Equal("SCALE", mgr.ResolveCommand("SC"));
        Assert.Equal("TRIM", mgr.ResolveCommand("TR"));
        Assert.Equal("EXTEND", mgr.ResolveCommand("EX"));
        Assert.Equal("OFFSET", mgr.ResolveCommand("O"));
        Assert.Equal("MIRROR", mgr.ResolveCommand("MI"));
        Assert.Equal("FILLET", mgr.ResolveCommand("F"));
        Assert.Equal("CHAMFER", mgr.ResolveCommand("CHA"));
        Assert.Equal("ARRAY", mgr.ResolveCommand("AR"));
        Assert.Equal("EXPLODE", mgr.ResolveCommand("X"));
        Assert.Equal("ERASE", mgr.ResolveCommand("E"));
        Assert.Equal("LAYER", mgr.ResolveCommand("LA"));
        Assert.Equal("MATCHPROP", mgr.ResolveCommand("MA"));
        Assert.Equal("DIMLINEAR", mgr.ResolveCommand("DLI"));
        Assert.Equal("DIMALIGNED", mgr.ResolveCommand("DAL"));
        Assert.Equal("DIMSTYLE", mgr.ResolveCommand("D"));
        Assert.Equal("ZOOM", mgr.ResolveCommand("Z"));
        Assert.Equal("PAN", mgr.ResolveCommand("P"));
        Assert.Equal("REGEN", mgr.ResolveCommand("RE"));
    }

    [Fact]
    public void PolylineJig_SupportsMultiSegmentAndArcBulge()
    {
        var pts = new List<Vec3CLI> { V(0, 0), V(100, 0) };
        var bulges = new List<double> { 0.0 };
        var jig = new PolylineJig(pts, bulges, arcMode: false);
        var prompts = new JigPrompts { CursorPoint = V(100, 50), HasCursorPoint = true };
        Assert.Equal(SamplerStatus.OK, jig.RunSampler(prompts));
        Assert.True(jig.RunUpdate());
        var pl = Assert.IsType<AcDbPolylineCLI>(jig.Entity);
        Assert.Equal(3, pl.Vertices.Count);
        Assert.Equal(0.0, pl.Vertices[1].Bulge, 4);
        var arcJig = new PolylineJig(pts, bulges, arcMode: true);
        Assert.Equal(SamplerStatus.OK, arcJig.RunSampler(prompts));
        Assert.True(arcJig.RunUpdate());
        var arcPl = Assert.IsType<AcDbPolylineCLI>(arcJig.Entity);
        double normalBulge = arcPl.Vertices[1].Bulge;
        Assert.True(Math.Abs(normalBulge) > 0.1);
        var arcMesh = arcPl.ToMesh();
        Assert.True(arcMesh.Edges.Length > 10);

        arcJig.ReverseArcDirection = true;
        Assert.Equal(SamplerStatus.OK, arcJig.RunSampler(prompts));
        Assert.True(arcJig.RunUpdate());
        Assert.True(arcPl.Vertices[1].Bulge * normalBulge < 0);
        var session = new InteractiveCommandSession();
        session.Start(InteractiveCommandKind.Polyline);
        session.Points.Add(V(0, 0));
        session.RefreshJig();
        Assert.IsType<PolylineJig>(session.ActiveJig);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "A");
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "W");

        // Arc sub-options in PolylineCommandCLI (Angle, Direction, Radius, Second pt, Center)
        Assert.Equal(1.0, PolylineCommandCLI.ComputeBulgeFromAngle(180.0), 4);
        Assert.True(Math.Abs(PolylineCommandCLI.ComputeBulgeFromRadius(V(0, 0), V(100, 0), 50.0, false) - 1.0) < 0.01);
        Assert.Equal(1.0, PolylineCommandCLI.ComputeBulgeFromSecondPoint(V(0, 0), V(50, -50), V(100, 0)), 3);
        Assert.Equal(1.0, PolylineCommandCLI.ComputeBulgeFromCenter(V(0, 0), V(50, 0), V(100, 0), false), 3);
        Assert.True(PolylineCommandCLI.ComputeBulgeFromDirection(V(0, 0), V(0, 10), V(100, 0), false) < 0);
    }

    [Fact]
    public void ArcCommand_SupportsCenterEndAndRadiusOptions()
    {
        // 1. BuildFromCenterStartEnd (CCW vs Ctrl-reversed CW)
        var ccw = ArcCommandCLI.BuildFromCenterStartEnd(V(0, 0), V(100, 0), V(0, 100), reverseDirection: false);
        Assert.True(ccw.IsValid);
        Assert.Equal(100f, ccw.Radius, 2);
        Assert.True(ccw.EndAngleRad > ccw.StartAngleRad);
        Assert.Equal(Math.PI / 2, ccw.EndAngleRad - ccw.StartAngleRad, 3);

        var cw = ArcCommandCLI.BuildFromCenterStartEnd(V(0, 0), V(100, 0), V(0, 100), reverseDirection: true);
        Assert.True(cw.IsValid);
        Assert.True(cw.EndAngleRad > cw.StartAngleRad);
        Assert.Equal(3 * Math.PI / 2, cw.EndAngleRad - cw.StartAngleRad, 3);

        // 2. BuildFromStartEndRadius
        var rArc = ArcCommandCLI.BuildFromStartEndRadius(V(0, 0), V(100, 0), 50.0, reverseDirection: false);
        Assert.True(rArc.IsValid);
        Assert.Equal(50f, rArc.Radius, 2);
        Assert.Equal(50f, rArc.Center.X, 2);
        Assert.Equal(0f, rArc.Center.Y, 2);

        // Radius smaller than half chord should be invalid
        var badArc = ArcCommandCLI.BuildFromStartEndRadius(V(0, 0), V(100, 0), 10.0, reverseDirection: false);
        Assert.False(badArc.IsValid);

        // 3. InteractiveCommandSession ARC prompts and ArcJig preview
        var session = new InteractiveCommandSession();
        session.Start(InteractiveCommandKind.Arc);
        Assert.Contains("[Center]", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Center" && k.Keyword == "C");

        session.Points.Add(V(0, 0));
        session.RefreshJig();
        Assert.Contains("[Center/End]", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Center" && k.Keyword == "C");
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "End" && k.Keyword == "E");
        Assert.IsType<ArcJig>(session.ActiveJig);

        session.ArcMode = ArcInputMode.CenterAfterStart;
        session.Points.Add(V(50, 0));
        session.RefreshJig();
        Assert.Contains("hold Ctrl to switch direction", session.CurrentPrompt);
        var arcJig = Assert.IsType<ArcJig>(session.ActiveJig);
        var prompts = new JigPrompts { CursorPoint = V(50, 50), HasCursorPoint = true };
        Assert.Equal(SamplerStatus.OK, arcJig.RunSampler(prompts));
        Assert.True(arcJig.RunUpdate());
        var previewArc = Assert.IsType<AcDbArcCLI>(arcJig.GetPreviewEntities().Last().Entity);
        Assert.Equal(50.0, previewArc.Radius, 2);
    }

    [Fact]
    public void BoxCommand_SupportsCenterCubeLength2PointAndBoxJig()
    {
        var session = new InteractiveCommandSession();
        session.Start(InteractiveCommandKind.Box);
        Assert.Contains("[Center]", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Center" && k.Keyword == "C");

        session.Points.Add(V(0, 0));
        session.RefreshJig();
        Assert.Contains("[Cube/Length]", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Cube" && k.Keyword == "C");
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Length" && k.Keyword == "L");
        var baseJig = Assert.IsType<BoxJig>(session.ActiveJig);
        Assert.Equal(SamplerStatus.OK, baseJig.RunSampler(new JigPrompts { CursorPoint = V(80, 50), HasCursorPoint = true }));
        Assert.True(baseJig.RunUpdate());
        Assert.Equal(4, baseJig.GetPreviewEntities().Count());

        session.Points.Add(V(80, 50));
        session.RefreshJig();
        Assert.Contains("[2Point]", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "2Point" && k.Keyword == "2P");
        var heightJig = Assert.IsType<BoxJig>(session.ActiveJig);
        Assert.Equal(SamplerStatus.OK, heightJig.RunSampler(new JigPrompts { CursorPoint = new Vec3CLI { X = 80, Y = 50, Z = 40 }, HasCursorPoint = true }));
        Assert.True(heightJig.RunUpdate());
        Assert.Equal(12, heightJig.GetPreviewEntities().Count());

        // Verify C++ BoxCommandCLI math (Center/Cube/Height)
        var cube = BoxCommandCLI.ComputeCube(V(10, 20), 40.0, centerMode: true);
        Assert.True(cube.IsValid);
        Assert.True(cube.Is3D);
        Assert.Equal(10f, cube.CenterX, 2);
        Assert.Equal(20f, cube.CenterY, 2);
        Assert.Equal(40f, cube.Dx, 2);
        Assert.Equal(40f, cube.Dz, 2);

        // Verify 3D ray-to-Z-axis height projection for BOX height stage
        float hRay = BoxCommandCLI.ComputeHeightFromRay(
            V(80, 50), 0f,
            new Vec3CLI { X = 180, Y = 50, Z = 60 },
            new Vec3CLI { X = -1, Y = 0, Z = 0 });
        Assert.Equal(60f, hRay, 2);

        // Verify AcDb3dSolidCLI.CreateBox edges are purely axis-aligned (no criss-cross diagonals)
        var solidMesh = AcDb3dSolidCLI.CreateBox(80, 50, 40).ToMesh();
        Assert.Equal(24, solidMesh.Edges.Length); // 12 edges * 2 indices
        for (int i = 0; i < solidMesh.Edges.Length; i += 2)
        {
            int i0 = solidMesh.Edges[i] * 3;
            int i1 = solidMesh.Edges[i + 1] * 3;
            int diffAxes =
                (Math.Abs(solidMesh.Vertices[i0] - solidMesh.Vertices[i1]) > 1e-3f ? 1 : 0) +
                (Math.Abs(solidMesh.Vertices[i0 + 1] - solidMesh.Vertices[i1 + 1]) > 1e-3f ? 1 : 0) +
                (Math.Abs(solidMesh.Vertices[i0 + 2] - solidMesh.Vertices[i1 + 2]) > 1e-3f ? 1 : 0);
            Assert.Equal(1, diffAxes);
        }
    }

    [Fact]
    public void Draw2DAndModify2DOptions_WorkWithCPlusPlusAndJig()
    {
        // Rectangle Fillet & Chamfer via C++ PolylineCommandCLI.BuildRectangle
        var filleted = PolylineCommandCLI.BuildRectangle(V(0, 0), V(100, 60), filletRadius: 10.0, chamferD1: 0, chamferD2: 0);
        Assert.True(filleted.Closed);
        Assert.Equal(8, filleted.Vertices.Count);
        Assert.True(filleted.Vertices[1].Bulge > 0.4);

        var chamfered = PolylineCommandCLI.BuildRectangle(V(0, 0), V(100, 60), filletRadius: 0, chamferD1: 5.0, chamferD2: 8.0);
        Assert.Equal(8, chamfered.Vertices.Count);
        Assert.Equal(0.0, chamfered.Vertices[1].Bulge, 4);

        // Circle 2P and 3P Jig
        var c2p = new CircleJig(V(0, 0), null, CircleInputMode.TwoPoint);
        Assert.Equal(SamplerStatus.OK, c2p.RunSampler(new JigPrompts { CursorPoint = V(100, 0), HasCursorPoint = true }));
        Assert.True(c2p.RunUpdate());
        var c2pEnt = Assert.IsType<AcDbCircleCLI>(c2p.Entity);
        Assert.Equal(50.0, c2pEnt.Radius, 2);
        Assert.Equal(50f, c2pEnt.Center.X, 2);

        var c3p = new CircleJig(V(0, 0), V(100, 0), CircleInputMode.ThreePoint);
        Assert.Equal(SamplerStatus.OK, c3p.RunSampler(new JigPrompts { CursorPoint = V(50, 50), HasCursorPoint = true }));
        Assert.True(c3p.RunUpdate());
        var c3pEnt = Assert.IsType<AcDbCircleCLI>(c3p.Entity);
        Assert.Equal(50.0, c3pEnt.Radius, 2);

        // Keywords check for upgraded 2D commands
        var session = new InteractiveCommandSession();
        session.Start(InteractiveCommandKind.Circle);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "3P");
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "2P");

        session.Start(InteractiveCommandKind.Rectangle);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "F");
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "C");

        session.Start(InteractiveCommandKind.Rotate);
        session.Points.Add(V(0, 0));
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "R");

        session.Start(InteractiveCommandKind.Scale);
        session.Points.Add(V(0, 0));
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "R");

        session.Start(InteractiveCommandKind.Copy);
        session.Points.Add(V(0, 0));
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "A");

        session.Start(InteractiveCommandKind.Offset);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "T");
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "E");

        session.Start(InteractiveCommandKind.Fillet);
        Assert.Contains(session.GetActiveKeywords(), k => k.Keyword == "M");

        // MOVE/Modify Select Objects -> Base Point flow
        session.Start(InteractiveCommandKind.Move, 0);
        session.AwaitingObjectSelection = true;
        session.SelectedObjectCount = 2;
        session.RefreshJig();
        Assert.Contains("Select objects (2 found", session.CurrentPrompt);
        Assert.Contains(session.GetActiveKeywords(), k => k.Label == "Done");
        session.AwaitingObjectSelection = false;
        session.RefreshJig();
        Assert.Contains("Specify base point", session.CurrentPrompt);

        var selSvc = new EntitySelectionService();
        Assert.False(selSvc.IsSelecting);
        selSvc.Cancel();
        Assert.False(selSvc.IsSelecting);

        // ARRAY Select Objects flow
        session.Start(InteractiveCommandKind.Array, 0);
        session.AwaitingObjectSelection = true;
        session.SelectedObjectCount = 1;
        session.RefreshJig();
        Assert.Contains("ARRAY Select objects (1 found", session.CurrentPrompt);
    }
}
