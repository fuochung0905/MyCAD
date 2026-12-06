# -*- coding: utf-8 -*-
"""
AutoCAD-compatible Editor & Prompt APIs for MyCAD.
Supports both interactive GUI callbacks (MainWindow/Console) and scripted inputs for automated testing.
"""

from __future__ import annotations
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional

from core.domain.document import CADDocument


class CadEditorApi:
    """Implements Cad.Host.ICadEditor semantics on top of MyCAD."""

    def __init__(
        self,
        doc: CADDocument,
        log_fn: Optional[Callable[[str], None]] = None,
        prompt_handler: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
    ) -> None:
        self.doc = doc
        self._log_fn = log_fn
        self._prompt_handler = prompt_handler
        self._messages: List[str] = []
        self._scripted_inputs: Deque[Any] = deque()
        self._current_ucs: List[float] = [
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0,
        ]

    @property
    def current_ucs(self) -> List[float]:
        return list(self._current_ucs)

    def set_ucs(self, matrix4: List[float]) -> None:
        if len(matrix4) != 16:
            raise ValueError("UCS matrix must have 16 elements.")
        self._current_ucs = [float(x) for x in matrix4]

    def push_scripted_input(self, value: Any) -> None:
        """Queues a scripted prompt response (for headless/automated tests)."""
        self._scripted_inputs.append(value)

    def write_message(self, message: str) -> None:
        self._messages.append(message)
        if self._log_fn is not None:
            self._log_fn(message)

    def get_messages(self) -> List[str]:
        return list(self._messages)

    def _next_input(self, kind: str, payload: Dict[str, Any]) -> Any:
        if self._scripted_inputs:
            return self._scripted_inputs.popleft()
        if self._prompt_handler is not None:
            return self._prompt_handler(kind, payload)
        return None

    def get_implied_selection(self) -> List[int]:
        return list(self.doc.get_selected_ids())

    def set_implied_selection(self, ids: List[int]) -> None:
        self.doc.select_objects(ids, mode="replace")

    def get_point(self, message: str, base_point: Optional[List[float]] = None, allow_none: bool = False, keywords: Optional[List[str]] = None) -> Dict[str, Any]:
        res = self._next_input("point", {"message": message, "base_point": base_point, "allow_none": allow_none, "keywords": keywords or []})
        if isinstance(res, dict):
            return res
        if isinstance(res, (list, tuple)) and len(res) >= 3:
            return {"Status": "OK", "Point": [float(res[0]), float(res[1]), float(res[2])], "Keyword": ""}
        if allow_none:
            return {"Status": "None", "Point": [0.0, 0.0, 0.0], "Keyword": ""}
        return {"Status": "Cancel", "Point": [0.0, 0.0, 0.0], "Keyword": ""}

    def get_entity(self, message: str, allowed_kinds: Optional[List[str]] = None, allow_none: bool = False) -> Dict[str, Any]:
        res = self._next_input("entity", {"message": message, "allowed_kinds": allowed_kinds or [], "allow_none": allow_none})
        if isinstance(res, dict):
            return res
        if isinstance(res, int):
            return {"Status": "OK", "Id": res, "PickedPoint": [0.0, 0.0, 0.0], "Keyword": ""}
        if allow_none:
            return {"Status": "None", "Id": 0, "PickedPoint": [0.0, 0.0, 0.0], "Keyword": ""}
        return {"Status": "Cancel", "Id": 0, "PickedPoint": [0.0, 0.0, 0.0], "Keyword": ""}

    def get_selection(self, message: str, allowed_kinds: Optional[List[str]] = None) -> Dict[str, Any]:
        # AutoCAD-like: return pickfirst selection if available
        implied = self.get_implied_selection()
        if implied:
            return {"Status": "OK", "Ids": implied, "Keyword": ""}
        res = self._next_input("selection", {"message": message, "allowed_kinds": allowed_kinds or []})
        if isinstance(res, dict):
            return res
        if isinstance(res, (list, tuple)):
            return {"Status": "OK", "Ids": [int(x) for x in res], "Keyword": ""}
        return {"Status": "Cancel", "Ids": [], "Keyword": ""}

    def get_keyword(self, message: str, keywords: List[str], default_keyword: Optional[str] = None, allow_none: bool = True) -> Dict[str, Any]:
        res = self._next_input("keyword", {"message": message, "keywords": keywords, "default": default_keyword, "allow_none": allow_none})
        if isinstance(res, dict):
            return res
        if isinstance(res, str) and res in keywords:
            return {"Status": "OK", "Keyword": res}
        if allow_none and default_keyword is not None:
            return {"Status": "OK", "Keyword": default_keyword}
        return {"Status": "Cancel", "Keyword": ""}

    def get_double(self, message: str, default_value: float, allow_none: bool = True) -> Dict[str, Any]:
        res = self._next_input("double", {"message": message, "default": default_value, "allow_none": allow_none})
        if isinstance(res, dict):
            return res
        if isinstance(res, (int, float)):
            return {"Status": "OK", "Value": float(res)}
        if allow_none:
            return {"Status": "OK", "Value": float(default_value)}
        return {"Status": "Cancel", "Value": float(default_value)}

    def get_integer(self, message: str, default_value: int, allow_none: bool = True) -> Dict[str, Any]:
        res = self._next_input("integer", {"message": message, "default": default_value, "allow_none": allow_none})
        if isinstance(res, dict):
            return res
        if isinstance(res, int):
            return {"Status": "OK", "Value": int(res)}
        if allow_none:
            return {"Status": "OK", "Value": int(default_value)}
        return {"Status": "Cancel", "Value": int(default_value)}

    def get_string(self, message: str, default_value: str = "") -> Dict[str, Any]:
        res = self._next_input("string", {"message": message, "default": default_value})
        if isinstance(res, dict):
            return res
        if isinstance(res, str):
            return {"Status": "OK", "Value": res}
        return {"Status": "OK", "Value": default_value}
