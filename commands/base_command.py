# -*- coding: utf-8 -*-
"""
MyCAD Command Layer - Base Command Interface
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    try:
        from ..core.document import CADDocument
    except ImportError:
        from core.document import CADDocument


class CADCommand(ABC):
    """Abstract base class for all undoable/redoable CAD commands."""

    def __init__(self, doc: CADDocument, name: str):
        self.doc = doc
        self.name = name

    @abstractmethod
    def execute(self) -> bool:
        """Executes the command. Returns True if successful."""
        pass

    @abstractmethod
    def undo(self):
        """Reverts the changes made by execute()."""
        pass

    def redo(self):
        """Re-applies the command. Default calls execute()."""
        self.execute()
