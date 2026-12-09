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

        public static AcDbEntityCLI BuildArcFromCenterStartEnd(Vec3CLI center, Vec3CLI start, Vec3CLI endOrCursor, bool reverseDirection, out string logMessage)
        {
            var res = ArcCommandCLI.BuildFromCenterStartEnd(center, start, endOrCursor, reverseDirection);
            if (!res.IsValid)
            {
                logMessage = "> ARC: Invalid center/start/end, created segment.";
                return new AcDbLineCLI(start, endOrCursor);
            }
            logMessage = $"> ARC created (Center=({res.Center.X:F1},{res.Center.Y:F1}), R={res.Radius:F2}).";
            return new AcDbArcCLI(res.Center, res.Radius, res.StartAngleRad, res.EndAngleRad);
        }

        public static AcDbEntityCLI? BuildArcFromStartEndRadius(Vec3CLI start, Vec3CLI end, double radius, bool reverseDirection, out string logMessage)
        {
            var res = ArcCommandCLI.BuildFromStartEndRadius(start, end, radius, reverseDirection);
            if (!res.IsValid)
            {
                logMessage = "> ARC: Invalid radius for start/end chord.";
                return null;
            }
            logMessage = $"> ARC created (Center=({res.Center.X:F1},{res.Center.Y:F1}), R={res.Radius:F2}).";
            return new AcDbArcCLI(res.Center, res.Radius, res.StartAngleRad, res.EndAngleRad);
        }
    }
}
