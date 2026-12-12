using System.IO;
using ACadSharp.IO;
using Autodesk.AutoCAD.Colors;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using CSMath;
using Ac = ACadSharp.Entities;
using CadColor = Autodesk.AutoCAD.Colors.Color;

namespace Autodesk.AutoCAD.DatabaseServices;

internal static class DrawingFile
{
    internal static void Write(Database source, string path, DwgVersion version)
    {
        var document = new ACadSharp.CadDocument(version switch
        {
            DwgVersion.AC1015 => ACadSharp.ACadVersion.AC1015,
            DwgVersion.AC1027 => ACadSharp.ACadVersion.AC1027,
            DwgVersion.AC1032 => ACadSharp.ACadVersion.AC1032,
            _ => throw new ArgumentOutOfRangeException(nameof(version))
        });
        document.Header.InsUnits = (ACadSharp.Types.Units.UnitsType)source.Insunits;
        foreach (ObjectId id in source.LayerTable)
        {
            if (source.TryGetObject(id) is not LayerTableRecord layer) continue;
            var output = Layer(document, layer.Name);
            output.Color = ExportColor(layer.Color, layer.Color.ColorIndex);
            output.PlotFlag = layer.IsPlottable;
            output.IsOn = !layer.IsOff;
        }
        var model = (BlockTableRecord)source.TryGetObject(source.BlockTable.ModelSpaceId)!;
        foreach (ObjectId id in model)
        {
            if (source.TryGetObject(id) is not Entity { IsErased: false } entity) continue;
            var output = ToFileEntity(entity);
            output.Layer = Layer(document, entity.Layer);
            output.Color = ExportColor(entity.Color, entity.ColorIndex);
            document.Entities.Add(output);
        }

        // Finish the DXF before replacing an existing file at the requested path.
        string destination = Path.GetFullPath(path);
        string directory = Path.GetDirectoryName(destination)!;
        string temporary = Path.Combine(directory, $".{Guid.NewGuid():N}.dxf");
        try
        {
            DxfWriter.Write(temporary, document);
            File.Move(temporary, destination, overwrite: true);
        }
        finally
        {
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    internal static void Read(Database target, string path)
    {
        if (Path.GetExtension(path).Equals(".dxf", StringComparison.OrdinalIgnoreCase))
            Import(target, DxfReader.Read(path));
        else
            Import(target, DwgReader.Read(path));
    }

    private static void Import(Database target, ACadSharp.CadDocument drawing)
    {
        var prepared = drawing.Entities.Select(input =>
        {
            var entity = FromFileEntity(input);
            entity.Layer = input.Layer.Name;
            entity.Color = ImportColor(input.Color);
            entity.ColorIndex = input.Color.Index;
            return entity;
        }).ToList();
        var model = (BlockTableRecord)target.TryGetObject(target.BlockTable.ModelSpaceId)!;
        if (model.Any()) throw new Autodesk.AutoCAD.Runtime.Exception(ErrorStatus.InvalidInput, "ReadDwgFile requires an empty database.");
        foreach (var input in drawing.Layers)
        {
            var layer = target.LayerTable.Has(input.Name)
                ? (LayerTableRecord)target.TryGetObject(target.LayerTable[input.Name])!
                : new LayerTableRecord { Name = input.Name };
            layer.Color = ImportColor(input.Color);
            layer.IsPlottable = input.PlotFlag;
            layer.IsOff = !input.IsOn;
            if (layer.ObjectId.IsNull) target.LayerTable.Add(layer);
        }
        target.Insunits = (UnitsValue)drawing.Header.InsUnits;
        foreach (var entity in prepared) model.AppendEntity(entity);
    }

    private static Ac.Entity ToFileEntity(Entity entity) => entity switch
    {
        Line line => new Ac.Line(ToXyz(line.StartPoint), ToXyz(line.EndPoint)) { Normal = ToXyz(line.Normal) },
        Circle circle => new Ac.Circle(ToXyz(circle.Center), circle.Radius) { Normal = ToXyz(circle.Normal) },
        Arc arc => new Ac.Arc(ToXyz(arc.Center), arc.Radius, arc.StartAngle, arc.EndAngle) { Normal = ToXyz(arc.Normal) },
        Polyline polyline => ToFilePolyline(polyline),
        Polyline3d polyline when polyline.PolyType == Poly3dType.SimplePoly =>
            new Ac.Polyline3D(polyline.Vertices.Select(ToXyz).ToArray(), polyline.Closed),
        DBPoint point => new Ac.Point(ToXyz(point.Position)),
        DBText text => new Ac.TextEntity(text.TextString)
        {
            InsertPoint = ToXyz(text.Position), AlignmentPoint = ToXyz(text.AlignmentPoint), Height = text.Height,
            Rotation = text.Rotation, HorizontalAlignment = (Ac.TextHorizontalAlignment)text.HorizontalMode,
            VerticalAlignment = (Ac.TextVerticalAlignmentType)text.VerticalMode
        },
        MText text => new Ac.MText(text.Contents)
        {
            InsertPoint = ToXyz(text.Location), Normal = ToXyz(text.Normal), Height = text.TextHeight,
            RectangleWidth = text.Width, AlignmentPoint = ToXyz(TextDirection(text)),
            AttachmentPoint = (Ac.AttachmentPointType)text.Attachment
        },
        _ => throw Unsupported(entity.GetType().Name)
    };

    private static Entity FromFileEntity(Ac.Entity entity) => entity switch
    {
        Ac.Line line => new Line(ToPoint(line.StartPoint), ToPoint(line.EndPoint)) { Normal = ToVector(line.Normal) },
        Ac.Arc arc => new Arc(ToPoint(arc.Center), ToVector(arc.Normal), arc.Radius, arc.StartAngle, arc.EndAngle),
        Ac.Circle circle => new Circle(ToPoint(circle.Center), ToVector(circle.Normal), circle.Radius),
        Ac.LwPolyline polyline => FromFilePolyline(polyline),
        Ac.Polyline3D polyline => new Polyline3d(Poly3dType.SimplePoly,
            new Point3dCollection(polyline.Vertices.Select(v => ToPoint(v.Location))), polyline.IsClosed),
        Ac.Point point => new DBPoint(ToPoint(point.Location)),
        Ac.TextEntity text => new DBText
        {
            TextString = text.Value, Height = text.Height, Position = ToPoint(text.InsertPoint),
            AlignmentPoint = ToPoint(text.AlignmentPoint), Rotation = text.Rotation,
            HorizontalMode = (TextHorizontalMode)text.HorizontalAlignment,
            VerticalMode = (TextVerticalMode)text.VerticalAlignment
        },
        Ac.MText text => new MText
        {
            Contents = text.Value, Location = ToPoint(text.InsertPoint), Normal = ToVector(text.Normal),
            TextHeight = text.Height, Width = text.RectangleWidth,
            Rotation = CurveFrame.Angle(ToVector(text.AlignmentPoint), ToVector(text.Normal)),
            Attachment = (AttachmentPoint)text.AttachmentPoint
        },
        _ => throw Unsupported(entity.GetType().Name)
    };

    private static Ac.LwPolyline ToFilePolyline(Polyline source)
    {
        var target = new Ac.LwPolyline
        {
            IsClosed = source.Closed, Elevation = source.Elevation, Normal = ToXyz(source.Normal),
            ConstantWidth = source.ConstantWidth
        };
        for (int i = 0; i < source.NumberOfVertices; i++)
        {
            var point = source.GetPoint2dAt(i);
            target.Vertices.Add(new Ac.LwPolyline.Vertex(point.X, point.Y)
            {
                Bulge = source.GetBulgeAt(i), StartWidth = source.GetStartWidthAt(i), EndWidth = source.GetEndWidthAt(i)
            });
        }
        return target;
    }

    private static Polyline FromFilePolyline(Ac.LwPolyline input)
    {
        var result = new Polyline
        {
            Closed = input.IsClosed, Elevation = input.Elevation, Normal = ToVector(input.Normal),
            ConstantWidth = input.ConstantWidth
        };
        foreach (var vertex in input.Vertices)
            result.AddVertexAt(result.NumberOfVertices, new Point2d(vertex.Location.X, vertex.Location.Y),
                vertex.Bulge, vertex.StartWidth, vertex.EndWidth);
        return result;
    }

    private static ACadSharp.Tables.Layer Layer(ACadSharp.CadDocument document, string name)
    {
        if (document.Layers.TryGetValue(name, out var layer)) return layer;
        layer = new ACadSharp.Tables.Layer(name);
        document.Layers.Add(layer);
        return layer;
    }

    private static Vector3d TextDirection(MText text)
    {
        var (x, y) = CurveFrame.Axes(text.Normal);
        return Math.Cos(text.Rotation) * x + Math.Sin(text.Rotation) * y;
    }

    private static ACadSharp.Color ExportColor(CadColor color, int index) => color.ColorMethod == ColorMethod.ByColor
        ? new ACadSharp.Color(color.Red, color.Green, color.Blue)
        : new ACadSharp.Color((short)Math.Clamp(index, 0, 256));

    private static CadColor ImportColor(ACadSharp.Color color) => color.IsTrueColor
        ? CadColor.FromRgb(color.R, color.G, color.B)
        : CadColor.FromColorIndex(color.Index == 256 ? ColorMethod.ByLayer : color.Index == 0 ? ColorMethod.ByBlock : ColorMethod.ByAci, color.Index);

    private static XYZ ToXyz(Point3d point) => new(point.X, point.Y, point.Z);
    private static XYZ ToXyz(Vector3d vector) => new(vector.X, vector.Y, vector.Z);
    private static Point3d ToPoint(XYZ point) => new(point.X, point.Y, point.Z);
    private static Vector3d ToVector(XYZ vector) => new(vector.X, vector.Y, vector.Z);

    private static Autodesk.AutoCAD.Runtime.Exception Unsupported(string type) =>
        new(ErrorStatus.NotApplicable, $"Drawing file conversion is unavailable for {type}.");
}
