using System;
using System.Collections.Generic;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Commands.Modify2D
{
    public static class Modify2DService
    {
        public static AcDbPolylineCLI BuildPolygon(Vec3CLI center, double radius, int sides, bool circumscribed, double rotationRad = 0)
        {
            sides = Math.Clamp(sides, 3, 64);
            double r = circumscribed ? radius / Math.Cos(Math.PI / sides) : radius;
            var poly = new AcDbPolylineCLI(closed: true) { Elevation = center.Z };
            for (int i = 0; i < sides; i++)
            {
                double a = rotationRad + 2.0 * Math.PI * i / sides;
                poly.Vertices.Add(new PolylineVertexCLI
                {
                    X = center.X + r * Math.Cos(a),
                    Y = center.Y + r * Math.Sin(a)
                });
            }
            return poly;
        }

        public static AcDbEntityCLI? BuildOffsetPreview(AcDbEntityCLI source, double distance, Vec3CLI sidePoint)
        {
            if (distance <= 1e-6) return null;

            if (source is AcDbLineCLI line)
            {
                double dx = line.EndPoint.X - line.StartPoint.X;
                double dy = line.EndPoint.Y - line.StartPoint.Y;
                double len = Math.Sqrt(dx * dx + dy * dy);
                if (len < 1e-6) return null;

                double nx = -dy / len;
                double ny = dx / len;
                double cross = (sidePoint.X - line.StartPoint.X) * nx + (sidePoint.Y - line.StartPoint.Y) * ny;
                double sign = cross >= 0 ? 1.0 : -1.0;

                float ox = (float)(nx * distance * sign);
                float oy = (float)(ny * distance * sign);
                return new AcDbLineCLI(
                    new Vec3CLI { X = line.StartPoint.X + ox, Y = line.StartPoint.Y + oy, Z = line.StartPoint.Z },
                    new Vec3CLI { X = line.EndPoint.X + ox, Y = line.EndPoint.Y + oy, Z = line.EndPoint.Z });
            }

            if (source is AcDbCircleCLI circle)
            {
                double distFromCenter = Math.Sqrt(
                    Math.Pow(sidePoint.X - circle.Center.X, 2) +
                    Math.Pow(sidePoint.Y - circle.Center.Y, 2));
                double newR = distFromCenter >= circle.Radius
                    ? circle.Radius + distance
                    : Math.Max(0.1, circle.Radius - distance);
                return new AcDbCircleCLI(circle.Center, newR);
            }

            if (source is AcDbPolylineCLI poly && poly.Vertices.Count >= 2)
            {
                // Centroid-based outward/inward offset for closed/open polylines
                double cx = 0, cy = 0;
                foreach (var v in poly.Vertices) { cx += v.X; cy += v.Y; }
                cx /= poly.Vertices.Count;
                cy /= poly.Vertices.Count;

                double avgR = 0;
                foreach (var v in poly.Vertices)
                    avgR += Math.Sqrt((v.X - cx) * (v.X - cx) + (v.Y - cy) * (v.Y - cy));
                avgR = Math.Max(1e-3, avgR / poly.Vertices.Count);

                double sideDist = Math.Sqrt((sidePoint.X - cx) * (sidePoint.X - cx) + (sidePoint.Y - cy) * (sidePoint.Y - cy));
                double scale = sideDist >= avgR
                    ? (avgR + distance) / avgR
                    : Math.Max(0.05, (avgR - distance) / avgR);

                var res = new AcDbPolylineCLI(poly.Closed) { Elevation = poly.Elevation };
                foreach (var v in poly.Vertices)
                {
                    res.Vertices.Add(new PolylineVertexCLI
                    {
                        X = cx + (v.X - cx) * scale,
                        Y = cy + (v.Y - cy) * scale
                    });
                }
                return res;
            }

            return null;
        }

        public static bool TryLineIntersection2D(
            Vec3CLI a1, Vec3CLI a2, Vec3CLI b1, Vec3CLI b2,
            out Vec3CLI intersection, out double tA, out double tB)
        {
            intersection = new Vec3CLI();
            tA = 0;
            tB = 0;

            double dax = a2.X - a1.X;
            double day = a2.Y - a1.Y;
            double dbx = b2.X - b1.X;
            double dby = b2.Y - b1.Y;
            double denom = dax * dby - day * dbx;
            if (Math.Abs(denom) < 1e-8) return false;

            double dx = b1.X - a1.X;
            double dy = b1.Y - a1.Y;
            tA = (dx * dby - dy * dbx) / denom;
            tB = (dx * day - dy * dax) / denom;

            intersection = new Vec3CLI
            {
                X = (float)(a1.X + tA * dax),
                Y = (float)(a1.Y + tA * day),
                Z = a1.Z
            };
            return true;
        }

        public static bool TryFilletLines(
            AcDbLineCLI line1, AcDbLineCLI line2, double radius,
            out AcDbLineCLI newLine1, out AcDbLineCLI newLine2, out AcDbArcCLI? filletArc)
        {
            newLine1 = line1;
            newLine2 = line2;
            filletArc = null;

            if (!TryLineIntersection2D(line1.StartPoint, line1.EndPoint, line2.StartPoint, line2.EndPoint, out var ip, out _, out _))
                return false;

            // Keep the endpoint of each line that is farther from the intersection
            Vec3CLI far1 = Dist2D(line1.StartPoint, ip) >= Dist2D(line1.EndPoint, ip) ? line1.StartPoint : line1.EndPoint;
            Vec3CLI far2 = Dist2D(line2.StartPoint, ip) >= Dist2D(line2.EndPoint, ip) ? line2.StartPoint : line2.EndPoint;

            if (radius <= 1e-5)
            {
                newLine1 = new AcDbLineCLI(far1, ip);
                newLine2 = new AcDbLineCLI(far2, ip);
                return true;
            }

            double ux1 = far1.X - ip.X, uy1 = far1.Y - ip.Y;
            double len1 = Math.Sqrt(ux1 * ux1 + uy1 * uy1);
            double ux2 = far2.X - ip.X, uy2 = far2.Y - ip.Y;
            double len2 = Math.Sqrt(ux2 * ux2 + uy2 * uy2);
            if (len1 < 1e-6 || len2 < 1e-6) return false;

            ux1 /= len1; uy1 /= len1;
            ux2 /= len2; uy2 /= len2;

            double dot = Math.Clamp(ux1 * ux2 + uy1 * uy2, -0.9999, 0.9999);
            double halfAngle = Math.Acos(dot) * 0.5;
            if (halfAngle < 1e-4 || Math.Abs(Math.PI * 0.5 - halfAngle) < 1e-4) return false;

            double tangentDist = radius / Math.Tan(halfAngle);
            if (tangentDist > len1 || tangentDist > len2) return false;

            var t1 = new Vec3CLI { X = (float)(ip.X + ux1 * tangentDist), Y = (float)(ip.Y + uy1 * tangentDist), Z = ip.Z };
            var t2 = new Vec3CLI { X = (float)(ip.X + ux2 * tangentDist), Y = (float)(ip.Y + uy2 * tangentDist), Z = ip.Z };

            double bx = ux1 + ux2, by = uy1 + uy2;
            double bLen = Math.Sqrt(bx * bx + by * by);
            if (bLen < 1e-6) return false;
            bx /= bLen; by /= bLen;

            double centerDist = radius / Math.Sin(halfAngle);
            var center = new Vec3CLI { X = (float)(ip.X + bx * centerDist), Y = (float)(ip.Y + by * centerDist), Z = ip.Z };

            double a1 = Math.Atan2(t1.Y - center.Y, t1.X - center.X);
            double a2 = Math.Atan2(t2.Y - center.Y, t2.X - center.X);
            double sweep = a2 - a1;
            while (sweep <= -Math.PI) sweep += 2 * Math.PI;
            while (sweep > Math.PI) sweep -= 2 * Math.PI;
            if (sweep < 0)
            {
                (a1, a2) = (a2, a1);
            }

            newLine1 = new AcDbLineCLI(far1, t1);
            newLine2 = new AcDbLineCLI(far2, t2);
            filletArc = new AcDbArcCLI(center, radius, a1, a2);
            return true;
        }

        public static bool TryChamferLines(
            AcDbLineCLI line1, AcDbLineCLI line2, double dist1, double dist2,
            out AcDbLineCLI newLine1, out AcDbLineCLI newLine2, out AcDbLineCLI chamferLine)
        {
            newLine1 = line1;
            newLine2 = line2;
            chamferLine = line1;

            if (!TryLineIntersection2D(line1.StartPoint, line1.EndPoint, line2.StartPoint, line2.EndPoint, out var ip, out _, out _))
                return false;

            Vec3CLI far1 = Dist2D(line1.StartPoint, ip) >= Dist2D(line1.EndPoint, ip) ? line1.StartPoint : line1.EndPoint;
            Vec3CLI far2 = Dist2D(line2.StartPoint, ip) >= Dist2D(line2.EndPoint, ip) ? line2.StartPoint : line2.EndPoint;

            double ux1 = far1.X - ip.X, uy1 = far1.Y - ip.Y;
            double len1 = Math.Sqrt(ux1 * ux1 + uy1 * uy1);
            double ux2 = far2.X - ip.X, uy2 = far2.Y - ip.Y;
            double len2 = Math.Sqrt(ux2 * ux2 + uy2 * uy2);
            if (len1 < dist1 || len2 < dist2 || len1 < 1e-6 || len2 < 1e-6) return false;

            var c1 = new Vec3CLI { X = (float)(ip.X + (ux1 / len1) * dist1), Y = (float)(ip.Y + (uy1 / len1) * dist1), Z = ip.Z };
            var c2 = new Vec3CLI { X = (float)(ip.X + (ux2 / len2) * dist2), Y = (float)(ip.Y + (uy2 / len2) * dist2), Z = ip.Z };

            newLine1 = new AcDbLineCLI(far1, c1);
            newLine2 = new AcDbLineCLI(far2, c2);
            chamferLine = new AcDbLineCLI(c1, c2);
            return true;
        }

        public static bool TryTrimLineAtPoint(
            AcDbLineCLI target, Vec3CLI pickPoint, IEnumerable<AcDbLineCLI> cutters,
            out AcDbLineCLI trimmed)
        {
            trimmed = target;
            double dx = target.EndPoint.X - target.StartPoint.X;
            double dy = target.EndPoint.Y - target.StartPoint.Y;
            double lenSq = dx * dx + dy * dy;
            if (lenSq < 1e-8) return false;

            double tPick = ((pickPoint.X - target.StartPoint.X) * dx + (pickPoint.Y - target.StartPoint.Y) * dy) / lenSq;
            tPick = Math.Clamp(tPick, 0.0, 1.0);

            var cuts = new List<double> { 0.0, 1.0 };
            foreach (var cutter in cutters)
            {
                if (ReferenceEquals(cutter, target)) continue;
                if (TryLineIntersection2D(target.StartPoint, target.EndPoint, cutter.StartPoint, cutter.EndPoint, out _, out double tA, out double tB))
                {
                    if (tA > 1e-4 && tA < 1.0 - 1e-4 && tB >= -1e-4 && tB <= 1.0 + 1e-4)
                        cuts.Add(tA);
                }
            }
            if (cuts.Count <= 2) return false;
            cuts.Sort();

            // Find the interval containing tPick and trim it away
            for (int i = 0; i < cuts.Count - 1; i++)
            {
                if (tPick >= cuts[i] - 1e-4 && tPick <= cuts[i + 1] + 1e-4)
                {
                    if (i == 0)
                    {
                        var newStart = Lerp(target.StartPoint, target.EndPoint, cuts[1]);
                        trimmed = new AcDbLineCLI(newStart, target.EndPoint);
                        return true;
                    }
                    if (i == cuts.Count - 2)
                    {
                        var newEnd = Lerp(target.StartPoint, target.EndPoint, cuts[^2]);
                        trimmed = new AcDbLineCLI(target.StartPoint, newEnd);
                        return true;
                    }
                }
            }
            return false;
        }

        public static bool TryExtendLineToBoundary(
            AcDbLineCLI target, Vec3CLI pickPoint, IEnumerable<AcDbLineCLI> boundaries,
            out AcDbLineCLI extended)
        {
            extended = target;
            double dStart = Dist2D(pickPoint, target.StartPoint);
            double dEnd = Dist2D(pickPoint, target.EndPoint);
            bool extendEnd = dEnd <= dStart;

            double bestT = double.MaxValue;
            Vec3CLI bestIp = new();
            bool found = false;

            foreach (var b in boundaries)
            {
                if (ReferenceEquals(b, target)) continue;
                if (TryLineIntersection2D(target.StartPoint, target.EndPoint, b.StartPoint, b.EndPoint, out var ip, out double tA, out double tB))
                {
                    if (tB < -1e-4 || tB > 1.0 + 1e-4) continue;
                    if (extendEnd && tA > 1.0 + 1e-4 && tA < bestT)
                    {
                        bestT = tA;
                        bestIp = ip;
                        found = true;
                    }
                    else if (!extendEnd && tA < -1e-4 && Math.Abs(tA) < bestT)
                    {
                        bestT = Math.Abs(tA);
                        bestIp = ip;
                        found = true;
                    }
                }
            }

            if (!found) return false;
            extended = extendEnd
                ? new AcDbLineCLI(target.StartPoint, bestIp)
                : new AcDbLineCLI(bestIp, target.EndPoint);
            return true;
        }

        public static List<AcDbLineCLI> ExplodePolyline(AcDbPolylineCLI poly)
        {
            var lines = new List<AcDbLineCLI>();
            int n = poly.Vertices.Count;
            if (n < 2) return lines;
            float z = (float)poly.Elevation;
            for (int i = 0; i < n - 1; i++)
            {
                lines.Add(new AcDbLineCLI(
                    new Vec3CLI { X = (float)poly.Vertices[i].X, Y = (float)poly.Vertices[i].Y, Z = z },
                    new Vec3CLI { X = (float)poly.Vertices[i + 1].X, Y = (float)poly.Vertices[i + 1].Y, Z = z }));
            }
            if (poly.Closed && n >= 3)
            {
                lines.Add(new AcDbLineCLI(
                    new Vec3CLI { X = (float)poly.Vertices[^1].X, Y = (float)poly.Vertices[^1].Y, Z = z },
                    new Vec3CLI { X = (float)poly.Vertices[0].X, Y = (float)poly.Vertices[0].Y, Z = z }));
            }
            return lines;
        }

        private static double Dist2D(Vec3CLI a, Vec3CLI b)
            => Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Y - b.Y) * (a.Y - b.Y));

        private static Vec3CLI Lerp(Vec3CLI a, Vec3CLI b, double t) => new()
        {
            X = (float)(a.X + (b.X - a.X) * t),
            Y = (float)(a.Y + (b.Y - a.Y) * t),
            Z = (float)(a.Z + (b.Z - a.Z) * t)
        };
    }
}
