using System;
using System.Collections.Generic;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Scale
{
    public static class ScaleCommandService
    {
        public static void ApplyScale(
            IEnumerable<SceneEntityItem> items,
            Vec3CLI basePt,
            float factor,
            Func<CadMeshCLI, float, float, float, float[]> meshToEdges)
        {
            foreach (var sel in items)
            {
                if (sel.Mesh == null) continue;
                ScaleCommandCLI.ScaleMesh3D(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ, basePt.X, basePt.Y, basePt.Z, factor);
                sel.EdgePoints = meshToEdges(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ);
            }
        }
    }
}
