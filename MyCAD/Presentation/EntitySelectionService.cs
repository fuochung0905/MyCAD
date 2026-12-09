using System;
using MyCAD.NativeCLI;

namespace MyCAD.CSharp.Presentation
{
    /// <summary>
    /// API chọn đối tượng trực tiếp bằng GsView (GPU/native picking không lag).
    /// Cho phép các lệnh Modify nhận biết trạng thái đang select entity và số lượng đã chọn.
    /// </summary>
    public sealed class EntitySelectionService
    {
        public bool IsSelecting { get; private set; }
        public int SelectedCount { get; private set; }

        public event Action<int>? SelectionChanged;

        public void Begin(GsViewHwndHost viewport)
        {
            IsSelecting = true;
            viewport.SetPickMode(false);
            SelectedCount = viewport.GetSelectedIndices().Length;
            SelectionChanged?.Invoke(SelectedCount);
        }

        public int PollSelection(GsViewHwndHost viewport)
        {
            if (!IsSelecting) return 0;
            int count = viewport.GetSelectedIndices().Length;
            if (count != SelectedCount)
            {
                SelectedCount = count;
                SelectionChanged?.Invoke(count);
            }
            return count;
        }

        public int[] EndAndGetIndices(GsViewHwndHost viewport)
        {
            IsSelecting = false;
            int[] indices = viewport.GetSelectedIndices();
            SelectedCount = indices.Length;
            viewport.SetPickMode(true);
            return indices;
        }

        public void Cancel()
        {
            IsSelecting = false;
            SelectedCount = 0;
        }
    }
}
