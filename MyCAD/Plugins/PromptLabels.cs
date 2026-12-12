using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Autodesk.AutoCAD.EditorInput;
using MyCAD.AutoCAD.Compat;

namespace MyCAD.CSharp.Plugins;

internal sealed class PromptLabels
{
    private static readonly Dictionary<string, string> English = new(StringComparer.OrdinalIgnoreCase)
    {
        ["ApDung"] = "Apply", ["CaCum"] = "Assembly", ["ChiTiet"] = "Part",
        ["ChonDuong"] = "SelectPath", ["Co"] = "Yes", ["DongTruc"] = "Coaxial",
        ["KhoA"] = "Lock", ["Khong"] = "No", ["LatMat"] = "Flip",
        ["MatPhang"] = "Face", ["MoBangGia"] = "OpenPriceList", ["MoFile"] = "OpenFile",
        ["MoKhoa"] = "Unlock", ["NhanhNay"] = "CurrentBranch", ["Quay"] = "Rotate",
        ["TatCa"] = "All", ["TinhTien"] = "Translate", ["Xoay90"] = "Rotate90"
    };

    private readonly Dictionary<string, string> _labels;

    internal PromptLabels(IEnumerable<Keyword> keywords)
    {
        _labels = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var keyword in keywords)
            _labels[keyword.GlobalName] = English.GetValueOrDefault(keyword.GlobalName, keyword.DisplayName);
    }

    internal string Display(string value) => _labels.GetValueOrDefault(value, value);

    internal string Resolve(string input)
    {
        string value = input.Trim();
        foreach (var pair in _labels)
            if (string.Equals(value, pair.Key, StringComparison.OrdinalIgnoreCase) ||
                string.Equals(value, pair.Value, StringComparison.OrdinalIgnoreCase))
                return pair.Key;
        return value;
    }

    internal string Message(string message)
    {
        string text = MyCadCompatRuntime.PresentText(message);
        foreach (var pair in _labels)
            if (pair.Key != pair.Value)
                text = Regex.Replace(text, $@"(?<![\p{{L}}\d_]){Regex.Escape(pair.Key)}(?![\p{{L}}\d_])",
                    _ => pair.Value, RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        if (_labels.Count > 0 && !_labels.Values.All(value => text.Contains(value, StringComparison.OrdinalIgnoreCase)))
            text = $"{text.TrimEnd()} [{string.Join("/", _labels.Values)}]";
        return text;
    }
}
