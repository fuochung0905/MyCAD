using System.Linq;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using AcadCore = Autodesk.AutoCAD.ApplicationServices.Core;

namespace MasterCAD
{
    /// <summary>
    /// Các lệnh [CommandMethod] của MasterCAD Toolkit.
    /// LƯU ý: host chỉ đăng ký method KHÔNG tham số — mọi [CommandMethod]
    /// ở đây đều phải là public void TênLệnh() không có parameter.
    /// </summary>
    public sealed class Commands
    {
        private static Document Doc =>
            Application.DocumentManager.MdiActiveDocument
            ?? throw new Autodesk.AutoCAD.Runtime.Exception(
                ErrorStatus.NotApplicable, "No active document.");

        private static Editor Ed => Doc.Editor;

        // ------------------------------------------------------------------
        // MCD_HELLO : WriteMessage + ShowAlertDialog (demo Application API)
        // ------------------------------------------------------------------
        [CommandMethod("MCD_HELLO")]
        public void Hello()
        {
            var acadVersion = AcadCore.Application.Version;
            Ed.WriteMessage($"\n[MCD_HELLO] MyCAD host version: {acadVersion}");
            Application.ShowAlertDialog(
                $"MasterCAD Toolkit v{MasterCADApp.Version}\n" +
                $"Running on MyCAD (compatible API {acadVersion}).\n\n" +
                "This sample .NET plugin was loaded with NETLOAD.");
        }

        // ------------------------------------------------------------------
        // MCD_LINE : GetPoint ×2 -> Line (pattern transaction chuẩn)
        // ------------------------------------------------------------------
        [CommandMethod("MCD_LINE")]
        public void DrawLine()
        {
            var p1 = Ed.GetPoint("\n[MCD_LINE] Specify start point: ");
            if (p1.Status != PromptStatus.OK) return;

            var p2Opt = new PromptPointOptions("\n[MCD_LINE] Specify end point: ")
            {
                UseBasePoint = true,
                BasePoint = p1.Value,
                UseDashedLine = true
            };
            var p2 = Ed.GetPoint(p2Opt);
            if (p2.Status != PromptStatus.OK) return;

            using var tx = Doc.Database.TransactionManager.StartTransaction();
            var ms = (BlockTableRecord)tx.GetObject(
                SymbolUtilityServices.GetBlockModelSpaceId(Doc.Database), OpenMode.ForWrite);

            var line = new Line(p1.Value, p2.Value);
            ms.AppendEntity(line);
            tx.AddNewlyCreatedDBObject(line, true);
            tx.Commit();  // CommitTransaction đồng bộ entity vào viewport MyCAD

            Ed.WriteMessage($"\n[MCD_LINE] Created a line {line.Length:F2} units long.");
        }

        // ------------------------------------------------------------------
        // MCD_CIRCLE : GetPoint (tâm) + GetDouble (bán kính) -> Circle
        // ------------------------------------------------------------------
        [CommandMethod("MCD_CIRCLE")]
        public void DrawCircle()
        {
            var center = Ed.GetPoint("\n[MCD_CIRCLE] Specify center point: ");
            if (center.Status != PromptStatus.OK) return;

            var rOpt = new PromptDoubleOptions("\n[MCD_CIRCLE] Specify radius: ")
            {
                DefaultValue = 25.0,
                UseDefaultValue = true,
                AllowZero = false,
                AllowNegative = false
            };
            var radius = Ed.GetDouble(rOpt);
            if (radius.Status != PromptStatus.OK) return;

            using var tx = Doc.Database.TransactionManager.StartTransaction();
            var ms = (BlockTableRecord)tx.GetObject(
                SymbolUtilityServices.GetBlockModelSpaceId(Doc.Database), OpenMode.ForWrite);

            var circle = new Circle(center.Value, Vector3d.ZAxis, radius.Value);
            ms.AppendEntity(circle);
            tx.AddNewlyCreatedDBObject(circle, true);
            tx.Commit();

            Ed.WriteMessage($"\n[MCD_CIRCLE] Created a circle with radius {radius.Value:F2} and area {circle.Area:F2}.");
        }

