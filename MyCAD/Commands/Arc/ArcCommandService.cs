using System;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Arc
{
    public static class ArcCommandService
    {
        public static AcDbEntityCLI BuildArcOrFallbackLine(Vec3CLI p1, Vec3CLI p2, Vec3CLI p3, out string logMessage)
        {
            var res = ArcCommandCLI.BuildFromThreePoints(p1, p2, p3);
            if (!res.IsValid)
            {
                logMessage = "> ARC: Points collinear, created segment.";
                return new AcDbLineCLI(p1, p3);
            }
            logMessage = $"> ARC created (Center=({res.Center.X:F1},{res.Center.Y:F1}), R={res.Radius:F2}).";
            return new AcDbArcCLI(res.Center, res.Radius, res.StartAngleRad, res.EndAngleRad);
        }
    }
}
