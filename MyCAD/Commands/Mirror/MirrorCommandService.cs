using System;
using System.Collections.Generic;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Mirror
{
    public static class MirrorCommandService
    {
        public static List<SceneEntityItem> ApplyMirror(
            IEnumerable<SceneEntityItem> items,
            Vec3CLI p1,
            Vec3CLI p2,
            bool eraseSource,
            Func<long> nextHandle,
            Func<CadMeshCLI, float, float, float, float[]> meshToEdges)
        {
            var createdOrUpdated = new List<SceneEntityItem>();
            foreach (var sel in items)
            {
                if (sel.Mesh == null) continue;
                var mirroredVerts = MirrorCommandCLI.MirrorVerticesXY(
                    sel.Mesh.Vertices, sel.OffsetX, sel.OffsetY, p1.X, p1.Y, p2.X, p2.Y);
                if (mirroredVerts == null) continue;

                if (eraseSource)
                {
                    System.Array.Copy(mirroredVerts, sel.Mesh.Vertices, mirroredVerts.Length);
                    sel.EdgePoints = meshToEdges(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ);
                    createdOrUpdated.Add(sel);
                }
                else
                {
                    var mMesh = new CadMeshCLI
                    {
                        Vertices = mirroredVerts,
                        Normals = sel.Mesh.Normals,
                        Triangles = sel.Mesh.Triangles,
                        Edges = sel.Mesh.Edges,
                        IsAnnotation = sel.Mesh.IsAnnotation,
                        Bounds = sel.Mesh.Bounds
                    };
                    var copy = new SceneEntityItem
                    {
                        Handle = nextHandle(),
                        Name = $"{sel.Name}_Mirror",
                        Kind = sel.Kind,
                        Layer = sel.Layer,
                        AcDbEntity = sel.AcDbEntity,
                        Mesh = mMesh,
                        OffsetX = sel.OffsetX,
                        OffsetY = sel.OffsetY,
                        OffsetZ = sel.OffsetZ,
                        EdgePoints = meshToEdges(mMesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ)
                    };
                    createdOrUpdated.Add(copy);
                }
            }
            return createdOrUpdated;
        }
    }
}
