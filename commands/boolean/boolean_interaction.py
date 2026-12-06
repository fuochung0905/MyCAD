# -*- coding: utf-8 -*-
"""
Boolean Interaction
Clean Architecture: Viewport interaction layer for AutoCAD Boolean operations (UNION, SUBTRACT, INTERSECT).
Provides multi-step interactive object picking with hover highlighting.
"""
from __future__ import annotations
from typing import List, Optional
import numpy as np

from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .union_command import UnionCommand
from .subtract_command import SubtractCommand
from .intersect_command import IntersectCommand


class BooleanJig(CADJig):
    """
    AutoCAD Boolean Interactive Jig:
    operation: 'UNION', 'SUBTRACT', or 'INTERSECT'
    """

    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, op_type: str = "UNION"):
        super().__init__(doc, cmd_mgr)
        self.op_type = op_type.upper()
        self.selected_ids: List[int] = []
        self.stage = 0
        if self.op_type == "SUBTRACT":
            self.prompt = "SUBTRACT [Bước 1/2]: Click chọn khối GỐC (Base Solid to subtract from):"
        else:
            self.prompt = f"{self.op_type}: Click chọn các khối 3D Solid (Nhấn Enter khi chọn xong):"

    def _log_console(self, text: str, success: bool = False, error: bool = False):
        if self.viewport:
            win = self.viewport.window()
            if hasattr(win, "console") and win.console and hasattr(win.console, "log"):
                win.console.log(text, success=success, error=error)

    def on_mouse_move(self, world_pt: np.ndarray, shift_held: bool = False):
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            pick_id = None
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)
            if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                self.viewport.hovered_obj_id = pick_id
                self.viewport.update()

    def get_preview_mesh(self):
        return None

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        pick_id = None
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)

        if pick_id is None and self.doc and hasattr(self.doc, "get_candidate_objects_near_point"):
            near = self.doc.get_candidate_objects_near_point(world_pt, radius=50.0)
            if near:
                pick_id = near[0].obj_id

        if pick_id is None:
            return False

        if self.op_type == "SUBTRACT":
            if self.stage == 0:
                self.selected_ids.append(pick_id)
                self.stage = 1
                base_obj = self.doc.get_object(pick_id)
                name = base_obj.name if base_obj else f"#{pick_id}"
                self._log_console(f"✔ [OK] Đã chọn khối GỐC: '{name}'.", success=True)
                self.prompt = "SUBTRACT [Bước 2/2]: Click chọn khối CẮT (Tool Solid) rồi nhấn Enter:"
                if self.viewport:
                    if hasattr(self.viewport, "jig_prompt_changed"):
                        self.viewport.jig_prompt_changed.emit(self.prompt)
                    self.viewport.update()
                return False
            else:
                if pick_id not in self.selected_ids:
                    self.selected_ids.append(pick_id)
                    tool_obj = self.doc.get_object(pick_id)
                    name = tool_obj.name if tool_obj else f"#{pick_id}"
                    self._log_console(f"✔ Đã thêm khối CẮT: '{name}'.", success=True)
                return False
        else:
            if pick_id not in self.selected_ids:
                self.selected_ids.append(pick_id)
                obj = self.doc.get_object(pick_id)
                name = obj.name if obj else f"#{pick_id}"
                self._log_console(f"✔ Đã chọn '{name}' ({len(self.selected_ids)} đối tượng). Nhấn Enter để thực thi.", success=True)
            return False

    def on_enter(self) -> bool:
        if self.op_type == "SUBTRACT":
            if len(self.selected_ids) >= 2:
                base_id = self.selected_ids[0]
                tool_ids = self.selected_ids[1:]
                cmd = SubtractCommand(self.doc, base_id, tool_ids)
                ok = self.cmd_mgr.execute(cmd)
                self.is_active = False
                self._log_console(f"SUBTRACT: Thành công! Đã cắt {len(tool_ids)} khối.", success=True)
                return ok
        elif self.op_type == "UNION":
            if len(self.selected_ids) >= 2:
                cmd = UnionCommand(self.doc, self.selected_ids)
                ok = self.cmd_mgr.execute(cmd)
                self.is_active = False
                self._log_console(f"UNION: Thành công! Đã gộp {len(self.selected_ids)} khối.", success=True)
                return ok
        elif self.op_type == "INTERSECT":
            if len(self.selected_ids) >= 2:
                cmd = IntersectCommand(self.doc, self.selected_ids)
                ok = self.cmd_mgr.execute(cmd)
                self.is_active = False
                self._log_console(f"INTERSECT: Thành công! Đã giao {len(self.selected_ids)} khối.", success=True)
                return ok
        return False
