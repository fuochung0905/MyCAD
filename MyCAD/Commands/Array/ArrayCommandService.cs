using System;
using System.Collections.Generic;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Array
{
    public static class ArrayCommandService
    {
        public static List<SceneEntityItem> BuildRectangularArray(
            IEnumerable<SceneEntityItem> items,
            int rows,
            int cols,
            float rowSpacing,
            float colSpacing,
            Func<long> nextHandle,
            Func<CadMeshCLI, float, float, float, float[]> meshToEdges)
        {
            int count = ArrayCommandCLI.ComputeRectangularOffsets(rows, cols, rowSpacing, colSpacing, out float[] dx, out float[] dy);
            var created = new List<SceneEntityItem>();
            foreach (var sel in items)
            {
                if (sel.Mesh == null) continue;
                for (int i = 0; i < count; i++)
                {
                    float ox = sel.OffsetX + dx[i];
                    float oy = sel.OffsetY + dy[i];
                    created.Add(new SceneEntityItem
                    {
                        Handle = nextHandle(),
                        Name = $"{sel.Name}_Arr{i + 1}",
                        Kind = sel.Kind,
                        Layer = sel.Layer,
                        AcDbEntity = sel.AcDbEntity,
                        Mesh = sel.Mesh,
                        OffsetX = ox,
                        OffsetY = oy,
                        OffsetZ = sel.OffsetZ,
                        EdgePoints = meshToEdges(sel.Mesh, ox, oy, sel.OffsetZ)
                    });
                }
            }
            return created;
        }
    }
}
