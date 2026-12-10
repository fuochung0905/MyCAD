namespace Autodesk.AutoCAD.Colors
{
    public enum ColorMethod
    {
        ByLayer = 0xC0,
        ByBlock = 0xC1,
        ByColor = 0xC2,
        ByAci = 0xC3
    }

    public sealed class Color
    {
        public ColorMethod ColorMethod { get; }
        public short ColorIndex { get; }
        public byte Red { get; }
        public byte Green { get; }
        public byte Blue { get; }

        private Color(ColorMethod method, short index, byte r = 255, byte g = 255, byte b = 255)
        {
            ColorMethod = method;
            ColorIndex = index;
            Red = r; Green = g; Blue = b;
        }

        public static Color FromColorIndex(ColorMethod method, short colorIndex) => new(method, colorIndex);
        public static Color FromRgb(byte r, byte g, byte b) => new(ColorMethod.ByColor, 7, r, g, b);
    }

    public readonly struct Transparency
    {
        public byte Alpha { get; }
        public Transparency(byte alpha) => Alpha = alpha;
    }
}
