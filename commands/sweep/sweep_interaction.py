# -*- coding: utf-8 -*-
"""
Sweep Interaction / Jig
Part of Clean Architecture: Interactive Controller handling user input,
console prompts, OSNAP picking, and preview for AutoCAD SWEEP.
"""

from typing import Optional
import numpy as np

from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .sweep_command import SweepCommand

class SweepJig(CADJig):
    """
    AutoCAD SWEEP Interactive Two-Step Jig:
    Bước 1: Chọn đường biên dạng Profile (Circle, Arc, Polyline...).
            Thông báo rõ ràng, highlight vật thể. Có thể nhấn Enter/Space/Click để xác nhận OK.
    Bước 2: Chọn đường dẫn Path curve (Line, Arc, Spline...).
            Thông báo thành công và tự động commit SweepCommand tạo khối 3D Solid.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager, profile_id: Optional[int] = None):
        super().__init__(doc, cmd_mgr)
        self.profile_id = profile_id
        self.path_id: Optional[int] = None
        self.stage = 1 if profile_id is not None else 0
        if self.stage == 0:
            self.prompt = "SWEEP [Bước 1/2]: Click chọn đường BIÊN DẠNG (Profile):"
        else:
            prof_name = doc.get_object(profile_id).name if doc.get_object(profile_id) else f"#{profile_id}"
            self.prompt = f"SWEEP [Bước 2/2] (Profile: {prof_name}): Click chọn đường DẪN (Path):"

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
            if pick_id is None and hasattr(self.viewport, "drafting"):
                snap = getattr(self.viewport.drafting, "active_snap", None)
                if snap and getattr(snap, "obj_id", 0) > 0:
                    pick_id = snap.obj_id
            if pick_id != getattr(self.viewport, "hovered_obj_id", None):
                self.viewport.hovered_obj_id = pick_id
                self.viewport.update()

    def on_mouse_click(self, world_pt: np.ndarray) -> bool:
        pick_id = None
        if self.viewport and hasattr(self.viewport, "mouse_screen_pos") and self.viewport.mouse_screen_pos is not None:
            sx = self.viewport.mouse_screen_pos.x()
            sy = self.viewport.mouse_screen_pos.y()
            if hasattr(self.viewport, "_raycast_pick"):
                pick_id = self.viewport._raycast_pick(sx, sy)

        # 1. Fallback to active OSNAP object (e.g. Midpoint, Endpoint, Center)
        if pick_id is None and self.viewport and hasattr(self.viewport, "drafting"):
            snap = getattr(self.viewport.drafting, "active_snap", None)
            if snap and getattr(snap, "obj_id", 0) > 0:
                pick_id = snap.obj_id

        # 2. Fallback to nearest candidate object near clicked world point
        if pick_id is None and self.doc and hasattr(self.doc, "get_candidate_objects_near_point"):
            near_cands = self.doc.get_candidate_objects_near_point(world_pt, radius=50.0)
            if near_cands:
                pick_id = near_cands[0].obj_id

        # Nếu click trượt hoàn toàn:
        if pick_id is None:
            stage_name = "BIÊN DẠNG (Profile)" if self.stage == 0 else "đường DẪN (Path)"
            self._log_console(f"SWEEP: Chưa bắt trúng đối tượng nào. Vui lòng click đúng vào đường {stage_name}.", error=True)
            return False

        # --- Xử lý Stage 0: Chọn Profile ---
        if self.stage == 0:
            self.profile_id = pick_id
            self.stage = 1
            prof = self.doc.get_object(pick_id)
            prof_name = prof.name if prof else f"#{pick_id}"
            self.doc.select_object(pick_id, multi=False, additive=False)
            self._log_console(f"✔ [OK] Đã chọn Profile: '{prof_name}'.", success=True)
            self._log_console(f"SWEEP [Bước 2/2]: Hãy click chọn tiếp đường DẪN (Path curve)...")
            self.prompt = f"SWEEP [Bước 2/2] (Profile: {prof_name}): Click chọn đường DẪN (Path):"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()
            return False

        # --- Xử lý Stage 1: Chọn Path & Thực thi ---
        elif self.stage == 1:
            if pick_id == self.profile_id:
                self._log_console("SWEEP: Đường dẫn (Path) không được trùng với Profile. Vui lòng chọn đường khác!", error=True)
                return False
            self.path_id = pick_id
            prof = self.doc.get_object(self.profile_id)
            path = self.doc.get_object(pick_id)
            prof_k = getattr(prof, "kind", "").lower() if prof else ""
            path_k = getattr(path, "kind", "").lower() if path else ""
            if prof_k in ("line", "polyline", "3dpolyline") and path_k in ("circle", "ellipse"):
                self.profile_id, self.path_id = self.path_id, self.profile_id
                self._log_console(f"ℹ [Tự động đảo chiều] Nhận diện Profile: '{path.name}', Path: '{prof.name}'. Đang tạo khối 3D Solid...", success=True)
            else:
                path_name = path.name if path else f"#{pick_id}"
                self._log_console(f"✔ [OK] Đã chọn Path: '{path_name}'. Đang tạo khối 3D Solid...", success=True)
            return self.on_enter()

        return False

    def on_enter(self) -> bool:
        if self.stage == 0 and self.profile_id is not None:
            self.stage = 1
            prof = self.doc.get_object(self.profile_id)
            prof_name = prof.name if prof else f"#{self.profile_id}"
            self._log_console(f"✔ [OK] Đã xác nhận Profile '{prof_name}'. Tiếp theo: Click chọn đường DẪN (Path):", success=True)
            self.prompt = f"SWEEP [Bước 2/2]: Click chọn đường DẪN (Path):"
            if self.viewport:
                if hasattr(self.viewport, "jig_prompt_changed"):
                    self.viewport.jig_prompt_changed.emit(self.prompt)
                self.viewport.update()
            return False

        if self.profile_id is not None and self.path_id is not None:
            cmd = SweepCommand(self.doc, self.profile_id, self.path_id)
            success = self.cmd_mgr.execute(cmd)
            self.is_active = False
            if self.viewport:
                self.viewport.hovered_obj_id = None
                self.viewport.update()
            if success and cmd.created_obj:
                self._log_console(f"SWEEP: Thành công! Đã tạo khối 3D Solid '{cmd.created_obj.name}'.", success=True)
            return True

        return False

    def get_preview_mesh(self):
        return None

    def on_cancel(self):
        super().on_cancel()
        self._log_console("SWEEP: Đã hủy lệnh.")
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()
