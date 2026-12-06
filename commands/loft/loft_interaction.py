# -*- coding: utf-8 -*-
"""
Loft Interaction / Jig
Clean Architecture: Interactive Jig controller for AutoCAD LOFT.
"""

from typing import List
import numpy as np
from core.jig import CADJig
from core.document import CADDocument
from commands.command_manager import CommandManager
from .loft_command import LoftCommand

class LoftJig(CADJig):
    """
    AutoCAD LOFT Interactive Jig:
    Sequentially select 2 or more cross-section curves in lofting order.
    Pressing Enter commits LoftCommand.
    """
    def __init__(self, doc: CADDocument, cmd_mgr: CommandManager):
        super().__init__(doc, cmd_mgr)
        self.section_ids: List[int] = []
        self.prompt = "LOFT: Select cross-sections in lofting order (Click 1st section):"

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
        pick_id = getattr(self.viewport, "hovered_obj_id", None) if self.viewport else None
        if pick_id is None and self.doc and hasattr(self.doc, "get_candidate_objects_near_point"):
            cands = self.doc.get_candidate_objects_near_point(world_pt, radius=50.0)
            if cands:
                pick_id = cands[0].obj_id

        if pick_id is not None and pick_id not in self.section_ids:
            self.section_ids.append(pick_id)
            obj = self.doc.get_object(pick_id)
            name = obj.name if obj else f"#{pick_id}"
            win = self.viewport.window() if self.viewport else None
            if hasattr(win, "console") and win.console and hasattr(win.console, "log"):
                win.console.log(f"LOFT: Added section [{len(self.section_ids)}] '{name}'.", success=True)
            self.prompt = f"LOFT: {len(self.section_ids)} sections selected. Click next section or press ENTER to build:"
            return False

        return False

    def on_enter(self) -> bool:
        if len(self.section_ids) >= 2:
            cmd = LoftCommand(self.doc, self.section_ids)
            success = self.cmd_mgr.execute(cmd)
            self.is_active = False
            return success
        return False

    def get_preview_mesh(self):
        return None

    def on_cancel(self):
        super().on_cancel()
        if self.viewport:
            self.viewport.hovered_obj_id = None
            self.viewport.update()
