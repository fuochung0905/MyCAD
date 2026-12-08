using System;
using System.Globalization;
using System.Windows;

namespace MyCAD.CSharp.Commands.Array
{
    public partial class ArrayDialog : Window
    {
        public int Rows { get; private set; } = 2;
        public int Columns { get; private set; } = 3;
        public float RowSpacing { get; private set; } = 90f;
        public float ColSpacing { get; private set; } = 90f;

        public ArrayDialog()
        {
            InitializeComponent();
        }

        private void OnOk(object sender, RoutedEventArgs e)
        {
            if (int.TryParse(RowsBox.Text, out int r) && r >= 1) Rows = Math.Min(r, 50);
            if (int.TryParse(ColsBox.Text, out int c) && c >= 1) Columns = Math.Min(c, 50);
            if (float.TryParse(RowSpacingBox.Text, NumberStyles.Float, CultureInfo.InvariantCulture, out float rs)) RowSpacing = rs;
            if (float.TryParse(ColSpacingBox.Text, NumberStyles.Float, CultureInfo.InvariantCulture, out float cs)) ColSpacing = cs;
            DialogResult = true;
        }
    }
}
