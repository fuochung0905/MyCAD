# -*- coding: utf-8 -*-
"""
MyCAD Command Manager
Manages execution, Undo, and Redo history.
"""

from __future__ import annotations
from typing import Callable, Optional
from .base_command import CADCommand


class CommandManager:
    """Maintains the history stacks and handles undo/redo transitions."""

    def __init__(self, max_history: int = 100):
        self.max_history = max_history
        self._undo_stack: list[CADCommand] = []
        self._redo_stack: list[CADCommand] = []
        self._history_listeners: list[Callable[[], None]] = []

    def add_listener(self, callback: Callable[[], None]):
        self._history_listeners.append(callback)

    def _notify(self):
        for cb in self._history_listeners:
            cb()

    def execute(self, cmd: CADCommand) -> bool:
        """Executes a new command and pushes it onto the undo stack."""
        if cmd.execute():
            self._undo_stack.append(cmd)
            self._redo_stack.clear()
            if len(self._undo_stack) > self.max_history:
                self._undo_stack.pop(0)
            self._notify()
            return True
        return False

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self) -> Optional[str]:
        if not self.can_undo():
            return None
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        self._notify()
        return cmd.name

    def redo(self) -> Optional[str]:
        if not self.can_redo():
            return None
        cmd = self._redo_stack.pop()
        cmd.redo()
        self._undo_stack.append(cmd)
        self._notify()
        return cmd.name

    @property
    def undo_list(self) -> list[str]:
        return [c.name for c in self._undo_stack]

    @property
    def redo_list(self) -> list[str]:
        return [c.name for c in self._redo_stack]