        // ------------------------------------------------------------------
        // MCD_RECT : GetPoint ×2 (2 góc đối) -> Polyline đóng 4 đỉnh
        // ------------------------------------------------------------------
        [CommandMethod("MCD_RECT")]
        public void DrawRectangle()
        {
            var c1 = Ed.GetPoint("\n[MCD_RECT] Specify first corner: ");
            if (c1.Status != PromptStatus.OK) return;

            var c2Opt = new PromptPointOptions("\n[MCD_RECT] Specify opposite corner: ")
            {
                UseBasePoint = true,
                BasePoint = c1.Value,
                UseDashedLine = true
            };
            var c2 = Ed.GetPoint(c2Opt);
            if (c2.Status != PromptStatus.OK) return;

            using var tx = Doc.Database.TransactionManager.StartTransaction();
            var ms = (BlockTableRecord)tx.GetObject(
                SymbolUtilityServices.GetBlockModelSpaceId(Doc.Database), OpenMode.ForWrite);

            var min = new Point2d(
                System.Math.Min(c1.Value.X, c2.Value.X),
                System.Math.Min(c1.Value.Y, c2.Value.Y));
            var max = new Point2d(
                System.Math.Max(c1.Value.X, c2.Value.X),
                System.Math.Max(c1.Value.Y, c2.Value.Y));

            var rect = new Polyline();
            rect.AddVertexAt(0, new Point2d(min.X, min.Y), 0, 0, 0);
            rect.AddVertexAt(1, new Point2d(max.X, min.Y), 0, 0, 0);
            rect.AddVertexAt(2, new Point2d(max.X, max.Y), 0, 0, 0);
            rect.AddVertexAt(3, new Point2d(min.X, max.Y), 0, 0, 0);
            rect.Closed = true;

            ms.AppendEntity(rect);
            tx.AddNewlyCreatedDBObject(rect, true);
            tx.Commit();

            Ed.WriteMessage($"\n[MCD_RECT] Created a rectangle with perimeter {rect.Length:F2}.");
        }

        // ------------------------------------------------------------------
        // MCD_COUNT : đọc Model space, group theo loại entity -> in BOM
        // ------------------------------------------------------------------
        [CommandMethod("MCD_COUNT")]
        public void CountEntities()
        {
            using var tx = Doc.Database.TransactionManager.StartTransaction();
            var ms = tx.GetObject(
                SymbolUtilityServices.GetBlockModelSpaceId(Doc.Database), OpenMode.ForRead)
                as BlockTableRecord;
            if (ms == null)
            {
                Ed.WriteMessage("\n[MCD_COUNT] Could not open model space.");
                return;
            }

            var groups = ms.OfType<ObjectId>()
                .Select(id => tx.GetObject(id, OpenMode.ForRead))
                .OfType<Entity>()
                .GroupBy(e => e.GetType().Name)
                .OrderBy(g => g.Key)
                .ToList();

            int total = groups.Sum(g => g.Count());
            Ed.WriteMessage($"\n[MCD_COUNT] Model space BOM ({total} entities):");
            foreach (var g in groups)
                Ed.WriteMessage($"\n  {g.Key,-12} : {g.Count()} pcs");

            Application.ShowAlertDialog(
                $"Bill of Materials ({total} total):\n\n" +
                string.Join("\n", groups.Select(g => $"  {g.Key}: {g.Count()} pcs")));
        }

        // ------------------------------------------------------------------
        // MCD_SELECT : GetEntity -> in loại & layer của entity được chọn
        // ------------------------------------------------------------------
        [CommandMethod("MCD_SELECT")]
        public void InspectEntity()
        {
            var pick = Ed.GetEntity("\n[MCD_SELECT] Select an entity to inspect: ");
            if (pick.Status != PromptStatus.OK)
            {
                Ed.WriteMessage("\n[MCD_SELECT] Selection canceled.");
                return;
            }

            using var tx = Doc.Database.TransactionManager.StartTransaction();
            if (tx.GetObject(pick.ObjectId, OpenMode.ForRead) is not Entity ent)
            {
                Ed.WriteMessage("\n[MCD_SELECT] The selected object is not an entity.");
                return;
            }

            Ed.WriteMessage($"\n[MCD_SELECT] Type: {ent.GetType().Name}" +
                            $" | Layer: {ent.Layer}" +
                            $" | Handle: {ent.Handle}");
        }
    }
}
