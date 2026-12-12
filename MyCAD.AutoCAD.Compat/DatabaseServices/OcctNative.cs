using System.Runtime.InteropServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using Microsoft.Win32.SafeHandles;

[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("MyCAD")]

namespace MyCAD.AutoCAD.Compat;

internal sealed class OcctShape : SafeHandleZeroOrMinusOneIsInvalid
{
    public OcctShape() : base(true) { }
    internal OcctShape(IntPtr value) : this() => SetHandle(value);

    protected override bool ReleaseHandle()
    {
        OcctNative.cad_occt_free(handle);
        return true;
    }
}

internal readonly record struct OcctMesh(float[] Vertices, float[] Normals, int[] Triangles, int[] Edges);

internal static class OcctNative
{
    private const string Library = "cad_core";

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_create_box(double x, double y, double z);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_create_cone(double bottom, double top, double height);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_create_sphere(double radius);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_create_wedge(double x, double y, double z);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern int cad_occt_make_regions(double[] edges, int count, out IntPtr regions);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_extrude_region(OcctShape shape, double[] direction, double taper);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_revolve_region(OcctShape shape, double[] origin, double[] axis, double angle);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_solid_from_mesh(double[] vertices, int vertexCount, int[] faces, int faceSize, int optimize);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern int cad_occt_clip(OcctShape shape, double[] origin, double[] normal, int mode, out OcctShape result);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_boolean(OcctShape shape, OcctShape tool, int operation);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_clone(OcctShape shape);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern OcctShape cad_occt_transform(OcctShape shape, double[] matrix);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern int cad_occt_properties(OcctShape shape, int surface, [Out] double[] values);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern int cad_occt_region_edges(OcctShape shape, out IntPtr records);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern void cad_occt_free(IntPtr shape);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    internal static extern void cad_core_free_buffer(IntPtr buffer);
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    private static extern int cad_occt_tessellate(OcctShape shape, float deflection,
        out IntPtr vertices, out int vertexCount, out IntPtr normals, out IntPtr triangles,
        out int triangleCount, out IntPtr edges, out int edgeCount, IntPtr bounds);

    internal static Autodesk.AutoCAD.Runtime.Exception Failed(string operation) =>
        new(ErrorStatus.InvalidInput, $"OCCT could not complete {operation}.");

    internal static OcctShape Require(OcctShape shape, string operation)
    {
        if (!shape.IsInvalid) return shape;
        shape.Dispose();
        throw Failed(operation);
    }

    internal static int BooleanCode(BooleanOperationType operation) => operation switch
    {
        BooleanOperationType.BoolUnite => 0,
        BooleanOperationType.BoolSubtract => 1,
        BooleanOperationType.BoolIntersect => 2,
        _ => throw new ArgumentOutOfRangeException(nameof(operation))
    };

    internal static double[] Coordinates(Point3d p) => [p.X, p.Y, p.Z];
    internal static double[] Coordinates(Vector3d v) => [v.X, v.Y, v.Z];
    internal static Point3d Point(double[] v, int i) => new(v[i], v[i + 1], v[i + 2]);
    internal static Vector3d Vector(double[] v, int i) => new(v[i], v[i + 1], v[i + 2]);

    internal static Solid3dMassProperties Properties(OcctShape? shape, bool surface)
    {
        if (shape == null) return default;
        double[] data = new double[13];
        int status = cad_occt_properties(shape, surface ? 1 : 0, data);
        if (status == 0) throw Failed("shape properties");
        return new(data[0], Point(data, 1), new Extents3d(Point(data, 4), Point(data, 7)));
    }

    internal static OcctShape? Clip(OcctShape shape, Plane plane, int mode)
    {
        int status = cad_occt_clip(shape, Coordinates(plane.PointOnPlane), Coordinates(plane.Normal), mode, out var result);
        if (status == 1 && !result.IsInvalid) return result;
        result.Dispose();
        if (status == 0) throw Failed(mode == 0 ? "section" : "slice");
        return null;
    }

    internal static OcctMesh Tessellate(OcctShape shape)
    {
        int status = cad_occt_tessellate(shape, 0.05f, out var vertices, out int vertexCount, out var normals,
            out var triangles, out int triangleCount, out var edges, out int edgeCount, IntPtr.Zero);
        try
        {
            if (status == 0) throw Failed("tessellation");
            var points = new float[checked(vertexCount * 3)];
            var directions = new float[points.Length];
            var faces = new int[checked(triangleCount * 3)];
            var boundary = new int[checked(edgeCount * 2)];
            if (points.Length > 0)
            {
                if (vertices == IntPtr.Zero || normals == IntPtr.Zero) throw Failed("mesh buffer allocation");
                Marshal.Copy(vertices, points, 0, points.Length);
                Marshal.Copy(normals, directions, 0, directions.Length);
            }
            if (faces.Length > 0)
            {
                if (triangles == IntPtr.Zero) throw Failed("mesh buffer allocation");
                Marshal.Copy(triangles, faces, 0, faces.Length);
            }
            if (boundary.Length > 0)
            {
                if (edges == IntPtr.Zero) throw Failed("mesh buffer allocation");
                Marshal.Copy(edges, boundary, 0, boundary.Length);
            }
            return new(points, directions, faces, boundary);
        }
        finally
        {
            cad_core_free_buffer(vertices);
            cad_core_free_buffer(normals);
            cad_core_free_buffer(triangles);
            cad_core_free_buffer(edges);
        }
    }
}
