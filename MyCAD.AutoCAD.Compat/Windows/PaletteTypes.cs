using System;
using System.Collections.Generic;
using System.Drawing;
using System.Windows;

namespace Autodesk.AutoCAD.Windows
{
    [Flags]
    public enum DockSides
    {
        None = 0,
        Left = 1,
        Top = 2,
        Right = 4,
        Bottom = 8
    }

    [Flags]
    public enum PaletteSetStyles
    {
        None = 0,
        ShowPropertiesMenu = 1,
        ShowAutoHideButton = 2,
        ShowCloseButton = 4,
        Snappable = 8,
        UsePaletteNameAsTitleForSingle = 16
    }

    public sealed class PaletteSet
    {
        private readonly List<(string Name, object Control)> _palettes = new();

        public PaletteSet(string name)
        {
            Name = name;
        }

        public PaletteSet(string name, Guid toolId)
        {
            Name = name;
            ToolId = toolId;
        }

        public string Name { get; set; }
        public Guid ToolId { get; set; }
        public PaletteSetStyles Style { get; set; }
        public System.Drawing.Size MinimumSize { get; set; }
        public System.Drawing.Size Size { get; set; }
        public DockSides DockEnabled { get; set; }
        public DockSides Dock { get; set; }
        public bool Visible { get; set; }
        public int Count => _palettes.Count;
        public int ActivePaletteIndex { get; private set; }

        public void AddVisual(string name, UIElement control) => _palettes.Add((name, control));
        public void Add(string name, System.Windows.Forms.Control control) => _palettes.Add((name, control));
        public void Activate(int index)
        {
            if (index >= 0 && index < _palettes.Count)
                ActivePaletteIndex = index;
        }
    }
}
