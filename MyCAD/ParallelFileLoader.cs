using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using ACadSharp;
using ACadSharp.Entities;
using ACadSharp.IO;
using CSMath;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp
{
    public sealed class LoadedFileResult
    {
        public string FilePath { get; init; } = string.Empty;
        public CadDocument? Document { get; set; }
        public List<(string Name, string Type, string Layer, uint ColorRgb, CadMeshCLI Mesh)> Items { get; } = new();
        public int NativeAddedCount { get; set; }
        public int SkippedSplineCount { get; internal set; }
        public int ApproximatedSplineCount { get; internal set; }
        public long ElapsedMs { get; set; }
    }

    /// <summary>
    /// Multi-threaded CAD & 3D file loader:
    /// - DWG / DXF via ACadSharp + Parallel.For entity tessellation
    /// - 40+ 3D formats (FBX, glTF/GLB, OBJ, STL, PLY, 3DS, DAE, IFC, BLEND, 3MF...) via Assimp + C++ parallel BuildNode
    /// </summary>
    public static class ParallelFileLoader
    {
        public static bool IsCadDrawingFormat(string ext) =>
            ext == ".dwg" || ext == ".dxf";

        public static Task<LoadedFileResult> LoadCadAsync(string filePath)
        {
            return Task.Run(() =>
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                var result = new LoadedFileResult { FilePath = filePath };
                string ext = Path.GetExtension(filePath).ToLowerInvariant();

                CadDocument doc = ext == ".dwg"
                    ? DwgReader.Read(filePath)
                    : DxfReader.Read(filePath);
                result.Document = doc;

                var flat = new List<(Entity Ent, Matrix4 Xform, Color BlockColor)>();
                CollectEntities(doc.Entities, Matrix4.Identity, new Color(7), flat, 0);

                if (flat.Count > 0)
                {
                    var parsed = new (string Name, string Type, string Layer, uint ColorRgb, CadMeshCLI? Mesh)[flat.Count];
                    int skippedSplines = 0;
                    int approximatedSplines = 0;
                    Parallel.For(0, flat.Count, i =>
                    {
                        var (ent, xf, blkCol) = flat[i];
                        CadMeshCLI? mesh;
                        if (ent is Spline spline)
                        {
                            mesh = ConvertSpline(spline, xf, out bool approximated);
                            if (mesh == null) System.Threading.Interlocked.Increment(ref skippedSplines);
                            else if (approximated) System.Threading.Interlocked.Increment(ref approximatedSplines);
                        }
                        else
                        {
                            mesh = ConvertEntity(ent, xf);
                        }
                        if (mesh != null)
                        {
                            string layer = ent.Layer?.Name ?? "0";
                            string type = ent.ObjectName ?? ent.GetType().Name;
                            uint rgb = ResolveEntityColorRgb(ent, blkCol);
                            parsed[i] = ($"{type}_{i + 1}", type, layer, rgb, mesh);
                        }
                    });
                    result.SkippedSplineCount = skippedSplines;
                    result.ApproximatedSplineCount = approximatedSplines;

                    foreach (var p in parsed)
                    {
                        if (p.Mesh != null)
                            result.Items.Add((p.Name, p.Type, p.Layer, p.ColorRgb, p.Mesh));
                    }
                }

                sw.Stop();
                result.ElapsedMs = sw.ElapsedMilliseconds;
                return result;
            });
        }

        public static Task<long> SaveCadAsync(string filePath, CadDocument? existingDoc, IReadOnlyList<SceneEntityItem> entities)
        {
            return Task.Run(() =>
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                CadDocument doc = existingDoc ?? BuildDocumentFromEntities(entities);
                if (doc.Header.Version < ACadVersion.AC1014 ||
                    doc.Header.Version == ACadVersion.Unknown ||
                    doc.Header.Version >= ACadVersion.AC1032)
                {
                    doc.Header.Version = ACadVersion.AC1027;
                }
                doc.UpdateCollections(true, true);

                string ext = Path.GetExtension(filePath).ToLowerInvariant();
                string tmpPath = filePath + ".tmp";
                try
                {
                    if (ext == ".dxf")
                        DxfWriter.Write(tmpPath, doc);
                    else
                        DwgWriter.Write(tmpPath, doc);
                    File.Move(tmpPath, filePath, overwrite: true);
                }
                catch
                {
                    if (File.Exists(tmpPath)) File.Delete(tmpPath);
                    throw;
                }
                sw.Stop();
                return sw.ElapsedMilliseconds;
            });
        }

        private static CadDocument BuildDocumentFromEntities(IReadOnlyList<SceneEntityItem> entities)
        {
            var doc = new CadDocument();
            foreach (var item in entities)
            {
                var mesh = item.Mesh;
                if (mesh == null || mesh.Vertices == null || mesh.Vertices.Length < 3) continue;
                var v = mesh.Vertices;
                float ox = item.OffsetX, oy = item.OffsetY, oz = item.OffsetZ;
                if (mesh.Triangles != null && mesh.Triangles.Length >= 3)
                {
                    for (int i = 0; i + 2 < mesh.Triangles.Length; i += 3)
                    {
                        int a = mesh.Triangles[i] * 3, b = mesh.Triangles[i + 1] * 3, c = mesh.Triangles[i + 2] * 3;
                        if (a + 2 >= v.Length || b + 2 >= v.Length || c + 2 >= v.Length) continue;
                        doc.Entities.Add(new Face3D
                        {
                            FirstCorner = new XYZ(v[a] + ox, v[a + 1] + oy, v[a + 2] + oz),
                            SecondCorner = new XYZ(v[b] + ox, v[b + 1] + oy, v[b + 2] + oz),
                            ThirdCorner = new XYZ(v[c] + ox, v[c + 1] + oy, v[c + 2] + oz),
                            FourthCorner = new XYZ(v[c] + ox, v[c + 1] + oy, v[c + 2] + oz)
                        });
                    }
                }
                else if (mesh.Edges != null && mesh.Edges.Length >= 2)
                {
                    for (int i = 0; i + 1 < mesh.Edges.Length; i += 2)
                    {
                        int a = mesh.Edges[i] * 3, b = mesh.Edges[i + 1] * 3;
                        if (a + 2 >= v.Length || b + 2 >= v.Length) continue;
                        doc.Entities.Add(new Line(
                            new XYZ(v[a] + ox, v[a + 1] + oy, v[a + 2] + oz),
                            new XYZ(v[b] + ox, v[b + 1] + oy, v[b + 2] + oz)));
                    }
                }
            }
            return doc;
        }

        public static Task<LoadedFileResult> LoadAssimpAsync(string filePath, GsModelCLI targetModel)
        {
            return Task.Run(() =>
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                int count = targetModel.LoadAssimpFile(filePath);
                sw.Stop();
                return new LoadedFileResult
                {
                    FilePath = filePath,
                    NativeAddedCount = count,
                    ElapsedMs = sw.ElapsedMilliseconds
                };
            });
        }

        private static uint ResolveEntityColorRgb(Entity ent, Color blockColor)
        {
            Color c = ent.Color;
            if (c.IsByLayer)
                c = ent.Layer != null ? ent.Layer.Color : new Color(7);
            else if (c.Index == 0) // ByBlock
                c = blockColor.IsByLayer ? (ent.Layer != null ? ent.Layer.Color : new Color(7)) : blockColor;

            // ACI index 7 (White/Black) hien thi trang sang tren nen toi AutoCAD
            if (!c.IsTrueColor && c.Index == 7)
                return 0xEAEFF5u;

            return ((uint)c.R << 16) | ((uint)c.G << 8) | c.B;
        }

        private static void CollectEntities(IEnumerable<Entity> entities, Matrix4 parentXf, Color parentColor, List<(Entity, Matrix4, Color)> output, int depth)
        {
            if (depth > 8) return;
            foreach (var ent in entities)
            {
                if (ent.IsInvisible) continue;
                if (ent is Insert ins && ins.Block != null)
                {
                    Matrix4 xf = parentXf * ins.GetTransform().Matrix;
                    Color insCol = ins.Color.IsByLayer ? (ins.Layer?.Color ?? parentColor) : ins.Color;
                    CollectEntities(ins.Block.Entities, xf, insCol, output, depth + 1);
                }
                else
                {
                    output.Add((ent, parentXf, parentColor));
                }
            }
        }

        private static XYZ TransformPoint(XYZ p, Matrix4 xf) => new Transform(xf).ApplyTransform(p);

        private static CadMeshCLI? ConvertEntity(Entity ent, Matrix4 xf)
        {
            switch (ent)
            {
                case Line ln:
                {
                    var a = TransformPoint(ln.StartPoint, xf);
                    var b = TransformPoint(ln.EndPoint, xf);
                    return CreatePolylineMesh(new[]
                    {
                        (float)a.X, (float)a.Y, (float)a.Z,
                        (float)b.X, (float)b.Y, (float)b.Z
                    }, false);
                }
                case LwPolyline lwp:
                {
                    if (lwp.Vertices.Count < 2) return null;
                    var pts = new float[lwp.Vertices.Count * 3];
                    for (int i = 0; i < lwp.Vertices.Count; i++)
                    {
                        var v = lwp.Vertices[i].Location;
                        var p = TransformPoint(new XYZ(v.X, v.Y, lwp.Elevation), xf);
                        pts[i * 3 + 0] = (float)p.X;
                        pts[i * 3 + 1] = (float)p.Y;
                        pts[i * 3 + 2] = (float)p.Z;
                    }
                    return CreatePolylineMesh(pts, lwp.IsClosed);
                }
                case Polyline2D p2:
                {
                    var verts = p2.Vertices.ToList();
                    if (verts.Count < 2) return null;
                    var pts = new float[verts.Count * 3];
                    for (int i = 0; i < verts.Count; i++)
                    {
                        var p = TransformPoint(verts[i].Location, xf);
                        pts[i * 3 + 0] = (float)p.X;
                        pts[i * 3 + 1] = (float)p.Y;
                        pts[i * 3 + 2] = (float)p.Z;
                    }
                    return CreatePolylineMesh(pts, p2.IsClosed);
                }
                case Polyline3D p3:
                {
                    var verts = p3.Vertices.ToList();
                    if (verts.Count < 2) return null;
                    var pts = new float[verts.Count * 3];
                    for (int i = 0; i < verts.Count; i++)
                    {
                        var p = TransformPoint(verts[i].Location, xf);
                        pts[i * 3 + 0] = (float)p.X;
                        pts[i * 3 + 1] = (float)p.Y;
                        pts[i * 3 + 2] = (float)p.Z;
                    }
                    return CreatePolylineMesh(pts, p3.IsClosed);
                }
                case Arc arc:
                    return FromCurvePoints(arc.PolygonalVertexes(48), false, xf);
                case Circle circle:
                    return FromCurvePoints(circle.PolygonalVertexes(64), true, xf);
                case Ellipse ellipse:
                    return FromCurvePoints(ellipse.PolygonalVertexes(64), ellipse.IsFullEllipse, xf);
                case TextEntity text:
                    return VisibleText(Presentation.CadTextMesh.ForText(text, point => TransformPoint(point, xf)));
                case MText text:
                    return VisibleText(Presentation.CadTextMesh.ForMultiline(text, point => TransformPoint(point, xf)));
                case Face3D f3:
                {
                    var p0 = TransformPoint(f3.FirstCorner, xf);
                    var p1 = TransformPoint(f3.SecondCorner, xf);
                    var p2 = TransformPoint(f3.ThirdCorner, xf);
                    var p3 = TransformPoint(f3.FourthCorner, xf);
                    return new CadMeshCLI
                    {
                        Vertices = new[]
                        {
                            (float)p0.X, (float)p0.Y, (float)p0.Z,
                            (float)p1.X, (float)p1.Y, (float)p1.Z,
                            (float)p2.X, (float)p2.Y, (float)p2.Z,
                            (float)p3.X, (float)p3.Y, (float)p3.Z,
                        },
                        Triangles = new[] { 0, 1, 2, 0, 2, 3 },
                        Edges = new[] { 0, 1, 1, 2, 2, 3, 3, 0 }
                    };
                }
                case Solid sld:
                {
                    var p0 = TransformPoint(new XYZ(sld.FirstCorner.X, sld.FirstCorner.Y, sld.Thickness), xf);
                    var p1 = TransformPoint(new XYZ(sld.SecondCorner.X, sld.SecondCorner.Y, sld.Thickness), xf);
                    var p2 = TransformPoint(new XYZ(sld.ThirdCorner.X, sld.ThirdCorner.Y, sld.Thickness), xf);
                    var p3 = TransformPoint(new XYZ(sld.FourthCorner.X, sld.FourthCorner.Y, sld.Thickness), xf);
                    return new CadMeshCLI
                    {
                        Vertices = new[]
                        {
                            (float)p0.X, (float)p0.Y, (float)p0.Z,
                            (float)p1.X, (float)p1.Y, (float)p1.Z,
                            (float)p2.X, (float)p2.Y, (float)p2.Z,
                            (float)p3.X, (float)p3.Y, (float)p3.Z,
                        },
                        Triangles = new[] { 0, 1, 2, 0, 2, 3 },
                        Edges = new[] { 0, 1, 1, 2, 2, 3, 3, 0 }
                    };
                }
                case Mesh cadMesh:
                {
                    if (cadMesh.Vertices.Count < 3 || cadMesh.Faces.Count == 0) return null;
                    var verts = new float[cadMesh.Vertices.Count * 3];
                    for (int i = 0; i < cadMesh.Vertices.Count; i++)
                    {
                        var p = TransformPoint(cadMesh.Vertices[i], xf);
                        verts[i * 3 + 0] = (float)p.X;
                        verts[i * 3 + 1] = (float)p.Y;
                        verts[i * 3 + 2] = (float)p.Z;
                    }
                    var tris = new List<int>(cadMesh.Faces.Count * 3);
                    var edges = new List<int>(cadMesh.Faces.Count * 6);
                    foreach (var face in cadMesh.Faces)
                    {
                        if (face.Length < 3) continue;
                        for (int k = 1; k + 1 < face.Length; k++)
                        {
                            tris.Add(face[0]); tris.Add(face[k]); tris.Add(face[k + 1]);
                        }
                        for (int k = 0; k < face.Length; k++)
                        {
                            edges.Add(face[k]);
                            edges.Add(face[(k + 1) % face.Length]);
                        }
                    }
                    return new CadMeshCLI { Vertices = verts, Triangles = tris.ToArray(), Edges = edges.ToArray() };
                }
                default:
                    return null;
            }
        }

        private static CadMeshCLI? ConvertSpline(Spline spline, Matrix4 transform, out bool approximated)
        {
            approximated = false;
            if (TrySampleSpline(spline, out var samples))
                return FromCurvePoints(samples, spline.IsClosed, transform);

            var fitPoints = new List<XYZ>();
            foreach (var point in spline.FitPoints)
            {
                if (!IsFinite(point)) continue;
                if (fitPoints.Count == 0 || !point.Equals(fitPoints[^1]))
                    fitPoints.Add(point);
            }
            if (fitPoints.Count < 2) return null;

            if (fitPoints.Count > 2 && !spline.IsClosed && !spline.IsPeriodic &&
                spline.Degree == 3 && fitPoints.Count == spline.FitPoints.Count)
            {
                // Rebuild only the preview. The imported document retains its original fit points.
                var preview = (Spline)spline.Clone();
                try
                {
                    if (preview.UpdateFromFitPoints() && TrySampleSpline(preview, out samples))
                        return FromCurvePoints(samples, closed: false, transform);
                }
                catch (Exception exception) when (exception is ArgumentException or InvalidOperationException
                                                   or ArithmeticException or IndexOutOfRangeException)
                {
                    // Degenerate fit data can still be displayed as connected fit points.
                }
            }

            approximated = true;
            return FromCurvePoints(fitPoints, spline.IsClosed, transform);
        }

        private static CadMeshCLI? VisibleText(CadMeshCLI mesh) => mesh.Edges.Length > 0 ? mesh : null;

        private static bool TrySampleSpline(Spline spline, out List<XYZ> samples)
        {
            samples = new List<XYZ>();
            if (spline.Degree < 1 || spline.Degree > Spline.MaxDegree ||
                spline.ControlPoints.Count <= spline.Degree || !spline.ControlPoints.All(IsFinite))
                return false;
            return spline.TryPolygonalVertexes(48, out samples) && samples.Count >= 2 && samples.All(IsFinite);
        }

        private static bool IsFinite(XYZ point) =>
            double.IsFinite(point.X) && double.IsFinite(point.Y) && double.IsFinite(point.Z);

        private static CadMeshCLI? FromCurvePoints(List<XYZ> rawPts, bool closed, Matrix4 xf)
        {
            if (rawPts.Count < 2) return null;
            var pts = new float[rawPts.Count * 3];
            for (int i = 0; i < rawPts.Count; i++)
            {
                var p = TransformPoint(rawPts[i], xf);
                pts[i * 3 + 0] = (float)p.X;
                pts[i * 3 + 1] = (float)p.Y;
                pts[i * 3 + 2] = (float)p.Z;
            }
            return CreatePolylineMesh(pts, closed);
        }

        private static CadMeshCLI CreatePolylineMesh(float[] pts, bool closed)
        {
            int count = pts.Length / 3;
            int segs = closed ? count : Math.Max(0, count - 1);
            var edges = new int[segs * 2];
            for (int i = 0; i < segs; i++)
            {
                edges[i * 2 + 0] = i;
                edges[i * 2 + 1] = (i + 1) % count;
            }
            return new CadMeshCLI
            {
                Vertices = pts,
                Triangles = Array.Empty<int>(),
                Edges = edges
            };
        }
    }
}
