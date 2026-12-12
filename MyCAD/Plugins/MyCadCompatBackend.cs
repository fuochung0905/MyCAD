using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;
using Autodesk.Windows;
using MyCAD.AutoCAD.Compat;
using MyCAD.CSharp.Ribbon;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Plugins
{
    /// <summary>
    /// Bridges <see cref="IMyCadCompatBackend"/> (Autodesk.AutoCAD.* compat APIs)
    /// into the running <see cref="MainWindow"/> host.
    /// </summary>
    internal sealed class MyCadCompatBackend : IMyCadCompatBackend
    {
        private readonly MainWindow _host;

        public MyCadCompatBackend(MainWindow host)
        {
            _host = host;
        }

        public string DocumentName => _host.ActiveDocumentTitle;

        public Matrix3d CurrentUcs => Matrix3d.Identity;

        public void WriteMessage(string message)
        {
            if (string.IsNullOrEmpty(message)) return;
            foreach (var rawLine in MyCadCompatRuntime.PresentText(message).Replace("\r\n", "\n").Split('\n'))
            {
                var line = rawLine.TrimEnd();
                if (!string.IsNullOrWhiteSpace(line))
                    _host.Log($"> {line}");
            }
        }

        public void SendStringToExecute(string command)
        {
            if (string.IsNullOrWhiteSpace(command)) return;
            var lines = command.Replace("\x03", "").Replace("\r\n", "\n").Split('\n', StringSplitOptions.RemoveEmptyEntries);
            foreach (var raw in lines)
            {
                var clean = raw.Trim();
                if (clean.StartsWith('_'))
                    clean = clean.Substring(1).Trim();
                if (!string.IsNullOrWhiteSpace(clean))
                    _host.Dispatcher.BeginInvoke(new Action(() => _host.ExecuteCommand(clean)));
            }
        }

        public PromptPointResult GetPoint(PromptPointOptions options)
        {
            Vec3CLI? basePt = options.UseBasePoint ? ToVec3(options.BasePoint) : null;
            var keywords = new PromptLabels(options.Keywords);
            if (_host.TryPickPointForCompat(keywords.Message(options.Message), basePt, out var picked, out var textInput, out bool cancelled))
            {
                var pt = new Point3d(picked.X, picked.Y, picked.Z);
                return new PromptPointResult { Status = PromptStatus.OK, Value = pt };
            }

            if (cancelled)
                return new PromptPointResult { Status = PromptStatus.Cancel, Value = Point3d.Origin };

            if (string.IsNullOrWhiteSpace(textInput))
            {
                if (options.AllowNone)
                    return new PromptPointResult { Status = PromptStatus.None, Value = options.UseBasePoint ? options.BasePoint : Point3d.Origin };
                return new PromptPointResult { Status = PromptStatus.Cancel, Value = Point3d.Origin };
            }

            if (TryParsePoint3d(textInput, out var parsedPt))
                return new PromptPointResult { Status = PromptStatus.OK, Value = parsedPt };

            return new PromptPointResult { Status = PromptStatus.Keyword, Value = Point3d.Origin, StringResult = keywords.Resolve(textInput) };
        }

        public PromptEntityResult GetEntity(PromptEntityOptions options)
        {
            WriteMessage(options.Message);
            foreach (var entity in SelectedEntities())
            {
                if (options.AllowedClasses.Count != 0 &&
                    !options.AllowedClasses.Any(rule => rule.Exact ? rule.Type == entity.GetType() : rule.Type.IsInstanceOfType(entity)))
                {
                    WriteMessage(options.RejectMessage);
                    continue;
                }
                return new PromptEntityResult { Status = PromptStatus.OK, ObjectId = entity.ObjectId, PickedPoint = Point3d.Origin };
            }

            return new PromptEntityResult { Status = options.AllowNone ? PromptStatus.None : PromptStatus.Cancel };
        }

        public PromptSelectionResult GetSelection(PromptSelectionOptions options, SelectionFilter? filter)
        {
            WriteMessage(options.MessageForAdding);
            var entities = SelectedEntities().Where(entity => Matches(entity, filter));
            if (options.SingleOnly) entities = entities.Take(1);
            var ids = entities.Select(entity => entity.ObjectId).ToArray();
            if (ids.Length == 0)
                return new PromptSelectionResult { Status = PromptStatus.Cancel };
            return new PromptSelectionResult { Status = PromptStatus.OK, Value = SelectionSet.FromObjectIds(ids) };
        }

        private IEnumerable<Entity> SelectedEntities()
        {
            var database = Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument?.Database;
            if (database == null) yield break;
            foreach (int index in _host.GetViewportSelectedIndices())
                if (database.TryGetObject(_host.CompatIdAt(index)) is Entity { IsErased: false } entity)
                    yield return entity;
        }

        private static bool Matches(Entity entity, SelectionFilter? filter)
        {
            if (filter == null) return true;
            foreach (var condition in filter.GetFilter())
            {
                string? actual = (DxfCode)condition.TypeCode switch
                {
                    DxfCode.LayerName => entity.Layer,
                    DxfCode.Start => entity switch
                    {
                        Solid3d => "3DSOLID",
                        BlockReference => "INSERT",
                        Polyline => "LWPOLYLINE",
                        Polyline3d => "POLYLINE",
                        DBText => "TEXT",
                        DBPoint => "POINT",
                        SubDMesh => "MESH",
                        _ => entity.GetType().Name.ToUpperInvariant()
                    },
                    _ => null
                };
                if (actual == null || condition.Value is not string names ||
                    !names.Split(',').Any(name => string.Equals(name.Trim(), actual, StringComparison.OrdinalIgnoreCase)))
                    return false;
            }
            return true;
        }

        public PromptResult GetKeywords(PromptKeywordOptions options)
        {
            var labels = new PromptLabels(options.Keywords);
            string defKw = options.Keywords.Default;
            if (string.IsNullOrEmpty(defKw) && options.Keywords.Count > 0) defKw = options.Keywords[0].GlobalName;
            string? input = PromptTextDialog(labels.Message(options.Message), labels.Display(defKw));
            if (input == null)
                return new PromptResult { Status = PromptStatus.Cancel, StringResult = string.Empty };
            if (string.IsNullOrWhiteSpace(input))
                return new PromptResult { Status = PromptStatus.OK, StringResult = defKw };
            return new PromptResult { Status = PromptStatus.OK, StringResult = labels.Resolve(input) };
        }

        public PromptDoubleResult GetDouble(PromptDoubleOptions options)
        {
            string defVal = options.UseDefaultValue ? options.DefaultValue.ToString("0.###") : "0";
            string? input = PromptTextDialog(options.Message, defVal);
            if (input == null)
                return new PromptDoubleResult { Status = PromptStatus.Cancel, Value = 0.0 };
            if (string.IsNullOrWhiteSpace(input) && options.UseDefaultValue)
                return new PromptDoubleResult { Status = PromptStatus.OK, Value = options.DefaultValue };
            if (double.TryParse(input.Trim(), out double val))
                return new PromptDoubleResult { Status = PromptStatus.OK, Value = val };
            return new PromptDoubleResult { Status = PromptStatus.Error, Value = 0.0 };
        }

        public PromptIntegerResult GetInteger(PromptIntegerOptions options)
        {
            string defVal = options.UseDefaultValue ? options.DefaultValue.ToString() : "1";
            string? input = PromptTextDialog(options.Message, defVal);
            if (input == null)
                return new PromptIntegerResult { Status = PromptStatus.Cancel, Value = 0 };
            if (string.IsNullOrWhiteSpace(input) && options.UseDefaultValue)
                return new PromptIntegerResult { Status = PromptStatus.OK, Value = options.DefaultValue };
            if (int.TryParse(input.Trim(), out int val))
                return new PromptIntegerResult { Status = PromptStatus.OK, Value = val };
            return new PromptIntegerResult { Status = PromptStatus.Error, Value = 0 };
        }

        public PromptResult GetString(PromptStringOptions options)
        {
            string defVal = options.UseDefaultValue ? options.DefaultValue : string.Empty;
            string? input = PromptTextDialog(options.Message, defVal);
            if (input == null)
                return new PromptResult { Status = PromptStatus.Cancel, StringResult = string.Empty };
            return new PromptResult { Status = PromptStatus.OK, StringResult = input };
        }

        public void SetImpliedSelection(ObjectId[] ids)
        {
            // No-op or log selection count
        }

        public void CommitTransaction(Database db, Transaction tx)
        {
            if (!ReferenceEquals(db, Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument?.Database))
                return;
            var msId = SymbolUtilityServices.GetBlockModelSpaceId(db);
            if (tx.GetObject(msId, OpenMode.ForRead) is not BlockTableRecord btr)
                return;

            bool rebuild = false;
            foreach (ObjectId id in btr.ToArray())
            {
                bool inScene = _host.HasCompatEntity(id);
                if (inScene && !tx.WrittenObjects.Contains(id))
                    continue;

                if (tx.GetObject(id, OpenMode.ForRead, openErased: true) is not Entity ent)
                    continue;
                if (ent.IsErased || ent is Solid3d { IsNull: true })
                {
                    if (inScene) rebuild |= _host.UpdateCompatAcDbEntity(id, null);
                    continue;
                }
                if (!ConvertEntity(ent, out var cliEnt, out string baseName, out string kind, out float ox, out float oy, out float oz))
                    continue;
                if (!string.IsNullOrWhiteSpace(ent.Layer))
                    cliEnt.Layer = ent.Layer;
                if (inScene)
                    rebuild |= _host.UpdateCompatAcDbEntity(id, cliEnt, ox, oy, oz);
                else
                    _host.AddCompatAcDbEntity(baseName, kind, cliEnt, id, ox, oy, oz);
            }
            if (rebuild) _host.RefreshCompatEntities();
        }

        /// <summary>
        /// Mirrors any tabs/panels/buttons registered on <see cref="ComponentManager.Ribbon"/>
        /// into MyCAD's WPF RibbonControl.
        /// </summary>
        public void SyncComponentManagerRibbon()
        {
            var acadRibbon = ComponentManager.Ribbon;
            if (acadRibbon == null) return;

            foreach (var acadTab in acadRibbon.Tabs)
            {
                string tabTitle = string.IsNullOrWhiteSpace(acadTab.Title) ? acadTab.Id : acadTab.Title;
                if (string.IsNullOrWhiteSpace(tabTitle)) continue;

                var myTab = _host.Ribbon.AddTab(tabTitle);
                foreach (var acadPanel in acadTab.Panels)
                {
                    string panelTitle = acadPanel.Source?.Title ?? "Plugin";
                    if (acadPanel.Source == null) continue;
                    string? panelId = string.IsNullOrWhiteSpace(acadPanel.Source.Id) ? null : acadPanel.Source.Id;
                    var myPanel = myTab.AddPanel(panelTitle, panelId);

                    AddRibbonItemsRecursive(acadPanel.Source.Items, myPanel.Source.Items);
                }
            }
            _host.Ribbon.Refresh();
        }

        private void AddRibbonItemsRecursive(IEnumerable<Autodesk.Windows.RibbonItem> items,
            ICollection<MyCAD.CSharp.Ribbon.RibbonItem> destination)
        {
            foreach (var item in items)
            {
                if (item is Autodesk.Windows.RibbonButton btn)
                {
                    string label = string.IsNullOrWhiteSpace(btn.Text)
                        ? (btn.Name ?? "Command") : btn.Text.Replace('\n', ' ').Trim();
                    string cmd = btn.CommandParameter?.ToString() ?? btn.Id ?? label;
                    string tooltip = btn.ToolTip is Autodesk.Windows.RibbonToolTip rtt
                        ? (rtt.Content?.ToString() ?? rtt.Title ?? label)
                        : (btn.ToolTip?.ToString() ?? btn.Description ?? label);
                    bool isLarge = btn.Size == Autodesk.Windows.RibbonItemSize.Large;

                    var myBtn = new MyCAD.CSharp.Ribbon.RibbonButton
                    {
                        Id = cmd,
                        Text = label,
                        CommandParameter = cmd,
                        Size = isLarge ? MyCAD.CSharp.Ribbon.RibbonItemSize.Large : MyCAD.CSharp.Ribbon.RibbonItemSize.Standard,
                        ToolTip = tooltip,
                        IconImage = isLarge ? btn.LargeImage ?? btn.Image : btn.Image ?? btn.LargeImage,
                        Handler = h =>
                        {
                            if (btn.CommandHandler != null && btn.CommandHandler.CanExecute(btn))
                                btn.CommandHandler.Execute(btn);
                            else if (!string.IsNullOrWhiteSpace(cmd))
                                h.ExecuteCommand(cmd.Trim().TrimStart('_'));
                        }
                    };
                    destination.Add(myBtn);
                }
                else if (item is Autodesk.Windows.RibbonRowPanel row)
                {
                    var stack = new MyCAD.CSharp.Ribbon.RibbonRowPanel { Rows = 3 };
                    AddRibbonItemsRecursive(row.Items, stack.Items);
                    if (stack.Items.Count > 0) destination.Add(stack);
                }
            }
        }

        private static bool ConvertEntity(
            Entity ent,
            out AcDbEntityCLI cliEnt,
            out string baseName,
            out string kind,
            out float ox,
            out float oy,
            out float oz)
        {
            ox = oy = oz = 0f;
            switch (ent)
            {
                case Line line:
                    cliEnt = new AcDbLineCLI(ToVec3(line.StartPoint), ToVec3(line.EndPoint));
                    baseName = "Line";
                    kind = "Line";
                    return true;

                case Circle circle:
                    cliEnt = new AcDbCircleCLI(ToVec3(circle.Center), circle.Radius);
                    baseName = "Circle";
                    kind = "Circle";
                    return true;

                case Arc arc:
                    cliEnt = new AcDbArcCLI(ToVec3(arc.Center), arc.Radius, arc.StartAngle, arc.EndAngle);
                    baseName = "Arc";
                    kind = "Arc";
                    return true;

                case Polyline pline:
                {
                    var pl = new AcDbPolylineCLI(closed: pline.Closed);
                    for (int i = 0; i < pline.NumberOfVertices; i++)
                    {
                        var p2 = pline.GetPoint2dAt(i);
                        pl.Vertices.Add(new PolylineVertexCLI
                        {
                            X = (float)p2.X,
                            Y = (float)p2.Y,
                            Bulge = pline.GetBulgeAt(i)
                        });
                    }
                    oz = (float)pline.Elevation;
                    cliEnt = pl;
                    baseName = "Polyline";
                    kind = "Polyline";
                    return true;
                }

                case Polyline3d pl3:
                {
                    var pl = new AcDb3dPolylineCLI(pl3.Closed);
                    foreach (Point3d p in pl3.Vertices)
                        pl.Points.Add(ToVec3(p));
                    cliEnt = pl;
                    baseName = "Polyline3D";
                    kind = "Polyline";
                    return true;
                }

                case SubDMesh source:
                {
                    var mesh = new AcDbSubDMeshCLI { SubdivisionLevel = source.SubdivisionLevel };
                    mesh.Vertices.AddRange(source.Vertices.Select(ToVec3));
                    mesh.FaceArray.AddRange(source.FaceArray);
                    cliEnt = mesh;
                    baseName = "Mesh";
                    kind = "Mesh";
                    return true;
                }

                case DBText txt:
                    cliEnt = new AcDbTextCLI(ToVec3(txt.Position), txt.TextString ?? string.Empty, txt.Height > 0 ? txt.Height : 2.5);
                    baseName = "Text";
                    kind = "Text";
                    return true;

                case MText mtxt:
                    cliEnt = new AcDbMTextCLI(ToVec3(mtxt.Location), mtxt.Contents ?? string.Empty, mtxt.TextHeight > 0 ? mtxt.TextHeight : 2.5, mtxt.Width > 0 ? mtxt.Width : 50.0);
                    baseName = "MText";
                    kind = "MText";
                    return true;

                case DBPoint pt:
                    cliEnt = new AcDbPointCLI(ToVec3(pt.Position));
                    baseName = "Point";
                    kind = "Point";
                    return true;

                case Solid3d solid when !solid.IsNull:
                {
                    var tessellation = solid.Tessellate();
                    var mesh = new CadMeshCLI
                    {
                        Vertices = tessellation.Vertices,
                        Normals = tessellation.Normals,
                        Triangles = tessellation.Triangles,
                        Edges = tessellation.Edges
                    };
                    var bounds = solid.GeometricExtents;
                    mesh.Bounds = new AabbCLI { Min = ToVec3(bounds.MinPoint), Max = ToVec3(bounds.MaxPoint) };
                    cliEnt = new AcDb3dSolidCLI("BRep", mesh);
                    baseName = "Solid3D";
                    kind = "Solid3d";
                    return true;
                }

                default:
                    cliEnt = null!;
                    baseName = string.Empty;
                    kind = string.Empty;
                    return false;
            }
        }

        private static Vec3CLI ToVec3(Point3d p) => new Vec3CLI
        {
            X = (float)p.X,
            Y = (float)p.Y,
            Z = (float)p.Z
        };

        private static bool TryParsePoint3d(string raw, out Point3d pt)
        {
            pt = Point3d.Origin;
            var parts = raw.Split(new[] { ',', ';', ' ' }, StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length < 2) return false;
            if (!double.TryParse(parts[0], out double x) || !double.TryParse(parts[1], out double y))
                return false;
            double z = 0;
            if (parts.Length >= 3) double.TryParse(parts[2], out z);
            pt = new Point3d(x, y, z);
            return true;
        }

        private string? PromptTextDialog(string prompt, string defaultValue)
        {
            string? result = null;
            var dlg = new Window
            {
                Title = "MyCAD Command Prompt",
                Width = 420,
                Height = 155,
                WindowStartupLocation = WindowStartupLocation.CenterOwner,
                Owner = _host,
                ResizeMode = ResizeMode.NoResize
            };

            var root = new StackPanel { Margin = new Thickness(12) };
            root.Children.Add(new TextBlock
            {
                Text = string.IsNullOrWhiteSpace(prompt) ? "Enter a value" : MyCadCompatRuntime.PresentText(prompt).Trim(),
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 8)
            });

            var tb = new TextBox { Text = defaultValue, Margin = new Thickness(0, 0, 0, 10) };
            tb.SelectAll();
            root.Children.Add(tb);

            var btnRow = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
            var okBtn = new System.Windows.Controls.Button { Content = "OK", Width = 75, IsDefault = true, Margin = new Thickness(0, 0, 8, 0) };
            var cancelBtn = new System.Windows.Controls.Button { Content = "Cancel", Width = 75, IsCancel = true };
            okBtn.Click += (_, _) => { result = tb.Text; dlg.DialogResult = true; };
            btnRow.Children.Add(okBtn);
            btnRow.Children.Add(cancelBtn);
            root.Children.Add(btnRow);

            dlg.Content = root;
            tb.Focus();
            return dlg.ShowDialog() == true ? result : null;
        }
    }
}
