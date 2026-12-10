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
        private readonly HashSet<long> _syncedHandles = new();

        public MyCadCompatBackend(MainWindow host)
        {
            _host = host;
        }

        public string DocumentName => _host.ActiveDocumentTitle;

        public Matrix3d CurrentUcs => Matrix3d.Identity;

        public void WriteMessage(string message)
        {
            if (string.IsNullOrEmpty(message)) return;
            foreach (var rawLine in message.Replace("\r\n", "\n").Split('\n'))
            {
                var line = rawLine.TrimEnd();
                if (!string.IsNullOrWhiteSpace(line))
                    _host.Log($"> {line}");
            }
        }

        public void SendStringToExecute(string command)
        {
            if (string.IsNullOrWhiteSpace(command)) return;
            var clean = command.Trim();
            _host.Dispatcher.BeginInvoke(new Action(() => _host.ExecuteCommand(clean)));
        }

        public PromptPointResult GetPoint(PromptPointOptions options)
        {
            string defaultVal = options.UseBasePoint
                ? $"{options.BasePoint.X:0.###},{options.BasePoint.Y:0.###},{options.BasePoint.Z:0.###}"
                : "0,0,0";
            string? input = PromptTextDialog(options.Message, defaultVal);
            if (input == null)
                return new PromptPointResult { Status = PromptStatus.Cancel, Value = Point3d.Origin };

            if (string.IsNullOrWhiteSpace(input) && options.AllowNone)
                return new PromptPointResult { Status = PromptStatus.None, Value = options.UseBasePoint ? options.BasePoint : Point3d.Origin };

            if (TryParsePoint3d(input, out var pt))
                return new PromptPointResult { Status = PromptStatus.OK, Value = pt };

            return new PromptPointResult { Status = PromptStatus.Keyword, Value = Point3d.Origin, StringResult = input.Trim() };
        }

        public PromptEntityResult GetEntity(PromptEntityOptions options)
        {
            int[] sel = _host.GetViewportSelectedIndices();
            if (sel.Length > 0)
                return new PromptEntityResult { Status = PromptStatus.OK, ObjectId = new ObjectId(sel[0] + 1), PickedPoint = Point3d.Origin };

            if (_host.SceneEntityCount > 0)
            {
                WriteMessage(options.Message);
                return new PromptEntityResult { Status = PromptStatus.OK, ObjectId = new ObjectId(_host.SceneEntityCount), PickedPoint = Point3d.Origin };
            }

            return new PromptEntityResult { Status = PromptStatus.Cancel, ObjectId = ObjectId.Null, PickedPoint = Point3d.Origin };
        }

        public PromptSelectionResult GetSelection(PromptSelectionOptions options, SelectionFilter? filter)
        {
            int[] sel = _host.GetViewportSelectedIndices();
            if (sel.Length == 0 && _host.SceneEntityCount > 0)
            {
                sel = Enumerable.Range(0, _host.SceneEntityCount).ToArray();
            }

            if (sel.Length == 0)
                return new PromptSelectionResult { Status = PromptStatus.Cancel };

            var ids = sel.Select(i => new ObjectId(i + 1)).ToArray();
            return new PromptSelectionResult { Status = PromptStatus.OK, Value = SelectionSet.FromObjectIds(ids) };
        }

        public PromptResult GetKeywords(PromptKeywordOptions options)
        {
            string kwList = string.Join("/", options.Keywords.Cast<Keyword>().Select(k => k.GlobalName));
            string defKw = options.Keywords.Default ?? (options.Keywords.Count > 0 ? options.Keywords[0].GlobalName : string.Empty);
            string? input = PromptTextDialog($"{options.Message} [{kwList}]", defKw);
            if (input == null)
                return new PromptResult { Status = PromptStatus.Cancel, StringResult = string.Empty };
            if (string.IsNullOrWhiteSpace(input))
                return new PromptResult { Status = PromptStatus.OK, StringResult = defKw };
            return new PromptResult { Status = PromptStatus.OK, StringResult = input.Trim() };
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
            var msId = SymbolUtilityServices.GetBlockModelSpaceId(db);
            if (tx.GetObject(msId, OpenMode.ForRead) is not BlockTableRecord btr)
                return;

            foreach (ObjectId id in btr)
            {
                if (_syncedHandles.Contains(id.OldIdPtr))
                    continue;

                if (tx.GetObject(id, OpenMode.ForRead) is not Entity ent)
                    continue;

                if (ConvertEntity(ent, out var cliEnt, out string baseName, out string kind, out float ox, out float oy, out float oz))
                {
                    if (!string.IsNullOrWhiteSpace(ent.Layer))
                        cliEnt.Layer = ent.Layer;
                    _host.AddCompatAcDbEntity(baseName, kind, cliEnt, ox, oy, oz);
                    _syncedHandles.Add(id.OldIdPtr);
                }
            }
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
                    var myPanel = myTab.AddPanel(panelTitle);
                    if (acadPanel.Source == null) continue;

                    AddRibbonItemsRecursive(acadPanel.Source.Items, myPanel);
                }
            }
            _host.Ribbon.Refresh();
        }

        private void AddRibbonItemsRecursive(IEnumerable<Autodesk.Windows.RibbonItem> items, MyCAD.CSharp.Ribbon.RibbonPanel targetPanel)
        {
            foreach (var item in items)
            {
                if (item is Autodesk.Windows.RibbonButton btn)
                {
                    string label = string.IsNullOrWhiteSpace(btn.Text) ? (btn.Name ?? "Command") : btn.Text;
                    string cmd = btn.CommandParameter?.ToString() ?? btn.Id ?? label;
                    string tooltip = btn.ToolTip is Autodesk.Windows.RibbonToolTip rtt
                        ? $"{rtt.Title}\n{rtt.Content}".Trim()
                        : (btn.ToolTip?.ToString() ?? btn.Description ?? label);
                    bool isLarge = btn.Size == Autodesk.Windows.RibbonItemSize.Large;

                    var myBtn = targetPanel.AddButton(
                        label,
                        cmd,
                        null,
                        isLarge ? MyCAD.CSharp.Ribbon.RibbonItemSize.Large : MyCAD.CSharp.Ribbon.RibbonItemSize.Standard,
                        h =>
                        {
                            if (btn.CommandHandler != null && btn.CommandHandler.CanExecute(btn.CommandParameter))
                                btn.CommandHandler.Execute(btn.CommandParameter);
                            else if (!string.IsNullOrWhiteSpace(cmd))
                                h.ExecuteCommand(cmd.Trim());
                        });
                    myBtn.ToolTip = tooltip;
                }
                else if (item is Autodesk.Windows.RibbonRowPanel row)
                {
                    AddRibbonItemsRecursive(row.Items, targetPanel);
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
                    var pl = new AcDbPolylineCLI(closed: pl3.Closed);
                    foreach (Point3d p in pl3.Vertices)
                        pl.Vertices.Add(new PolylineVertexCLI { X = (float)p.X, Y = (float)p.Y, Bulge = 0 });
                    cliEnt = pl;
                    baseName = "Polyline3D";
                    kind = "Polyline";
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
                Text = string.IsNullOrWhiteSpace(prompt) ? "Enter value:" : prompt.Trim(),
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
