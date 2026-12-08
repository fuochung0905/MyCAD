using System.Collections.Generic;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Rotate
{
    public static class RotateCommandService
    {
        public static void ApplyRotation(
            IEnumerable<SceneEntityItem> items,
            Vec3CLI basePt,
            double angleDeg,
            System.Func<CadMeshCLI, float, float, float, float[]> meshToEdges)
        {
            foreach (var sel in items)
            {
                if (sel.Mesh == null) continue;
                RotateCommandCLI.RotateMeshXY(sel.Mesh, sel.OffsetX, sel.OffsetY, basePt.X, basePt.Y, angleDeg);
                sel.EdgePoints = meshToEdges(sel.Mesh, sel.OffsetX, sel.OffsetY, sel.OffsetZ);
            }
        }
    }
}
